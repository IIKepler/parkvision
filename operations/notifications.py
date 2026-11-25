"""Authenticated observation of local processing faults and pending zone alerts."""

from datetime import timedelta

from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import F, Q
from django.db.models.functions import Coalesce
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from accounts.models import User

from .models import AuditEvent, Installation, ParkingZone, ProcessingAlert, VideoAnalysis, VisitAlert
from .parking_views import visible_expiries
from .reports import timecode
from .visits import observe_visits, visible_visits
from .zone_views import visible_alerts


def visible_jobs(user):
    jobs = VideoAnalysis.objects.select_related("source")
    return jobs if user.is_administrator else jobs.filter(source__is_enabled=True)


def processing_alerts(user):
    return ProcessingAlert.objects.filter(analysis__in=visible_jobs(user)).select_related("analysis__source")


def observe_processing(user):
    now = timezone.now()
    jobs = visible_jobs(user)
    stalled = (
        jobs.filter(status__in=["queued", "running"])
        .annotate(last_result=Coalesce("result_at", "started_at", "created_at"))
        .filter(last_result__lt=now - timedelta(seconds=30))
    )
    from .models import LiveCamera

    if LiveCamera.objects.filter(is_enabled=True, desired="running").exists():
        stalled = stalled.exclude(status="queued")
    for job in stalled.exclude(processing_alerts__kind=ProcessingAlert.Kind.STALLED).iterator():
        ProcessingAlert.objects.get_or_create(
            analysis=job,
            kind=ProcessingAlert.Kind.STALLED,
            defaults={
                "reason": "El análisis lleva más de 30 segundos sin entregar resultados. Revisa el procesador local."
            },
        )
    for job in (
        jobs.filter(status="failed").exclude(processing_alerts__kind=ProcessingAlert.Kind.FAILED).iterator()
    ):
        ProcessingAlert.objects.get_or_create(
            analysis=job,
            kind=ProcessingAlert.Kind.FAILED,
            defaults={"reason": job.error or "El procesamiento se interrumpió sin un motivo disponible."},
        )
    processing_alerts(user).filter(kind="stalled", resolved_at=None).filter(
        ~Q(analysis__status__in=["queued", "running"]) | Q(analysis__result_at__gt=F("created_at"))
    ).update(resolved_at=now)


@login_required
@require_POST
def notification_feed(request):
    # POST + CSRF: checking also records newly observed processing incidents.
    observe_processing(request.user)
    observe_visits(request.user)
    from .models import OperationalVisitExpiry
    from .operational_visits import observe

    observe()
    operational = OperationalVisitExpiry.objects.filter(acknowledged_at=None)
    presence = visible_alerts(request.user).filter(state="pending")
    technical = processing_alerts(request.user).filter(acknowledged_at=None, resolved_at=None)
    visits = VisitAlert.objects.filter(visit__in=visible_visits(request.user), acknowledged_at=None)
    items = [
        {
            "id": f"zone-{alert.pk}",
            "title": alert.evaluation.get_rule_display(),
            "reason": alert.reason,
            "source": alert.evaluation.analysis.source.name,
            "zone": alert.evaluation.zone_name,
            "created_at": alert.created_at.isoformat(),
            "detail": f"MP4 · {alert.start_seconds} s · duración {alert.duration_seconds} s",
            "sound": alert.evaluation.rule != ParkingZone.Rule.PRESENCE,
            "url": reverse("alert_detail", args=[alert.pk]),
        }
        for alert in presence.select_related("evaluation__analysis__source")[:20]
    ]
    items.extend(
        {
            "id": f"processing-{alert.pk}",
            "title": alert.get_kind_display(),
            "reason": alert.reason,
            "source": alert.analysis.source.name,
            "zone": "",
            "created_at": alert.created_at.isoformat(),
            "detail": f"Análisis #{alert.analysis_id}",
            "sound": alert.kind == "stalled",
            "url": reverse("processing_alert_detail", args=[alert.pk]),
        }
        for alert in technical[:20]
    )
    items.extend(
        {
            "id": f"visit-{alert.pk}",
            "title": "Visita con tiempo excedido",
            "reason": alert.reason,
            "source": alert.visit.session.analysis.source.name,
            "zone": alert.visit.entry.evaluation.zone_name,
            "created_at": alert.created_at.isoformat(),
            "detail": f"Visita #{alert.visit_id} · MP4 · ingreso {timecode(alert.visit.entry.timestamp_ms)} · límite {timecode(alert.visit.due_ms)} · exceso al aviso {timecode(max(0, alert.observed_ms - alert.visit.due_ms))}",
            "sound": False,
            "url": reverse("visit_detail", args=[alert.visit_id]),
        }
        for alert in visits.select_related("visit__entry__evaluation", "visit__session__analysis__source")[
            :20
        ]
    )
    items.sort(key=lambda item: item["created_at"], reverse=True)
    parking = visible_expiries(request.user).filter(acknowledged_at=None)
    items.extend(
        {
            "id": f"parking-{a.pk}",
            "title": "Plazo de estacionamiento excedido",
            "reason": "Visita con límite alcanzado. Requiere revisión del guardia.",
            "source": a.playback.source.name,
            "zone": a.zone_name,
            "created_at": a.created_at.isoformat(),
            "detail": f"{a.playback.get_mode_display()} · sesión #{a.playback_id} · límite {timecode(a.due_ms)}",
            "sound": False,
            "url": reverse("parking_evidence", args=[a.pk]),
        }
        for a in parking.order_by("-pk")[:20]
    )
    from .live_views import visible_alerts as visible_live_alerts

    live = visible_live_alerts(request.user).filter(acknowledged_at=None)
    items.extend(
        dict(
            id=f"live-{a.pk}",
            title="Plazo de plaza en vivo excedido",
            reason=a.reason,
            source=a.stay.session.camera.name,
            zone=a.stay.zone_name,
            created_at=a.created_at.isoformat(),
            detail=f"En vivo · sesión #{a.stay.session_id} · hora del servidor",
            sound=False,
            url=reverse("live_history"),
        )
        for a in live.order_by("-pk")[:20]
    )
    items.extend(
        dict(
            id=f"operational-{a.pk}",
            title="Plazo de visita alcanzado",
            reason="Sin salida confirmada. Requiere revisión del guardia.",
            source="Registro manual",
            zone="",
            created_at=a.created_at.isoformat(),
            detail=f"Visita #{a.visit_id} · hora del servidor",
            sound=False,
            url=reverse("visit_list"),
        )
        for a in operational.order_by("-pk")[:20]
    )
    items.sort(key=lambda item: item["created_at"], reverse=True)
    from .notification_reviews import decorate

    decorate(items)
    return JsonResponse(
        {
            "items": items,
            "total": presence.count()
            + technical.count()
            + visits.count()
            + parking.count()
            + live.count()
            + operational.count(),
        }
    )


@login_required
@require_GET
def processing_alert_list(request):
    return render(
        request,
        "operations/processing_alerts.html",
        {
            "title": "Alertas del procesamiento",
            "nav": "alerts",
            "page_obj": Paginator(processing_alerts(request.user), 20).get_page(request.GET.get("page")),
        },
    )


@login_required
@require_GET
def processing_alert_detail(request, pk):
    alert = get_object_or_404(processing_alerts(request.user), pk=pk)
    return render(
        request,
        "operations/processing_alert.html",
        {
            "title": "Alerta del procesamiento",
            "nav": "alerts",
            "alert": alert,
        },
    )


@login_required
@require_POST
def processing_alert_acknowledge(request, pk):
    with transaction.atomic():
        Installation.objects.select_for_update().get(pk=1)
        actor = get_object_or_404(User, pk=request.user.pk, is_active=True)
        alert = get_object_or_404(processing_alerts(actor).select_for_update(of=("self",)), pk=pk)
        if alert.acknowledged_at is None:
            alert.acknowledged_at, alert.acknowledged_by = timezone.now(), actor
            alert.save(update_fields=["acknowledged_at", "acknowledged_by"])
            AuditEvent.objects.create(
                actor=actor, action="alert_reviewed", details={"processing_alert_id": pk}
            )
    return redirect("processing_alert_detail", pk=pk)
