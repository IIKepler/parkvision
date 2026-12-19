"""Private transport and analyzed frames for the additional live cameras."""

import json
import os
import struct
import time

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.views.decorators.http import require_GET, require_POST

from .browser_inference import shared_frame, write
from .live_state import FRESH_SECONDS, cache_dir
from .live_stream import stream
from .live_transport import MAX_JPEG, camera_input
from .models import AuditEvent, Installation, MonitorCamera

SLOTS = MonitorCamera.SLOTS
HEADER = struct.Struct("!Id")
BOX_LENGTH = struct.Struct("!I")
MAX_BOX_BYTES = 65536
LIVE_SAMPLE_SECONDS = 0.1


def frame_path(slot, analyzed=False):
    suffix = "analysis" if analyzed else "frame"
    return cache_dir() / f"monitor-{slot}.{suffix}"


def publish_frame(camera, packet, boxes=None):
    _, captured, jpeg = packet
    path = frame_path(camera.slot, analyzed=boxes is not None)
    if jpeg is None:
        path.unlink(missing_ok=True)
        frame_path(camera.slot, analyzed=True).unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    metadata = b""
    if boxes is not None:
        encoded = json.dumps(boxes[:100], separators=(",", ":")).encode("utf-8")
        if len(encoded) > MAX_BOX_BYTES:
            raise ValueError("Resultado de detección demasiado grande.")
        metadata = BOX_LENGTH.pack(len(encoded)) + encoded
    write(path, HEADER.pack(camera.revision, captured) + metadata + jpeg)


def read_frame(camera, analyzed, previous=None, *, metadata_only=False, observation=False, signal=False):
    """Dashboard requests validate the same header but skip the image body."""
    try:
        with frame_path(camera.slot, analyzed).open("rb") as stream:
            revision, captured = HEADER.unpack(stream.read(HEADER.size))
            age = time.time() - captured
            if revision != camera.revision or not 0 <= age < FRESH_SECONDS:
                return None
            if signal:
                return 0 < os.fstat(stream.fileno()).st_size - HEADER.size <= MAX_JPEG
            if previous == (revision, captured, analyzed):
                return HttpResponse(
                    status=304,
                    headers={
                        "X-Captured-At": str(captured),
                        "X-Fresh-Ms": str(int(1000 * (FRESH_SECONDS - age))),
                    },
                )
            if analyzed:
                (size,) = BOX_LENGTH.unpack(stream.read(BOX_LENGTH.size))
                if not 0 < size <= MAX_BOX_BYTES:
                    return None
                metadata = stream.read(size)
                if len(metadata) != size:
                    return None
                if metadata_only or observation:
                    remaining = os.fstat(stream.fileno()).st_size - stream.tell()
                    if not 0 < remaining <= MAX_JPEG:
                        return None
                    try:
                        boxes = json.loads(metadata)
                        if observation:
                            return dict(
                                captured=captured, remaining_ms=int(1000 * (FRESH_SECONDS - age)), boxes=boxes
                            )
                        return boxes
                    except ValueError:
                        return None
            jpeg = stream.read(MAX_JPEG + 1)
            if not 0 < len(jpeg) <= MAX_JPEG:
                return None
        if analyzed:
            response = HttpResponse(metadata + jpeg, content_type="application/octet-stream")
            response["X-Detection-Bytes"] = str(size)
        else:
            response = HttpResponse(jpeg, content_type="image/jpeg")
        response["X-Captured-At"] = str(captured)
        response["X-Fresh-Ms"] = str(int(1000 * (FRESH_SECONDS - age)))
        return response
    except (OSError, struct.error):
        return None


@login_required
@require_GET
def frame(request, slot):
    """Serve a JPEG unless the viewer explicitly requests detection metadata."""
    if slot not in SLOTS:
        raise Http404
    if request.GET.get("latest") == "1":
        previous = None

        def latest_sample():
            nonlocal previous
            response, previous = latest_channel_data(request, slot, previous)
            delay = LIVE_SAMPLE_SECONDS if previous and previous[0] == "active" else 1.5
            return response, delay

        if request.GET.get("stream") in ("1", "once"):
            return stream(request, latest_sample)
        return latest_sample()[0]
    if request.GET.get("stream") in ("1", "once") and request.GET.get("analysis") == "1":
        previous = None

        def sample():
            nonlocal previous
            response = channel_data(slot, True, previous)
            if response.status_code == 304:
                return None, 0.15
            previous = None
            if response.status_code == 200:
                previous = (
                    int(response["X-Camera-Revision"]),
                    float(response["X-Captured-At"]),
                    response.has_header("X-Detection-Bytes"),
                )
                if previous[2] and request.headers.get("X-Mosaic-Tab"):
                    size = int(response["X-Detection-Bytes"])
                    ref = shared_frame(request, response.content[size:])
                    if ref:
                        response["X-Mosaic-Frame"] = ref
                        response.content = response.content[:size]
            return response, 0.15 if response["X-Camera-State"] == "active" else 1.5

        return stream(request, sample)
    return channel_data(slot, request.GET.get("analysis") == "1")


def latest_channel_data(request, slot, previous):
    camera = MonitorCamera.objects.filter(slot=slot).first()
    state = "active" if camera and camera.active else "stopped" if camera else "empty"
    revision = camera.revision if camera else 0
    response = HttpResponse(status=204)
    key = (state, revision, None, None)
    if state == "active":
        observation = read_frame(camera, True, observation=True)
        last_video = (revision, previous[2], False) if previous and previous[:2] == key[:2] else None
        video = read_frame(camera, False, last_video)
        # If the result is the only available capture, keep showing it until it expires.
        if observation and (video is None or float(video["X-Captured-At"]) < observation["captured"]):
            result = read_frame(camera, True)
            if result:
                result.content = result.content[int(result["X-Detection-Bytes"]) :]
                video = result
        if video is not None:
            captured = float(video["X-Captured-At"])
            key = (state, revision, captured, observation["captured"] if observation else None)
            if previous == key:
                return None, key
            unchanged = previous is not None and previous[:3] == key[:3]
            meta = json.dumps(observation, separators=(",", ":")).encode()
            jpeg = b"" if unchanged else video.content
            ref = shared_frame(request, jpeg) if jpeg else None
            response = HttpResponse(meta + (b"" if ref else jpeg), content_type="application/octet-stream")
            response["X-Observation-Bytes"] = str(len(meta))
            response["X-Captured-At"] = video["X-Captured-At"]
            response["X-Fresh-Ms"] = video["X-Fresh-Ms"]
            if unchanged:
                response["X-Video-Unchanged"] = "1"
            if ref:
                response["X-Mosaic-Frame"] = ref
    if previous == key:
        return None, key
    response["X-Camera-State"] = state
    response["X-Camera-Revision"] = str(revision)
    return response, key


def channel_data(slot, analysis, previous=None):
    camera = MonitorCamera.objects.filter(slot=slot).first()
    response = HttpResponse(status=204)
    if camera and camera.active:
        result = read_frame(camera, True, previous) if analysis else None
        response = result or read_frame(camera, False, previous) or response
    response["X-Camera-State"] = "active" if camera and camera.active else "stopped" if camera else "empty"
    response["X-Camera-Revision"] = str(camera.revision if camera else 0)
    return response


@login_required
@require_POST
@transaction.atomic
def control(request, slot):
    if slot not in SLOTS:
        raise Http404
    Installation.objects.select_for_update().get(pk=1)
    camera = MonitorCamera.objects.filter(slot=slot).first()
    revision = camera.revision if camera else 0
    action = request.POST.get("action")
    if ("endpoint" in request.POST or "vertical" in request.POST) and not request.user.is_administrator:
        return JsonResponse({"error": "Solo administración puede configurar la cámara."}, status=403)
    if str(revision) != request.POST.get("revision"):
        return JsonResponse(
            {"error": "La cámara cambió. Actualiza la página antes de continuar."}, status=409
        )
    if action not in ("start", "stop"):
        return JsonResponse({"error": "Acción de cámara desconocida."}, status=400)
    if camera is None:
        camera = MonitorCamera(slot=slot)
    if action == "start" and "vertical" in request.POST:
        if request.POST["vertical"] not in ("0", "1") or camera.active:
            return JsonResponse({"error": "Elige la orientación con la cámara detenida."}, status=400)
        camera.vertical = request.POST["vertical"] == "1"
    if action == "start" and "endpoint" in request.POST:
        try:
            camera.endpoint = camera_input(request.POST["endpoint"])
        except ValueError as error:
            return JsonResponse({"error": str(error)}, status=400)
    if not camera.endpoint:
        return JsonResponse({"error": "Configura primero la cámara."}, status=400)
    camera.active = action == "start"
    camera.revision = revision + 1
    camera.save()
    AuditEvent.objects.create(
        actor=request.user,
        action=AuditEvent.Action.LIVE_CHANGED,
        details={"action": action, "monitor_slot": slot, "revision": camera.revision},
    )
    return JsonResponse({"revision": camera.revision, "active": camera.active})
