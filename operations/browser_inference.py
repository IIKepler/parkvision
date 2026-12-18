"""One short-lived browser lease for the private, single-supervisor frame queue."""

import hashlib
import json
import os
import re
import secrets
import time
from pathlib import Path

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import connection, transaction
from django.http import FileResponse, Http404, HttpResponse
from django.views.decorators.http import require_GET, require_POST

from inference_service.protocol import parse_result

from .live_state import FRESH_SECONDS, cache_dir

CHUNK = 3 * 1024 * 1024
ORT = "ort-wasm-simd-threaded.asyncify"
ASSETS = ("ort.webgpu.min.mjs", ORT + ".mjs", ORT + ".wasm")


def asset_path(name):
    if name == "yolo26s.onnx":
        return settings.BROWSER_MODEL
    if name in ASSETS:
        return settings.BROWSER_ORT / name
    if name == "detector.mjs":
        return Path(__file__).with_name(name)
    raise Http404


def check_mode():
    if settings.LIVE_INFERENCE != "browser":
        raise Http404


@login_required
@require_GET
def asset(request, name):
    check_mode()
    path = asset_path(name)
    if not path.is_file():
        raise Http404
    if name.endswith(".mjs"):
        return FileResponse(path.open("rb"), content_type="text/javascript")
    try:
        offset = int(request.GET.get("part", "0")) * CHUNK
    except ValueError:
        raise Http404 from None
    size = path.stat().st_size
    if not 0 <= offset < size:
        raise Http404
    with path.open("rb") as src:
        src.seek(offset)
        result = HttpResponse(src.read(CHUNK), content_type="application/octet-stream")
    result["X-File-Size"] = str(size)
    return result


def write(path, value):
    temp = path.with_name(path.name + ".tmp")
    temp.write_bytes(value)
    # Windows briefly denies replacement while the other process reads the old file.
    for attempt in range(6):
        try:
            os.replace(temp, path)
            return
        except PermissionError:
            if attempt == 5:
                raise
            time.sleep(0.005)


class BrowserQueue:
    """The supervisor retains the actual JPEG and camera metadata until the reply."""

    def __init__(self):
        self.job = cache_dir() / "browser-job"
        self.reply = cache_dir() / "browser-reply"
        self.token = None
        self.clear()

    def clear(self):
        self.token = None
        for path in (self.job, self.reply):
            try:
                path.unlink(missing_ok=True)
            except PermissionError:
                pass  # The next atomic publication replaces a file still open on Windows.

    def submit(self, packet):
        self.job.parent.mkdir(parents=True, exist_ok=True)
        self.token = secrets.token_hex(16)
        self.captured = packet[1]
        write(self.job, self.token.encode() + packet[2])

    def poll(self):
        if time.time() - self.captured >= FRESH_SECONDS:
            self.clear()
            return True, None
        try:
            data = json.loads(self.reply.read_bytes())
            self.reply.unlink(missing_ok=True)
        except (FileNotFoundError, PermissionError):
            return False, None
        if data["ticket"] != self.token:
            return False, None
        self.clear()
        return True, data["boxes"]


def shared_frame(request, jpeg):
    """Only omit bytes the same authenticated engine tab has already received."""
    tab = request.headers.get("X-Mosaic-Tab")
    if not tab or settings.LIVE_INFERENCE != "browser":
        return None
    try:
        state = json.loads((cache_dir() / "browser-lease").read_bytes())
    except (OSError, ValueError):
        return None
    if state.get("owner") != f"{request.user.pk}-{tab}" or state.get("until", 0) <= time.time():
        return None
    digest = hashlib.sha256(jpeg).hexdigest()
    return digest if digest in state.get("frames", []) else None


@login_required
@require_POST
def exchange(request):
    check_mode()
    if len(request.body) > 65536:
        return HttpResponse(status=413)
    try:
        data = json.loads(request.body)
        tab = data["tab"]
        if not isinstance(tab, str) or not re.fullmatch("[a-f0-9]{32}", tab):
            raise ValueError
        boxes = parse_result(data, 1) if "boxes" in data else None
        if boxes is not None and any(b["confidence"] < 0.35 for b in boxes):
            raise ValueError
    except (KeyError, TypeError, ValueError, RecursionError):
        return HttpResponse(status=400)

    directory = cache_dir()
    directory.mkdir(parents=True, exist_ok=True)
    job, lease = directory / "browser-job", directory / "browser-lease"
    owner = f"{request.user.pk}-{tab}"
    with transaction.atomic():
        # Serialize the short lease change across all Django workers.
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(726044)")
        try:
            current = json.loads(lease.read_bytes())
        except FileNotFoundError:
            current = {}
        now = time.time()
        valid = current.get("until", 0) > now
        if valid and current["owner"] != owner:
            return HttpResponse(status=409)
        if data.get("release"):
            lease.unlink(missing_ok=True)
            return HttpResponse(status=204)
        if not job.exists():
            return HttpResponse(status=204)
        ticket = current.get("ticket") if valid else None
        if boxes is not None and ticket and ticket == data.get("ticket") and not current.get("submitted"):
            write(directory / "browser-reply", json.dumps(dict(ticket=ticket, boxes=boxes)).encode())
            current["submitted"] = True
        state = dict(owner=owner, until=now + 5, ticket=ticket, submitted=current.get("submitted", False))
        if valid and data.get("mosaic") is True:
            state["frames"] = current.get("frames", [])
        write(lease, json.dumps(state).encode())
    if not data.get("ready"):
        return HttpResponse(status=202)
    # Allow the supervisor one turn to publish the result and choose the next camera.
    for _ in range(10):
        try:
            with job.open("rb") as src:
                token = src.read(32).decode()
                if token != ticket:
                    jpeg = src.read()
                    break
        except (FileNotFoundError, PermissionError):
            pass
        time.sleep(0.01)
    else:
        return HttpResponse(status=204)
    with transaction.atomic():
        with connection.cursor() as cursor:
            cursor.execute("SELECT pg_advisory_xact_lock(726044)")
        if not lease.exists() or json.loads(lease.read_bytes()) != state:
            return HttpResponse(status=409)
        state["ticket"] = token
        state["submitted"] = False
        if data.get("mosaic") is True:
            digest = hashlib.sha256(jpeg).hexdigest()
            recent = [key for key in state.get("frames", []) if key != digest]
            state["frames"] = recent[-11:] + [digest]
        write(lease, json.dumps(state).encode())
    response = HttpResponse(jpeg, content_type="image/jpeg")
    if data.get("mosaic") is True:
        response["X-Mosaic-Frame"] = digest
    response["X-Frame-Ticket"] = token
    return response
