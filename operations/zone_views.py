from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core import signing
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

from .alert_evidence import presence_scene
from .analysis import worker_online
from .models import AuditEvent, Installation, ParkingZone, PresenceAlert, VideoAnalysis, VideoSource
from .parking import delete_zone_playback_history
from .reports import build_report
from .visits import delete_entry_history, entry_history_counts, visible_visits
from .zone_forms import AlertReviewForm, ReportFilterForm, VisitorLimitForm, ZoneForm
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
    if not VideoSource.objects.exists():
        from django.urls import reverse

        return redirect(reverse("live_plazas"))
    zones = visible_zones(request.user)
    selected_source = int(request.GET.get("source")) if request.GET.get("source", "").isdigit() else 0
    if selected_source:
        zones = zones.filter(source_id=selected_source)
    page = Paginator(zones, 20).get_page(request.GET.get("page"))
    for zone in page:
        zone.summary = zone_summary(zone)
        seconds = zone.visitor_limit_seconds
        zone.visitor_limit_label = (
            f"{seconds // 3600} h"
            if seconds % 3600 == 0
            else f"{seconds // 60} min"
            if seconds % 60 == 0
            else f"{seconds // 60} min {seconds % 60} s"
        )
    return render(
        request,
        "operations/zones.html",
        {
            "title": "Zonas",
            "nav": "zones",
            "page_obj": page,
            "sources": VideoSource.objects.all()
            if request.user.is_administrator
            else VideoSource.objects.filter(is_enabled=True),
            "source_filter": selected_source,
        },
    )


@login_required
@require_GET
def zone_status(request, pk):
    return JsonResponse(zone_summary(get_object_or_404(visible_zones(request.user), pk=pk)))


@administrator_required
@require_http_methods(["GET", "POST"])
def zone_edit(request, pk=None):
    if pk is None and not VideoSource.objects.exists():
        from django.urls import reverse

        return redirect(reverse("live_plazas"))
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
            or (not zone.is_entry and zone.rule != ParkingZone.Rule.PRESENCE and not zone.restriction_active)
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


def delete_locked_zone(zone, actor):
    """Caller holds administrator, source and zone locks inside one transaction."""
    evaluations = zone.evaluations.all()
    evaluation_ids = list(evaluations.select_for_update().values_list("pk", flat=True))
    alerts = PresenceAlert.objects.filter(evaluation__in=evaluations)
    details = {
        "zone_id": zone.pk,
        "source_id": zone.source_id,
        "nombre": zone.name,
        "evaluations": len(evaluation_ids),
        "alerts": alerts.count(),
    }
    history = entry_history_counts(evaluations)
    if any(history.values()):
        details.update(history)
    delete_entry_history(evaluations)
    parking_history = delete_zone_playback_history(zone)
    if any(parking_history.values()):
        details.update(parking_history)
    alerts.delete()
    evaluations.delete()
    zone.delete()
    AuditEvent.objects.create(actor=actor, action=AuditEvent.Action.ZONE_DELETED, details=details)


@administrator_required
@require_http_methods(["GET", "POST"])
def zone_delete(request, pk):
    zone = get_object_or_404(ParkingZone.objects.select_related("source"), pk=pk)
    if request.method == "POST" and request.POST.get("confirm_delete") == "yes":
        with transaction.atomic():
            actor = locked_administrator(request.user)
            # Same source lock as enqueue_analysis; prevent new evaluations during deletion.
            zone = get_object_or_404(ParkingZone, pk=pk)
            get_object_or_404(VideoSource.objects.select_for_update(), pk=zone.source_id)
            zone = get_object_or_404(ParkingZone.objects.select_for_update(), pk=pk)
            delete_locked_zone(zone, actor)
        messages.success(request, "Zona eliminada junto con sus evaluaciones y alertas.")
        return redirect("zone_list")
    if request.method == "POST":
        messages.error(request, "Debes confirmar que deseas eliminar la zona y su historial.")
    return render(
        request,
        "operations/zone_delete.html",
        {
            "title": "Eliminar zona",
            "nav": "zones",
            "zone": zone,
            "evaluation_count": zone.evaluations.count(),
            "alert_count": PresenceAlert.objects.filter(evaluation__zone=zone).count(),
            "entry_history": entry_history_counts(zone.evaluations.all()),
        },
    )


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
    scene = presence_scene(alert, request.user)
    if request.GET.get("imagen") == "svg":
        return render(request, "partials/alert_scene.svg", {"scene": scene}, content_type="image/svg+xml")
    return render(
        request,
        "operations/alert_detail.html",
        {
            "scene": scene,
            "title": f"Alerta #{alert.pk}",
            "nav": "alerts",
            "alert": alert,
            "form": form,
            "evidence_seconds": scene["seconds"],
            "bounds": alert.evaluation.bounds,
            "vertices": alert.evaluation.vertices,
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
    visits = visible_visits(request.user).filter(session__analysis=analysis)
    if visits.count() > 2000:
        return HttpResponse("El reporte supera el límite de 2000 visitas.", status=422)
    data = build_report(request.installation, analysis, list(evaluations), list(alerts), list(visits))
    AuditEvent.objects.create(
        actor=request.user, action=AuditEvent.Action.REPORT_EXPORTED, details={"analysis_id": analysis.pk}
    )
    response = HttpResponse(data, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="parkvision-analisis-{analysis.pk}.pdf"'
    return response


@login_required
@require_http_methods(["GET", "POST"])
def visitor_limit(request, pk):
    def allowed(user):
        return visible_zones(user).filter(is_enabled=True, is_parking=True, is_visitor=True, is_entry=False)

    zone = get_object_or_404(allowed(request.user), pk=pk)
    form = VisitorLimitForm(request.POST if request.method == "POST" else None, zone=zone)
    if request.method == "POST":
        with transaction.atomic():
            Installation.objects.select_for_update().get(pk=1)
            actor = User.objects.get(pk=request.user.pk)
            if not actor.is_active:
                raise PermissionDenied
            zone = get_object_or_404(allowed(actor).select_for_update(of=("self",)), pk=pk)
            form = VisitorLimitForm(request.POST, zone=zone)
            if form.is_valid():
                before, after = zone.visitor_limit_seconds, form.cleaned_data["seconds"]
                if before != after:
                    zone.visitor_limit_seconds = after
                    zone.revision += 1
                    zone.save(update_fields=["visitor_limit_seconds", "revision", "updated_at"])
                    AuditEvent.objects.create(
                        actor=actor,
                        action=AuditEvent.Action.ZONE_SAVED,
                        details={
                            "zone_id": zone.pk,
                            "revision": zone.revision,
                            "visitor_limit_before_seconds": before,
                            "visitor_limit_after_seconds": after,
                        },
                    )
                messages.success(
                    request,
                    "Límite guardado. Se usará al iniciar un nuevo monitoreo; las sesiones anteriores conservan su límite.",
                )
                return redirect("zone_list")
    return render(
        request,
        "operations/visitor_limit.html",
        {
            "title": "Cambiar límite de visitas",
            "nav": "zones",
            "zone": zone,
            "form": form,
        },
    )


BULK_ZONE_SALT = "zone-bulk-delete-v1"


def zone_selection(zones):
    return [[z.pk, z.source_id, z.name, z.revision] for z in zones]


@administrator_required
@require_POST
def zone_bulk_delete(request):
    token = request.POST.get("selection_token")
    if token:
        try:
            selection = signing.loads(token, salt=BULK_ZONE_SALT, max_age=1800)
            if selection["actor"] != request.user.pk:
                raise signing.BadSignature
            expected = selection["zones"]
            ids = [row[0] for row in expected]
        except (signing.BadSignature, KeyError, TypeError, ValueError, IndexError):
            return HttpResponse(
                "La selección venció o no es válida. Vuelve a seleccionar las zonas.", status=400
            )
    else:
        raw = request.POST.getlist("zone_ids")
        if not raw or len(raw) > 200 or any(not value.isdecimal() or len(value) > 10 for value in raw):
            messages.error(request, "Selecciona al menos una zona para continuar (máximo 200).")
            return redirect("zone_list")
        ids = sorted({int(value) for value in raw})
        expected = None
    zones = list(ParkingZone.objects.filter(pk__in=ids).select_related("source").order_by("pk"))
    if len(zones) != len(ids) or (expected is not None and zone_selection(zones) != expected):
        return HttpResponse(
            "Cambió alguna zona seleccionada. Vuelve a revisar la selección; no se eliminó ninguna.",
            status=409,
        )
    if expected is None:
        token = signing.dumps({"actor": request.user.pk, "zones": zone_selection(zones)}, salt=BULK_ZONE_SALT)
    if request.POST.get("confirm_delete") == "yes" and expected is not None:
        with transaction.atomic():
            actor = locked_administrator(request.user)
            list(
                VideoSource.objects.select_for_update()
                .filter(pk__in={z.source_id for z in zones})
                .order_by("pk")
            )
            locked = list(ParkingZone.objects.select_for_update().filter(pk__in=ids).order_by("pk"))
            if zone_selection(locked) != expected:
                return HttpResponse(
                    "Cambió la selección. No se eliminó ninguna zona. Vuelve a revisarla.", status=409
                )
            for zone in locked:
                delete_locked_zone(zone, actor)
        messages.success(request, f"Se eliminaron {len(ids)} zonas seleccionadas y su historial.")
        return redirect("zone_list")
    return render(
        request,
        "operations/zone_bulk_delete.html",
        {
            "title": "Eliminar zonas seleccionadas",
            "nav": "zones",
            "zones": zones,
            "selection_token": token,
        },
    )
