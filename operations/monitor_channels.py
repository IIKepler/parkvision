"""Independent, view-only feeds in the live monitor."""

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


def frame_path(slot):
    return cache_dir() / f"monitor-{slot}.frame"


def publish_frame(camera, packet):
    _, captured, jpeg = packet
    path = frame_path(camera.slot)
    if jpeg is None:
        path.unlink(missing_ok=True)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_bytes(HEADER.pack(camera.revision, captured) + jpeg)
    os.replace(temp, path)


@login_required
@require_GET
def frame(request, slot):
    if slot not in SLOTS:
        raise Http404
    camera = MonitorCamera.objects.filter(slot=slot).first()
    response = HttpResponse(status=204)
    if camera and camera.active:
        try:
            with frame_path(slot).open("rb") as stream:
                revision, captured = HEADER.unpack(stream.read(HEADER.size))
                age = time.time() - captured
                if revision == camera.revision and 0 <= age < FRESH_SECONDS:
                    jpeg = stream.read(MAX_JPEG + 1)
                    if 0 < len(jpeg) <= MAX_JPEG:
                        response = HttpResponse(jpeg, content_type="image/jpeg")
                        response["X-Fresh-Ms"] = str(int(1000 * (FRESH_SECONDS - age)))
        except (OSError, struct.error):
            pass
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
