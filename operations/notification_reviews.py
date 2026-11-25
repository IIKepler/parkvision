"""Revisión común de avisos con decisiones conservadas en auditoría append-only."""

from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from accounts.models import User

from .models import AuditEvent, Installation, OperationalVisitExpiry, VisitAlert
from .visits import visible_visits


def alert_for(user, key):
    from .live_views import visible_alerts as live_alerts
    from .notifications import processing_alerts
    from .parking_views import visible_expiries
    from .zone_views import visible_alerts

    queries = {
        "zone": visible_alerts(user),
        "processing": processing_alerts(user),
        "visit": VisitAlert.objects.filter(visit__in=visible_visits(user)),
        "parking": visible_expiries(user),
        "live": live_alerts(user),
        "operational": OperationalVisitExpiry.objects.all(),
    }
    kind, _, pk = key.partition("-")
    if kind not in queries or not pk.isdigit():
        from django.http import Http404

        raise Http404
    return get_object_or_404(queries[kind], pk=pk)


def decisions(key):
    return AuditEvent.objects.filter(action="alert_reviewed", details__notification_key=key).order_by("-pk")


def decorate(items):
    versions = {}
    for record in AuditEvent.objects.filter(
        action="alert_reviewed", details__notification_key__in=[item["id"] for item in items]
    ).order_by("-pk"):
        versions.setdefault(record.details["notification_key"], record.pk)
    for item in items:
        item["review_url"] = reverse("notification_review", args=[item["id"]])
        item["history_url"] = reverse("notification_history", args=[item["id"]])
        item["review_version"] = versions.get(item["id"], 0)
    return items


@login_required
@require_POST
def review(request, key):
    decision = request.POST.get("decision")
    note = request.POST.get("note", "").strip()
    version = request.POST.get("version", "")
    if decision not in {"confirmed", "dismissed"} or not version.isdigit():
        return JsonResponse({"error": "Selecciona una decisión válida y actualiza el aviso."}, status=400)
    if len(note) > 500 or (decision == "dismissed" and not note):
        return JsonResponse(
            {"error": "Para descartar escribe un motivo breve, de hasta 500 caracteres."}, status=400
        )
    with transaction.atomic():
        Installation.objects.select_for_update().get(pk=1)
        actor = get_object_or_404(User, pk=request.user.pk, is_active=True)
        alert = alert_for(actor, key)
        last = decisions(key).first()
        if int(version) != (last.pk if last else 0):
            return JsonResponse(
                {"error": "Otra pantalla revisó este aviso. Abre su historial antes de corregirlo."},
                status=409,
            )
        if last and not note:
            return JsonResponse({"error": "Indica el motivo de la corrección."}, status=400)
        # Preserve the first acknowledgement time for technical and expiry notices.
        if key.startswith("zone-"):
            previous = {"state": alert.state, "note": alert.note, "actor": alert.reviewed_by_id}
            alert.state, alert.note = decision, note
            alert.reviewed_by, alert.reviewed_at = actor, timezone.now()
            alert.save(update_fields=["state", "note", "reviewed_by", "reviewed_at"])
        else:
            previous = {
                "acknowledged_at": alert.acknowledged_at.isoformat() if alert.acknowledged_at else None
            }
            if alert.acknowledged_at is None:
                alert.acknowledged_at, alert.acknowledged_by = timezone.now(), actor
                alert.save(update_fields=["acknowledged_at", "acknowledged_by"])
        record = AuditEvent.objects.create(
            actor=actor,
            action="alert_reviewed",
            details={
                "notification_key": key,
                "decision": decision,
                "note": note,
                "previous_decision": last.pk if last else None,
                "previous_state": previous,
            },
        )
    return JsonResponse(
        {"saved": True, "version": record.pk, "history_url": reverse("notification_history", args=[key])}
    )


@login_required
@require_GET
def history(request, key):
    alert = alert_for(request.user, key)
    kind = key.partition("-")[0]
    evidence_url = {
        "zone": lambda: reverse("alert_detail", args=[alert.pk]),
        "processing": lambda: reverse("processing_alert_detail", args=[alert.pk]),
        "visit": lambda: reverse("visit_detail", args=[alert.visit_id]),
        "parking": lambda: reverse("parking_evidence", args=[alert.pk]),
        "live": lambda: reverse("live_history"),
        "operational": lambda: reverse("visit_list"),
    }[kind]()
    return render(
        request,
        "operations/notification_history.html",
        {
            "title": "Historial de revisión",
            "nav": "alerts",
            "notification_key": key,
            "evidence_url": evidence_url,
            "decisions": decisions(key).select_related("actor"),
            "review_version": decisions(key).values_list("pk", flat=True).first() or 0,
        },
    )


@login_required
@require_GET
def history_list(request):
    from django.core.paginator import Paginator
    from django.http import Http404

    visible = []
    # Visibility is checked against the current source and role, including disabled sources.
    for record in AuditEvent.objects.filter(
        action="alert_reviewed", details__has_key="notification_key"
    ).order_by("-pk"):
        try:
            alert_for(request.user, record.details["notification_key"])
        except Http404:
            continue
        visible.append(record)
    return render(
        request,
        "operations/notification_history_list.html",
        {
            "title": "Revisiones de avisos",
            "nav": "alerts",
            "records": Paginator(visible, 20).get_page(request.GET.get("page")),
        },
    )
