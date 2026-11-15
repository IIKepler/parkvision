from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .models import AuditEvent, ParkingZone, SimulationSession, VideoAnalysis, VideoSource, Visit, VisitAlert
from .reports import timecode
from .visits import (
    VisitForm,
    active_actor,
    move_clock,
    observe_session,
    visible_entries,
    visible_sessions,
    visible_visits,
)


def monitor_url(source_id, session_id=None):
    url = f"{reverse('visit_list')}?source={source_id}"
    return f"{url}&visits=1&session={session_id}#visits" if session_id else url + "#visits"


def session_destination(request, session):
    if request.POST.get("workspace") == "1":
        return redirect(monitor_url(session.analysis.source_id, session.pk))
    return redirect("simulation_detail", pk=session.pk)


def monitor_context(request, source):
    """Read-only composition; opening Monitoreo never creates or advances a session."""
    if source is None:
        return {}
    sessions = visible_sessions(request.user).filter(analysis__source=source).order_by("-pk")
    session = sessions.filter(archived=False).first()
    reviewing = request.path == reverse("visit_list") or request.GET.get("visits") == "1"
    if reviewing and request.GET.get("session", "").isdigit():
        session = get_object_or_404(sessions, pk=request.GET["session"])
    analysis = source.analyses.filter(status="completed").order_by("-pk").first()
    zones = ParkingZone.objects.filter(source=source, is_entry=True, is_enabled=True)
    reason = ""
    if not zones.exists():
        reason = "Configura una zona de entrada en Zonas para registrar visitas en esta cámara."
    elif not analysis or not analysis.tracking_enabled or analysis.duration_ms <= 0:
        reason = "Solicita un nuevo análisis de esta cámara para habilitar el registro de visitas."
    elif any(
        not zone.evaluations.filter(
            analysis=analysis, revision=zone.revision, is_entry=True, status="completed"
        ).exists()
        for zone in zones
    ):
        reason = "Completa la evaluación de las zonas de entrada antes de registrar visitas."
    context = {
        "visit_session": session,
        "visit_analysis": analysis,
        "visit_setup_reason": reason,
        "visit_review": reviewing and session is not None,
        "visit_sessions": sessions[:20],
        "visit_active_count": visible_visits(request.user)
        .filter(session__analysis__source=source, closed_ms=None)
        .count(),
    }
    if context["visit_review"]:
        context.update(panels(request, session))
        context["duration"] = timecode(session.analysis.duration_ms)
    return context


@login_required
@require_GET
def visit_list(request):
    sources = VideoSource.objects.filter(is_enabled=True)
    selected = (
        sources.filter(pk=request.GET.get("source")).first()
        if request.GET.get("source", "").isdigit()
        else sources.first()
    )
    if request.GET.get("source", "").isdigit():
        selected = get_object_or_404(sources, pk=request.GET["source"])
    return render(
        request,
        "operations/visit_center.html",
        {
            "title": "Visitas",
            "nav": "visits",
            "sources": sources,
            "selected_source": selected,
            **monitor_context(request, selected),
            "sessions": Paginator(visible_sessions(request.user), 15).get_page(
                request.GET.get("sessions_page")
            ),
        },
    )


@login_required
@require_POST
def simulation_create(request, pk):
    with transaction.atomic():
        actor = active_actor(request.user)
        analyses = VideoAnalysis.objects.filter(status="completed", tracking_enabled=True, duration_ms__gt=0)
        if not actor.is_administrator:
            analyses = analyses.filter(source__is_enabled=True)
        analysis = get_object_or_404(analyses.select_for_update(), pk=pk)
        existing = (
            SimulationSession.objects.select_for_update().filter(analysis=analysis, archived=False).first()
        )
        if existing:
            return session_destination(request, existing)
        zones = ParkingZone.objects.filter(source=analysis.source, is_entry=True, is_enabled=True)
        evaluations = []
        for zone in zones:
            evaluation = zone.evaluations.filter(
                analysis=analysis, revision=zone.revision, is_entry=True, status="completed"
            ).first()
            if evaluation is None:
                messages.error(request, "Falta evaluar una zona de entrada para este análisis.")
                return redirect("visit_list")
            evaluations.append(evaluation)
        if not evaluations:
            messages.error(request, "No hay zonas de entrada activas evaluadas en este análisis.")
            return redirect("visit_list")
        session = SimulationSession.objects.create(analysis=analysis, created_by=actor)
        session.evaluations.set(evaluations)
        AuditEvent.objects.create(
            actor=actor,
            action=AuditEvent.Action.SIMULATION_CHANGED,
            details={"session_id": session.pk, "action": "created", "analysis_id": analysis.pk},
        )
    return session_destination(request, session)


def panels(request, session):
    position = session.clock_ms()
    entries = (
        visible_entries(request.user)
        .filter(evaluation__in=session.evaluations.all(), timestamp_ms__lte=position)
        .order_by("-timestamp_ms", "-pk")
    )
    visits = visible_visits(request.user).filter(session=session)
    active_page = Paginator(visits.filter(closed_ms=None).order_by("due_ms", "pk"), 10).get_page(
        request.GET.get("active_page")
    )
    closed_page = Paginator(
        visits.filter(closed_ms__isnull=False).order_by("-closed_at", "-pk"), 10
    ).get_page(request.GET.get("closed_page"))
    candidates = (
        entries.filter(kind="vehicle")
        .exclude(pk__in=session.visits.values("entry_id"))
        .exclude(track_id__in=session.visits.filter(closed_ms=None).values("entry__track_id"))
    )
    events_page = Paginator(candidates, 10).get_page(request.GET.get("entries_page"))
    visits_page = Paginator(visits, 20).get_page(request.GET.get("visits_page"))
    registered = set(session.visits.values_list("entry_id", flat=True))
    for event in events_page:
        event.registered = event.pk in registered
    for visit in [*visits_page, *active_page, *closed_page]:
        delta = position - visit.due_ms
        visit.remaining = timecode(abs(delta))
        visit.overdue = delta > 0
    return {
        "session": session,
        "position": position,
        "clock": timecode(position),
        "events_page": events_page,
        "visits_page": visits_page,
        "active_page": active_page,
        "closed_page": closed_page,
        "observations_page": Paginator(entries, 20).get_page(request.GET.get("observations_page")),
    }


@login_required
@require_GET
def simulation_detail(request, pk):
    session = get_object_or_404(visible_sessions(request.user), pk=pk)
    context = panels(request, session)
    context.update(title="Visitas", nav="monitoring", duration=timecode(session.analysis.duration_ms))
    return render(request, "operations/simulation.html", context)


@login_required
@require_POST
def simulation_state(request, pk):
    with transaction.atomic():
        actor = active_actor(request.user)
        session = get_object_or_404(visible_sessions(actor).select_for_update(of=("self",)), pk=pk)
        observe_session(session)
        request.user = actor
        context = panels(request, session)
        return JsonResponse(
            {
                "position_ms": context["position"],
                "duration_ms": session.analysis.duration_ms,
                "running": session.running,
                "archived": session.archived,
                "version": session.version,
                "clock": context["clock"],
                "html": render_to_string("operations/visit_panels.html", context, request=request),
            }
        )


@login_required
@require_POST
def simulation_control(request, pk):
    with transaction.atomic():
        actor = active_actor(request.user)
        session = get_object_or_404(visible_sessions(actor).select_for_update(of=("self",)), pk=pk)
        try:
            version = int(request.POST.get("version", ""))
            target = int(request.POST["target_ms"]) if "target_ms" in request.POST else None
            action = request.POST.get("action")
            if action == "archive":
                if version != session.version or session.archived or request.POST.get("confirm") != "yes":
                    raise ValidationError("Confirma el cierre de la sesión actualizada.")
                session.position_ms = observe_session(session)
                session.anchor_at, session.running, session.archived = timezone.now(), False, True
                session.version += 1
                session.save()
            else:
                move_clock(session, action, version, target)
        except (ValueError, ValidationError) as exc:
            if request.headers.get("Accept") == "application/json":
                return JsonResponse(
                    {
                        "error": " ".join(exc.messages)
                        if isinstance(exc, ValidationError)
                        else "Tiempo o versión inválidos."
                    },
                    status=409,
                )
            messages.error(
                request,
                " ".join(exc.messages) if isinstance(exc, ValidationError) else "Tiempo o versión inválidos.",
            )
        else:
            AuditEvent.objects.create(
                actor=actor,
                action=AuditEvent.Action.SIMULATION_CHANGED,
                details={"session_id": session.pk, "action": action, "position_ms": session.position_ms},
            )
    if request.headers.get("Accept") == "application/json":
        return JsonResponse({"saved": True})
    return session_destination(request, session)


@login_required
@require_http_methods(["GET", "POST"])
def visit_register(request, session_pk, entry_pk):
    session = get_object_or_404(visible_sessions(request.user), pk=session_pk, archived=False)
    entry = get_object_or_404(
        visible_entries(request.user),
        pk=entry_pk,
        kind="vehicle",
        evaluation__in=session.evaluations.all(),
        timestamp_ms__lte=session.clock_ms(),
    )
    form = VisitForm(
        request.POST if request.method == "POST" else None, initial={"duration": 2, "unit": "hours"}
    )
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            actor = active_actor(request.user)
            session = get_object_or_404(
                visible_sessions(actor).select_for_update(of=("self",)), pk=session_pk, archived=False
            )
            entry = get_object_or_404(
                visible_entries(actor),
                pk=entry_pk,
                kind="vehicle",
                evaluation__in=session.evaluations.all(),
                timestamp_ms__lte=session.clock_ms(),
            )
            if (
                session.visits.filter(entry=entry).exists()
                or session.visits.filter(
                    entry__track_id=entry.track_id, entry__kind="vehicle", closed_ms=None
                ).exists()
            ):
                form.add_error(
                    None, "Este paso ya está registrado o el seguimiento tiene una visita sin salida."
                )
            else:
                visit = Visit.objects.create(
                    session=session,
                    entry=entry,
                    registered_by=actor,
                    duration_seconds=form.cleaned_data["seconds"],
                    due_ms=entry.timestamp_ms + form.cleaned_data["seconds"] * 1000,
                )
                AuditEvent.objects.create(
                    actor=actor,
                    action=AuditEvent.Action.VISIT_REGISTERED,
                    details={
                        "visit_id": visit.pk,
                        "entry_id": entry.pk,
                        "duration_seconds": visit.duration_seconds,
                    },
                )
                observe_session(session)
                if request.GET.get("panel") == "1":
                    return JsonResponse({"saved": True})
                return redirect("visit_detail", pk=visit.pk)
    return render(
        request,
        "operations/visit_register_panel.html"
        if request.GET.get("panel") == "1"
        else "operations/visit_register.html",
        {
            "title": "Registrar visita",
            "nav": "monitoring",
            "form": form,
            "entry": entry,
            "session": session,
        },
    )


@login_required
@require_http_methods(["GET", "POST"])
def visit_detail(request, pk):
    visit = get_object_or_404(visible_visits(request.user), pk=pk)
    if request.method == "POST":
        with transaction.atomic():
            actor = active_actor(request.user)
            session = get_object_or_404(
                visible_sessions(actor).select_for_update(of=("self",)), pk=visit.session_id
            )
            visit = get_object_or_404(visible_visits(actor).select_for_update(of=("self",)), pk=pk)
            position = observe_session(session)
            action = request.POST.get("action")
            if action == "close" and request.POST.get("confirm_exit") == "yes":
                if visit.closed_ms is None:
                    visit.closed_ms, visit.closed_at, visit.closed_by = position, timezone.now(), actor
                    visit.save(update_fields=["closed_ms", "closed_at", "closed_by"])
                    AuditEvent.objects.create(
                        actor=actor,
                        action=AuditEvent.Action.VISIT_CLOSED,
                        details={"visit_id": pk, "closed_ms": position},
                    )
                    messages.success(request, "Salida registrada en el tiempo actual del MP4.")
            elif action == "acknowledge":
                alert = VisitAlert.objects.filter(visit=visit, acknowledged_at=None).first()
                if alert:
                    alert.acknowledged_at, alert.acknowledged_by = timezone.now(), actor
                    alert.save(update_fields=["acknowledged_at", "acknowledged_by"])
                    AuditEvent.objects.create(
                        actor=actor,
                        action=AuditEvent.Action.ALERT_REVIEWED,
                        details={"visit_alert_id": alert.pk},
                    )
            else:
                if request.GET.get("panel") == "1":
                    return JsonResponse({"error": "Confirma la salida antes de registrarla."}, status=400)
                messages.error(request, "Confirma la salida antes de registrarla.")
        if request.GET.get("panel") == "1":
            return JsonResponse({"saved": True})
        return redirect("visit_detail", pk=pk)
    return render(
        request,
        "operations/visit_detail_panel.html"
        if request.GET.get("panel") == "1"
        else "operations/visit_detail.html",
        {
            "title": f"Visita #{visit.pk}",
            "nav": "monitoring",
            "visit": visit,
            "clock": timecode(visit.session.clock_ms()),
        },
    )
