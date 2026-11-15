import json
from datetime import datetime
from datetime import timezone as utc

from django.contrib.auth.decorators import login_required
from django.core import signing
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from accounts.models import User

from .live_state import fresh, gap, image_path, payload, preview_path, preview_payload, zone_snapshot
from .live_transport import validate_endpoint
from .models import AuditEvent, Installation, LiveCamera, LiveExpiry, LiveParkingZone, LiveSession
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


@login_required
@require_GET
def monitor(request):
    camera = camera_for(request.user).first()
    return render(
        request,
        "operations/live_monitor.html",
        dict(
            title="Cámara en vivo",
            nav="monitoring",
            camera=camera,
            live_zones=camera.zones.order_by("pk") if camera else [],
            live_alerts=visible_alerts(request.user).filter(acknowledged_at=None)[:20],
        ),
    )


@login_required
@require_GET
def state(request):
    camera = camera_for(request.user).first()
    return JsonResponse({"camera": payload(camera) if camera else None})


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
            if action in {"configure", "probe", "zone"} and not actor.is_administrator:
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
                camera.endpoint = validate_endpoint(data.get("endpoint"))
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
                        if not zones:
                            raise ValueError("Configura al menos una plaza para iniciar la detección.")
                        LiveSession.objects.create(
                            camera=camera, generation=camera.generation, created_by=actor, zones=zones
                        )
                elif action == "stop":
                    finish(camera, now)
                    camera.desired, camera.status, camera.reason = "stopped", "Detenida", ""
                    camera.generation += 1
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
