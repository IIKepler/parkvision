import base64
import json
import time
from datetime import datetime
from datetime import timezone as utc

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.models import User
from accounts.permissions import administrator_required

from .browser_inference import shared_frame
from .live_state import fresh, gap, image_path, payload, preview_path, preview_payload, zone_snapshot
from .live_stream import stream
from .live_transport import MAX_JPEG, camera_input, validate_endpoint
from .models import (
    AuditEvent,
    Installation,
    LiveCamera,
    LiveExpiry,
    LiveParkingZone,
    LiveSession,
    MonitorCamera,
)
from .zone_geometry import polygon_from_vertices


def visible_alerts(user):
    alerts = LiveExpiry.objects.select_related("stay__session__camera", "stay__zone")
    return (
        alerts
        if user.is_administrator
        else alerts.filter(stay__session__camera__is_enabled=True, stay__zone__is_enabled=True)
    )


def camera_for(user):
    query = LiveCamera.objects.all()
    return query if user.is_administrator else query.filter(is_enabled=True)


def monitor_inventory(user):
    camera = camera_for(user).first()
    channels = list(MonitorCamera.objects.order_by("slot"))
    occupied = {channel.slot for channel in channels}
    available = next((slot for slot in MonitorCamera.SLOTS if slot not in occupied), None)
    return camera, channels, 1 if camera is None else available


@login_required
@require_http_methods(["GET", "POST"])
def monitor(request):
    error = ""
    status = 200
    if request.method == "POST":
        with transaction.atomic():
            Installation.objects.select_for_update().get(pk=1)
            actor = get_object_or_404(User, pk=request.user.pk, is_active=True)
            if not actor.is_administrator:
                raise PermissionDenied
            camera, channels, slot = monitor_inventory(actor)
            if slot is None or str(slot) != request.POST.get("slot"):
                error = "La lista de cámaras ha cambiado. Revisa el mosaico antes de añadir otra."
                status = 409
            else:
                try:
                    endpoint = camera_input(request.POST.get("endpoint"))
                    if (camera and camera.endpoint == endpoint) or any(
                        c.endpoint == endpoint for c in channels
                    ):
                        raise ValueError("Esta dirección ya está configurada en otra cámara.")
                except ValueError as exc:
                    error, status = str(exc), 400
                else:
                    if slot == 1:
                        LiveCamera.objects.create(id=1, name="Cámara 1", endpoint=endpoint)
                    else:
                        MonitorCamera.objects.create(slot=slot, endpoint=endpoint)
                    AuditEvent.objects.create(
                        actor=actor,
                        action=AuditEvent.Action.LIVE_CHANGED,
                        details={"action": "add", "monitor_slot": slot},
                    )
                    return redirect("live_monitor")
    else:
        camera, channels, slot = monitor_inventory(request.user)
    return render(
        request,
        "operations/live_monitor.html",
        dict(
            title="Cámara en vivo",
            nav="monitoring",
            camera=camera,
            monitor_slots=channels,
            next_slot=slot,
            add_error=error,
            entered_endpoint=request.POST.get("endpoint", ""),
            live_zones=camera.zones.order_by("pk") if camera else [],
            live_alerts=visible_alerts(request.user).filter(acknowledged_at=None)[:20],
        ),
        status=status,
    )


@administrator_required
@require_GET
def plazas(request):
    return render(
        request,
        "operations/live_plazas.html",
        dict(
            title="Plazas",
            nav="plazas",
            maqueta_available=settings.MAQUETA_MAP,
            maqueta_map=settings.MAQUETA_MAP and request.GET.get("layout") != "editable",
        ),
    )


@login_required
@require_GET
def state(request):
    latest = request.GET.get("latest") == "1"
    if request.GET.get("stream") == "1" and request.GET.get("with_frame") == "1":
        after = request.GET.get("after")
        previous = None
        heartbeat = 0

        def sample():
            nonlocal after, previous, heartbeat
            camera = camera_for(request.user).first()
            active = camera and camera.is_enabled and camera.desired != "stopped"
            now = time.monotonic()
            # A new analysis or preview wakes the viewer immediately. Recheck
            # freshness/status periodically even if the worker has stopped.
            analyzing = (
                active
                and camera.result_seq == camera.image_seq
                and fresh(camera.result_at, timezone.now())
                and fresh(camera.received_at, timezone.now())
            )
            preview = preview_payload(camera) if active and (latest or not analyzing) else None
            marker = camera and (
                camera.generation,
                camera.revision,
                camera.desired,
                camera.image_seq,
                camera.result_seq,
                camera.status,
                camera.reason,
                camera.is_enabled,
                preview and preview["image_seq"],
            )
            delay = 0.05 if active else 1
            if marker == previous and now < heartbeat:
                return None, delay
            previous, heartbeat = marker, now + (0.5 if active else 1)
            result = state_data(camera, True, after, request=request, latest=latest)
            if result["frame"]:
                after = result["frame"]["key"]
            return JsonResponse(result), delay

        return stream(request, sample)
    camera = camera_for(request.user).first()
    return JsonResponse(
        state_data(
            camera,
            request.GET.get("with_frame") == "1",
            request.GET.get("after"),
            request=request,
            latest=latest,
        )
    )


def state_data(camera, with_frame, after, *, request=None, latest=False):
    data = payload(camera) if camera else None
    response = {"camera": data}
    if with_frame:
        response["frame"] = None
        if data:
            snapshot = (
                data if data["desired"] == "running" and data["observed"] else data.get("preview") or data
            )
            preview = data.get("preview")
            if latest:
                snapshot = (
                    preview
                    if preview and (not data["image_fresh"] or preview["image_seq"] >= data["image_seq"])
                    else data
                )
            kind = "preview" if snapshot.get("is_preview") else "analysis"
            key = f"{kind}:{snapshot['generation']}/{snapshot['image_seq']}"
            if snapshot["image_fresh"] and after != key:
                path = (preview_path if kind == "preview" else image_path)(
                    snapshot["generation"], snapshot["image_seq"]
                )
                try:
                    info = path.stat()
                    if 0 < info.st_size <= MAX_JPEG and fresh(
                        datetime.fromtimestamp(info.st_mtime, utc.utc), timezone.now()
                    ):
                        with path.open("rb") as stream:
                            jpeg = stream.read(MAX_JPEG + 1)
                        if 0 < len(jpeg) <= MAX_JPEG:
                            ref = (
                                shared_frame(request, jpeg)
                                if request and (latest or kind == "analysis")
                                else None
                            )
                            response["frame"] = (
                                {"key": key, "ref": ref}
                                if ref
                                else {"key": key, "jpeg": base64.b64encode(jpeg).decode("ascii")}
                            )
                except OSError:
                    pass
    return response


@login_required
@require_GET
def frame(request, generation, sequence):
    camera = get_object_or_404(camera_for(request.user), generation=generation)
    if sequence <= 0 or sequence > camera.image_seq:
        raise Http404
    if not payload(camera)["image_fresh"]:
        raise Http404
    try:
        path = image_path(generation, sequence)
        captured_at = datetime.fromtimestamp(path.stat().st_mtime, utc.utc)
        if not fresh(captured_at, timezone.now()):
            raise Http404
        image = path.read_bytes()
    except OSError:
        raise Http404 from None
    response = HttpResponse(image, content_type="image/jpeg")
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


@login_required
@require_GET
def preview_frame(request, generation, sequence):
    camera = get_object_or_404(camera_for(request.user), generation=generation)
    preview = preview_payload(camera)
    if not preview or sequence <= 0 or sequence > preview["image_seq"]:
        raise Http404
    try:
        path = preview_path(generation, sequence)
        if not fresh(datetime.fromtimestamp(path.stat().st_mtime, utc.utc), timezone.now()):
            raise Http404
        image = path.read_bytes()
    except OSError:
        raise Http404 from None
    response = HttpResponse(image, content_type="image/jpeg")
    response["Cache-Control"] = "private, no-store"
    response["X-Content-Type-Options"] = "nosniff"
    return response


def finish(camera, now):
    for session in camera.sessions.select_for_update().filter(ended_at=None):
        gap(session, now, "Monitoreo detenido; continuidad por verificar.")
        session.ended_at = now
        session.save(update_fields=["ended_at"])
    camera.received_at = camera.result_at = None
    camera.image_seq = camera.result_seq = 0


@login_required
@require_POST
def control(request):
    try:
        data = json.loads(request.body)
        if not isinstance(data, dict):
            raise ValueError("Solicitud inválida.")
        with transaction.atomic():
            Installation.objects.select_for_update().get(pk=1)
            actor = get_object_or_404(User, pk=request.user.pk, is_active=True)
            action = data.get("action")
            if action in {"configure", "probe", "zone", "delete_zone"} and not actor.is_administrator:
                return JsonResponse(
                    {"error": "Solo administración puede configurar la cámara y sus zonas."}, status=403
                )
            camera = LiveCamera.objects.select_for_update().first()
            if camera is None:
                if action != "configure":
                    raise ValueError("Configura primero la cámara.")
                camera = LiveCamera(id=1)
            elif data.get("revision") != camera.revision or data.get("generation") != camera.generation:
                return JsonResponse(
                    {"error": "La configuración cambió. Actualiza la pantalla antes de continuar."},
                    status=409,
                )
            now = timezone.now()
            if action == "configure":
                if camera.desired != "stopped":
                    raise ValueError("Detén la cámara antes de configurarla.")
                name = str(data.get("name", "")).strip()
                if not name or len(name) > 120 or type(data.get("enabled")) is not bool:
                    raise ValueError("Nombre o habilitación inválidos.")
                camera.endpoint = camera_input(data.get("endpoint"))
                vertical = data.get("vertical", camera.vertical)
                if type(vertical) is not bool:
                    raise ValueError("Orientación inválida.")
                if vertical != camera.vertical and camera.zones.filter(is_enabled=True).exists():
                    raise ValueError(
                        "Deshabilita las zonas activas antes de cambiar la orientación y vuelve a calibrarlas."
                    )
                camera.vertical = vertical
                camera.name, camera.is_enabled = name, data["enabled"]
                camera.revision += 1
                camera.generation += 1
            else:
                if not actor.is_administrator and not camera.is_enabled:
                    raise Http404
                if action in {"probe", "start"}:
                    if not camera.is_enabled:
                        raise ValueError("Habilita la cámara antes de conectar.")
                    if camera.desired != "stopped" and not (action == "start" and camera.desired == "probe"):
                        raise ValueError("Detén la sesión actual antes de iniciar otra.")
                    validate_endpoint(camera.endpoint)
                    finish(camera, now)
                    camera.generation += 1
                    camera.desired = "probe" if action == "probe" else "running"
                    camera.status, camera.reason = "Conectando", ""
                    camera.requested_at = now
                    if action == "start":
                        zones = zone_snapshot(camera)
                        LiveSession.objects.create(
                            camera=camera, generation=camera.generation, created_by=actor, zones=zones
                        )
                elif action == "stop":
                    finish(camera, now)
                    camera.desired, camera.status, camera.reason = "stopped", "Detenida", ""
                    camera.generation += 1
                elif action == "delete_zone":
                    if camera.desired == "running":
                        raise ValueError("Detén el análisis antes de eliminar una plaza.")
                    if data.get("confirmed") is not True:
                        raise ValueError("Confirma el borrado de la plaza y su historial.")
                    from .live_zone_delete import delete_zone

                    zone = get_object_or_404(LiveParkingZone, pk=data.get("zone"), camera=camera)
                    delete_zone(zone, actor)
                    camera.revision += 1
                elif action in {"zone", "limit"}:
                    if camera.desired == "running":
                        raise ValueError("Detén el monitoreo antes de cambiar la configuración de una plaza.")
                    zone = (
                        get_object_or_404(LiveParkingZone, pk=data["zone"], camera=camera)
                        if data.get("zone")
                        else LiveParkingZone(camera=camera)
                    )
                    if action == "limit" and (not zone.pk or not zone.is_enabled or not zone.is_visitor):
                        raise ValueError("Selecciona una plaza de visita habilitada.")
                    limit = data.get("limit")
                    if type(limit) is not int or not 60 <= limit <= 604800:
                        raise ValueError("El límite debe estar entre 1 minuto y 7 días.")
                    zone.visitor_limit_seconds = limit
                    if action == "zone":
                        try:
                            generation, sequence, stamp = signing.loads(
                                data.get("image_proof", ""), salt="live-frame", max_age=3
                            )
                            proof_valid = (
                                generation == camera.generation
                                and 0 < sequence <= camera.image_seq
                                and fresh(datetime.fromtimestamp(stamp, utc.utc), now)
                            )
                        except (signing.BadSignature, ValueError, TypeError):
                            proof_valid = False
                        if not fresh(camera.received_at, now) or not proof_valid:
                            raise ValueError("Prueba la conexión y dibuja sobre una imagen reciente.")
                        polygon_from_vertices(data.get("vertices"))
                        name = str(data.get("name", "")).strip()
                        if (
                            not name
                            or len(name) > 100
                            or type(data.get("visitor")) is not bool
                            or type(data.get("enabled")) is not bool
                        ):
                            raise ValueError("Nombre o tipo de plaza inválidos.")
                        zone.name, zone.vertices = name, data["vertices"]
                        zone.is_enabled, zone.is_visitor = data["enabled"], data["visitor"]
                    zone.revision += 1
                    zone.save()
                    if action == "zone" and "accessible" in data:
                        from .models import LiveMapPlacement

                        if type(data["accessible"]) is not bool or (data["accessible"] and zone.is_visitor):
                            raise ValueError("Elige visita o accesible, sin marcar ambos tipos.")
                        placement = LiveMapPlacement.objects.filter(zone=zone).first()
                        if placement:
                            placement.accessible = data["accessible"]
                            placement.save(update_fields=["accessible"])
                        elif data["accessible"]:
                            LiveMapPlacement.objects.create(
                                zone=zone, x=10, y=10, width=10, height=20, accessible=True
                            )
                    camera.revision += 1
                else:
                    raise ValueError("Acción no disponible.")
            camera.save()
            AuditEvent.objects.create(
                actor=actor,
                action=AuditEvent.Action.LIVE_CHANGED,
                details={
                    "action": action,
                    "camera_id": camera.pk,
                    "revision": camera.revision,
                    "generation": camera.generation,
                },
            )
            return JsonResponse({"camera": payload(camera)})
    except (ValueError, TypeError, KeyError, ValidationError) as error:
        message = "; ".join(error.messages) if isinstance(error, ValidationError) else str(error)
        return JsonResponse({"error": message or "Solicitud inválida."}, status=400)


@login_required
@require_POST
def acknowledge(request, pk):
    with transaction.atomic():
        Installation.objects.select_for_update().get(pk=1)
        actor = get_object_or_404(User, pk=request.user.pk, is_active=True)
        alert = get_object_or_404(visible_alerts(actor).select_for_update(of=("self",)), pk=pk)
        if alert.acknowledged_at is None:
            alert.acknowledged_at, alert.acknowledged_by = timezone.now(), actor
            alert.save(update_fields=["acknowledged_at", "acknowledged_by"])
            AuditEvent.objects.create(actor=actor, action="alert_reviewed", details={"live_expiry_id": pk})
    from django.shortcuts import redirect

    return redirect("live_history")


@login_required
@require_GET
def history(request):
    sessions = LiveSession.objects.filter(camera__in=camera_for(request.user))
    page = Paginator(sessions.prefetch_related("events", "stays"), 10).get_page(request.GET.get("page"))
    return render(
        request,
        "operations/live_history.html",
        dict(
            title="Historial en vivo",
            nav="alerts",
            page_obj=page,
            live_alerts=visible_alerts(request.user).order_by("-pk")[:100],
        ),
    )
