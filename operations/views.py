from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import connection, transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from accounts.models import User
from accounts.permissions import administrator_required
from accounts.services import locked_administrator

from .forms import AuditFilterForm, InstallationForm
from .models import AuditEvent, Installation, VideoSource, ZoneEvaluation
from .zone_views import visible_alerts, visible_zones, zone_summary


@login_required
def dashboard(request):
    admin = request.user.is_administrator
    own_events = AuditEvent.objects.select_related("actor", "subject")
    if not admin:
        own_events = own_events.filter(actor=request.user)
    zones = visible_zones(request.user)
    dashboard_zones = list(zones[:8])
    for zone in dashboard_zones:
        zone.summary = zone_summary(zone)
    context = {
        "title": "Resumen general" if admin else "Mi puesto de supervisión",
        "nav": "dashboard",
        "maqueta_map": settings.MAQUETA_MAP,
        "updated_at": timezone.now(),
        "recent_events": own_events[:5],
        "video_count": VideoSource.objects.filter(is_enabled=True).count(),
        "zone_count": zones.count(),
        "dashboard_zones": dashboard_zones,
        "pending_alerts": visible_alerts(request.user).filter(state="pending").count(),
        "evaluation_count": ZoneEvaluation.objects.filter(zone__in=zones, status="completed").count(),
    }
    if admin:
        context.update(
            {
                "active_users": User.objects.filter(is_active=True).count(),
                "active_guards": User.objects.filter(is_active=True, role=User.Role.GUARD).count(),
                "audit_count": AuditEvent.objects.count(),
            }
        )
    return render(request, "operations/dashboard_metrics.html", context)


@login_required
def monitoring(request):
    if request.GET.get("visits") == "1":
        values = {k: request.GET[k] for k in ("source", "session") if request.GET.get(k, "").isdigit()}
        return redirect(reverse("visit_list") + "?" + urlencode(values))
    sources = VideoSource.objects.filter(is_enabled=True).order_by("pk")
    if not sources.exists():
        return redirect("live_monitor")
    page = request.GET.get("page", 1)
    focus = request.GET.get("source", "")
    if focus.isdigit() and sources.filter(pk=focus).exists() and "page" not in request.GET:
        page = sources.filter(pk__lt=int(focus)).count() // 4 + 1
    return render(
        request,
        "operations/monitor_grid.html",
        {
            "title": "Monitoreo",
            "nav": "monitoring",
            "sources": sources,
            "page_obj": Paginator(sources, 4).get_page(page),
            "focus_source": focus,
        },
    )


@login_required
def audit_history(request):
    events = AuditEvent.objects.select_related("actor", "subject")
    if not request.user.is_administrator:
        events = events.filter(actor=request.user)
    filters = AuditFilterForm(request.GET)
    events = filters.apply(events)
    return render(
        request,
        "operations/audit_history.html",
        {
            "title": "Historial de actividad",
            "nav": "history",
            "filter_form": filters,
            "page_obj": Paginator(events, 15).get_page(request.GET.get("page")),
        },
    )


@administrator_required
@require_http_methods(["GET", "POST"])
def configuration(request):
    form = InstallationForm(request.POST or None, instance=request.installation)
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            actor = locked_administrator(request.user)
            installation = Installation.objects.get(pk=1)
            changes = {}
            for field in form.Meta.fields:
                before, after = getattr(installation, field), form.cleaned_data[field]
                if before != after:
                    changes[field] = {"antes": before, "despues": after}
                    setattr(installation, field, after)
            if changes:
                installation.save()
                AuditEvent.objects.create(
                    actor=actor, action=AuditEvent.Action.SETTINGS_UPDATED, details={"cambios": changes}
                )
        messages.success(request, "Configuración guardada localmente.")
        return redirect("configuration")
    return render(
        request, "operations/configuration.html", {"title": "Configuración", "nav": "settings", "form": form}
    )


@administrator_required
def health(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()
    return JsonResponse(
        {"application": "ok", "database": "postgresql", "increment": 4, "vision": "zonas_alertas_mp4"}
    )


def forbidden(request, exception):
    return render(
        request,
        "errors/error.html",
        {
            "code": "403",
            "title": "Acceso restringido",
            "description": "Tu rol no permite realizar esta acción. Puedes volver a tu panel.",
        },
        status=403,
    )


def not_found(request, exception):
    return render(
        request,
        "errors/error.html",
        {
            "code": "404",
            "title": "Página no encontrada",
            "description": "La dirección no corresponde a una pantalla disponible.",
        },
        status=404,
    )


def server_error(request):
    # Plantilla autónoma: no necesita consultas a la base de datos.
    return render(request, "errors/500.html", status=500)
