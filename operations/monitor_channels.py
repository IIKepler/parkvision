"""Private transport and analyzed frames for the additional live cameras."""

import json
import os
import struct
import time

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.views.decorators.http import require_GET, require_POST

from .live_state import FRESH_SECONDS, cache_dir
from .live_transport import MAX_JPEG, camera_input
from .models import AuditEvent, Installation, MonitorCamera

SLOTS = MonitorCamera.SLOTS
HEADER = struct.Struct("!Id")
BOX_LENGTH = struct.Struct("!I")
MAX_BOX_BYTES = 65536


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
    temp = path.with_name(path.name + ".tmp")
    metadata = b""
    if boxes is not None:
        encoded = json.dumps(boxes[:100], separators=(",", ":")).encode("utf-8")
        if len(encoded) > MAX_BOX_BYTES:
            raise ValueError("Resultado de detección demasiado grande.")
        metadata = BOX_LENGTH.pack(len(encoded)) + encoded
    temp.write_bytes(HEADER.pack(camera.revision, captured) + metadata + jpeg)
    os.replace(temp, path)


def read_frame(camera, analyzed):
    try:
        with frame_path(camera.slot, analyzed).open("rb") as stream:
            revision, captured = HEADER.unpack(stream.read(HEADER.size))
            age = time.time() - captured
            if revision != camera.revision or not 0 <= age < FRESH_SECONDS:
                return None
            if analyzed:
                (size,) = BOX_LENGTH.unpack(stream.read(BOX_LENGTH.size))
                if not 0 < size <= MAX_BOX_BYTES:
                    return None
                metadata = stream.read(size)
                if len(metadata) != size:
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
    camera = MonitorCamera.objects.filter(slot=slot).first()
    response = HttpResponse(status=204)
    if camera and camera.active:
        result = read_frame(camera, analyzed=True) if request.GET.get("analysis") == "1" else None
        response = result or read_frame(camera, analyzed=False) or response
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
    if "endpoint" in request.POST and not request.user.is_administrator:
        return JsonResponse({"error": "Solo administración puede configurar la cámara."}, status=403)
    if str(revision) != request.POST.get("revision"):
        return JsonResponse(
            {"error": "La cámara cambió. Actualiza la página antes de continuar."}, status=409
        )
    if action not in ("start", "stop"):
        return JsonResponse({"error": "Acción de cámara desconocida."}, status=400)
    if camera is None:
        camera = MonitorCamera(slot=slot)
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
