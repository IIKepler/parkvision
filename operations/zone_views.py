from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from accounts.models import User
from accounts.permissions import administrator_required
from accounts.services import locked_administrator

from .analysis import worker_online
from .models import AuditEvent, Installation, ParkingZone, PresenceAlert, VideoAnalysis
from .reports import build_report
from .zone_forms import AlertReviewForm, ReportFilterForm, ZoneForm
from .zones_engine import enqueue_zone


def visible_zones(user):
    zones = ParkingZone.objects.select_related("source")
    if not user.is_administrator:
        zones = zones.filter(is_enabled=True, source__is_enabled=True)
    return zones


def visible_alerts(user):
    alerts = PresenceAlert.objects.select_related(
        "evaluation__zone__source", "evaluation__analysis", "reviewed_by"
    )
    if not user.is_administrator:
        alerts = alerts.filter(evaluation__zone__is_enabled=True, evaluation__zone__source__is_enabled=True)
    return alerts


def latest_evaluation(zone):
    return zone.evaluations.filter(revision=zone.revision).order_by("-analysis_id", "-id").first()


def zone_summary(zone):
    evaluation = latest_evaluation(zone)
    if evaluation is None:
        return {"label": "Sin evaluar", "status": "none", "detail": "Sin observación"}
    if evaluation.status != "completed":
        return {
            "label": evaluation.get_status_display(),
            "status": evaluation.status,
            "detail": evaluation.error
            or ("YOLO en espera" if not worker_online() else "Evaluación pendiente"),
        }
    return {
        "label": "Presencia detectada" if evaluation.positive_samples else "Sin detección concluyente",
        "status": "completed",
        "detail": f"Análisis #{evaluation.analysis_id} · {evaluation.positive_samples}/{evaluation.samples} muestras con presencia",
    }


@login_required
@require_GET
def zone_list(request):
    page = Paginator(visible_zones(request.user), 20).get_page(request.GET.get("page"))
    for zone in page:
        zone.summary = zone_summary(zone)
    return render(
        request,
        "operations/zones.html",
        {
            "title": "Zonas",
            "nav": "zones",
            "page_obj": page,
        },
    )


@login_required
@require_GET
def zone_status(request, pk):
    return JsonResponse(zone_summary(get_object_or_404(visible_zones(request.user), pk=pk)))


@administrator_required
@require_http_methods(["GET", "POST"])
def zone_edit(request, pk=None):
    zone = get_object_or_404(ParkingZone, pk=pk) if pk else ParkingZone()
    form = ZoneForm(request.POST if request.method == "POST" else None, instance=zone)
    if request.method == "POST":
        # Form validation and save use the same serialized configuration revision.
        with transaction.atomic():
            actor = locked_administrator(request.user)
            if pk:
                zone = get_object_or_404(ParkingZone.objects.select_for_update(), pk=pk)
                form = ZoneForm(request.POST, instance=zone)
            if form.is_valid():
                saved = form.save(commit=False)
                if pk and form.has_changed():
                    saved.revision += 1
                saved.save()
                AuditEvent.objects.create(
                    actor=actor,
                    action=AuditEvent.Action.ZONE_SAVED,
                    details={"zone_id": saved.pk, "revision": saved.revision},
                )
                analysis = saved.source.analyses.filter(status="completed").first()
                if analysis:
                    enqueue_zone(saved, analysis)
                messages.success(request, "Zona guardada.")
                return redirect("zone_list")
    sources = form.fields["source"].queryset
    selected = form["source"].value()
    source = sources.filter(pk=selected).first() if str(selected).isdigit() else sources.first()
    return render(
        request,
        "operations/zone_form.html",
        {
            "title": "Editar zona" if pk else "Nueva zona",
            "nav": "zones",
            "form": form,
            "source": source,
        },
    )


@administrator_required
@require_POST
def zone_evaluate(request, pk):
    with transaction.atomic():
        actor = locked_administrator(request.user)
        zone = get_object_or_404(ParkingZone, pk=pk)
        analysis = zone.source.analyses.filter(status="completed").first()
        if (
            not zone.is_enabled
            or not analysis
            or (zone.rule != ParkingZone.Rule.PRESENCE and not zone.restriction_active)
        ):
            messages.error(
                request, "Activa la zona y su restricción, si corresponde, y completa el análisis del video."
            )
        else:
            evaluation = enqueue_zone(zone, analysis)
            AuditEvent.objects.create(
                actor=actor,
                action=AuditEvent.Action.ZONE_EVALUATED,
                details={"zone_id": zone.pk, "evaluation_id": evaluation.pk},
            )
            messages.success(request, "Evaluación solicitada sobre las detecciones guardadas.")
    return redirect("zone_list")


@login_required
@require_GET
def alert_list(request):
    state = request.GET.get("state", "pending")
    if state not in {"", *PresenceAlert.State.values}:
        return HttpResponse("Filtro inválido.", status=400)
    alerts = visible_alerts(request.user)
    if state:
        alerts = alerts.filter(state=state)
    return render(
        request,
        "operations/alerts.html",
        {
            "title": "Alertas",
            "nav": "alerts",
            "state": state,
            "states": PresenceAlert.State.choices,
            "page_obj": Paginator(alerts, 20).get_page(request.GET.get("page")),
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def alert_detail(request, pk):
    alert = get_object_or_404(visible_alerts(request.user), pk=pk)
    form = AlertReviewForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            Installation.objects.select_for_update().get(pk=1)
            actor = User.objects.get(pk=request.user.pk)
            if not actor.is_active:
                raise PermissionDenied
            alert = get_object_or_404(visible_alerts(actor).select_for_update(of=("self",)), pk=pk)
            if alert.state != "pending":
                messages.error(request, "Esta alerta ya fue revisada; se conserva la decisión registrada.")
            else:
                alert.state = form.cleaned_data["state"]
                alert.note = form.cleaned_data["note"]
                alert.reviewed_by, alert.reviewed_at = actor, timezone.now()
                alert.save(update_fields=["state", "note", "reviewed_by", "reviewed_at"])
                AuditEvent.objects.create(
                    actor=actor,
                    action=AuditEvent.Action.ALERT_REVIEWED,
                    details={"alert_id": alert.pk, "state": alert.state},
                )
                messages.success(request, "Revisión registrada.")
        return redirect("alert_detail", pk=alert.pk)
    return render(
        request,
        "operations/alert_detail.html",
        {
            "title": f"Alerta #{alert.pk}",
            "nav": "alerts",
            "alert": alert,
            "form": form,
            "bounds": alert.evaluation.bounds,
        },
    )


@login_required
@require_GET
def report_list(request):
    form = ReportFilterForm(request.user, request.GET)
    analyses = VideoAnalysis.objects.filter(status="completed").select_related("source")
    if not request.user.is_administrator:
        analyses = analyses.filter(source__is_enabled=True)
    if not form.is_valid():
        analyses = analyses.none()
    elif form.cleaned_data["source"]:
        analyses = analyses.filter(source=form.cleaned_data["source"])
    return render(
        request,
        "operations/reports.html",
        {
            "title": "Reportes",
            "nav": "reports",
            "form": form,
            "page_obj": Paginator(analyses, 15).get_page(request.GET.get("page")),
        },
    )


@login_required
@require_POST
def report_pdf(request, pk):
    analyses = VideoAnalysis.objects.filter(status="completed").select_related("source")
    if not request.user.is_administrator:
        analyses = analyses.filter(source__is_enabled=True)
    analysis = get_object_or_404(analyses, pk=pk)
    evaluations = analysis.zone_evaluations.select_related("zone").order_by("zone_id", "revision")
    alerts = visible_alerts(request.user).filter(evaluation__analysis=analysis).order_by("start_ms", "id")
    if not request.user.is_administrator:
        evaluations = evaluations.filter(zone__is_enabled=True)
    # Bound synchronous document generation without silently truncating the report.
    if evaluations.count() > 200 or alerts.count() > 2000:
        return HttpResponse("El reporte supera el límite de 200 evaluaciones o 2000 alertas.", status=422)
    data = build_report(request.installation, analysis, list(evaluations), list(alerts))
    AuditEvent.objects.create(
        actor=request.user, action=AuditEvent.Action.REPORT_EXPORTED, details={"analysis_id": analysis.pk}
    )
    response = HttpResponse(data, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="parkvision-analisis-{analysis.pk}.pdf"'
    return response
