import json

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from accounts.models import User

from .alert_evidence import parking_scene
from .models import AuditEvent, ParkingExpiry, ParkingPlayback, ParkingZone, VideoSource
from .parking import advance, build_timeline, check_expiries, initial_states, payload, snapshot, transition


def sources(user):
    return VideoSource.objects.all() if user.is_administrator else VideoSource.objects.filter(is_enabled=True)


def current_zones(source):
    return source.zones.filter(is_enabled=True, is_parking=True)


def visible_payload(run, user):
    result = payload(run)
    if not user.is_administrator:
        allowed = set(current_zones(run.source).values_list("pk", flat=True))
        result["zones"] = [z for z in result["zones"] if z["id"] in allowed]
        result["states"] = {k: v for k, v in result["states"].items() if int(k) in allowed}
        result["alerts"] = [a for a in result["alerts"] if a["zone_key"] in allowed]
    return result


@login_required
@require_GET
def state(request, pk):
    source = get_object_or_404(sources(request.user), pk=pk)
    run = source.parking_playbacks.first()
    return JsonResponse(
        {"run": visible_payload(run, request.user) if run else None, "zones": snapshot(current_zones(source))}
    )


@login_required
@require_POST
def control(request, pk):
    try:
        data = json.loads(request.body)
        if not isinstance(data, dict):
            raise ValueError("Solicitud inválida.")
        with transaction.atomic():
            # Serialize sessions for this source and recheck the actor after acquiring lock.
            source = get_object_or_404(sources(request.user).select_for_update(), pk=pk)
            actor = User.objects.get(pk=request.user.pk)
            if not actor.is_active:
                return JsonResponse({"error": "Acceso deshabilitado."}, status=403)
            if not actor.is_administrator and not source.is_enabled:
                return JsonResponse({"error": "Fuente no disponible."}, status=403)
            action = data.get("action")
            zones = snapshot(current_zones(source))
            if action == "ensure":
                latest = (
                    source.parking_playbacks.select_for_update(of=("self",))
                    .select_related("analysis")
                    .first()
                )
                analysis = source.analyses.filter(status="completed").first()
                if latest:
                    compatible = (
                        latest.mode == "detection"
                        and latest.zones == zones
                        and analysis
                        and latest.analysis_id == analysis.pk
                        and latest.cursor_ms < analysis.duration_ms
                    )
                    if not compatible:
                        return JsonResponse(
                            {
                                "error": "Registro manual, finalizado o configuración cambiada. Revisa el detalle para continuar o crear un registro nuevo.",
                                "review_only": True,
                            },
                            status=409,
                        )
                    return JsonResponse({"run": visible_payload(latest, actor), "zones": zones})
                data = {**data, "mode": "detection", "speed": 1}
            if action in {"create", "ensure"}:
                mode, speed = data.get("mode"), data.get("speed", 1)
                if mode not in {"manual", "detection"} or type(speed) is not int or speed not in {1, 60}:
                    raise ValueError("Modo o escala inválidos.")
                analysis = source.analyses.filter(status="completed").first()
                if not zones:
                    raise ValueError("Configura al menos un espacio de estacionamiento en Zonas.")
                if analysis is None:
                    raise ValueError("Completa primero el análisis local del MP4 para conocer su duración.")
                run = ParkingPlayback.objects.create(
                    source=source,
                    analysis=analysis,
                    created_by=actor,
                    mode=mode,
                    speed=speed if mode == "manual" else 1,
                    zones=zones,
                    timeline=build_timeline(analysis, zones) if mode == "detection" else [],
                    states=initial_states(zones),
                )
            else:
                run = source.parking_playbacks.select_for_update().first()
                if not run or data.get("id") != run.pk or data.get("version") != run.version:
                    return JsonResponse(
                        {"error": "La sesión cambió en otra pestaña. Se recargó su estado."}, status=409
                    )
                if zones != run.zones:
                    return JsonResponse(
                        {"error": "Cambió la configuración de espacios. Inicia una sesión nueva."}, status=409
                    )
                if action == "tick":
                    if run.analysis is None:
                        raise ValueError("El análisis ya no está disponible. Inicia otra sesión.")
                    cursor = data.get("cursor_ms")
                    if type(cursor) is not int or not 0 <= cursor <= run.analysis.duration_ms:
                        raise ValueError("Posición del MP4 inválida.")
                    delta = cursor - run.cursor_ms
                    if delta > 10000:
                        raise ValueError("Salto de video: reanuda desde la posición guardada.")
                    advance(run, cursor)
                elif action == "occupancy":
                    key, value = data.get("zone"), data.get("state")
                    if (
                        run.mode != "manual"
                        or str(key) not in run.states
                        or value not in {"occupied", "free", "unknown"}
                    ):
                        raise ValueError("El control manual solo está disponible en Prueba manual.")
                    transition(run, key, value, run.clock_ms)
                    check_expiries(run, run.clock_ms)
                else:
                    raise ValueError("Acción inválida.")
                run.version += 1
                run.save(update_fields=["version", "cursor_ms", "clock_ms", "states"])
            if action != "tick":
                AuditEvent.objects.create(
                    actor=actor,
                    action=AuditEvent.Action.SIMULATION_CHANGED,
                    details={
                        "parking_playback": run.pk,
                        "action": action,
                        "mode": run.mode,
                        "zone": data.get("zone"),
                    },
                )
        return JsonResponse({"run": visible_payload(run, actor), "zones": zones})
    except (ValueError, TypeError, json.JSONDecodeError) as error:
        return JsonResponse({"error": str(error)}, status=400)


def visible_expiries(user):
    alerts = ParkingExpiry.objects.filter(playback__source__in=sources(user)).select_related(
        "playback__source"
    )
    return (
        alerts
        if user.is_administrator
        else alerts.filter(zone_key__in=ParkingZone.objects.filter(is_enabled=True).values("pk"))
    )


@login_required
@require_GET
def alerts(request):
    return render(
        request,
        "operations/parking_alerts.html",
        {
            "title": "Plazos de estacionamiento",
            "nav": "alerts",
            "alerts": visible_expiries(request.user).order_by("-pk")[:200],
        },
    )


@login_required
@require_POST
def acknowledge(request, pk):
    with transaction.atomic():
        alert = get_object_or_404(visible_expiries(request.user).select_for_update(of=("self",)), pk=pk)
        if alert.acknowledged_at is None:
            alert.acknowledged_at, alert.acknowledged_by = timezone.now(), request.user
            alert.save(update_fields=["acknowledged_at", "acknowledged_by"])
            AuditEvent.objects.create(
                actor=request.user,
                action=AuditEvent.Action.ALERT_REVIEWED,
                details={"parking_expiry": alert.pk},
            )
    return redirect("parking_alerts")


@login_required
@require_GET
def evidence(request, pk):
    alert = get_object_or_404(visible_expiries(request.user).select_related("playback__analysis"), pk=pk)
    scene = parking_scene(alert, request.user)
    if request.GET.get("imagen") == "svg":
        return render(request, "partials/alert_scene.svg", {"scene": scene}, content_type="image/svg+xml")
    return render(
        request,
        "operations/parking_evidence.html",
        {
            "title": f"Evidencia de estacionamiento #{alert.pk}",
            "nav": "alerts",
            "alert": alert,
            "scene": scene,
        },
    )
