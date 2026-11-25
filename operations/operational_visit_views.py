from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.core.paginator import Paginator
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.debug import sensitive_post_parameters
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from .models import AuditEvent, OperationalVisit
from .operational_visits import RegistrationForm, register, serialize
from .visits import active_actor


@login_required
@never_cache
@sensitive_post_parameters("declared_name", "phone", "plate")
@require_http_methods(["GET", "POST"])
def center(request):
    # Preserve explicit historical bookmarks without mixing their MP4 clock into live entries.
    if request.method == "GET" and any(key in request.GET for key in ("source", "session", "sessions_page")):
        from .visit_views import visit_list

        return visit_list(request)
    form = RegistrationForm(request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        register(request.user, form.cleaned_data)
        return redirect("visit_list")
    return render(
        request, "operations/operational_visits.html", {"title": "Visitas", "nav": "visits", "form": form}
    )


@login_required
@never_cache
@require_GET
def state(request):
    now = timezone.now()
    history = request.GET.get("history") == "1"
    if history and not request.user.is_administrator:
        raise PermissionDenied
    visits = OperationalVisit.objects.all()
    if history:
        from django.db.models import Q

        visits = visits.filter(Q(closed_at__isnull=False) | Q(due_at__lte=now))
    else:
        visits = visits.filter(closed_at=None)
    page = Paginator(visits, 30).get_page(request.GET.get("page"))
    return JsonResponse(
        {
            "now": now.isoformat(),
            "administrator": request.user.is_administrator,
            "items": [serialize(v, request.user, now) for v in page],
            "page": page.number,
            "pages": page.paginator.num_pages,
        }
    )


@login_required
@never_cache
@require_POST
def departure(request, pk):
    if request.POST.get("confirm") != "yes":
        return JsonResponse({"error": "Confirma que la visita salió."}, status=400)
    with transaction.atomic():
        actor = active_actor(request.user)
        visit = get_object_or_404(OperationalVisit.objects.select_for_update(), pk=pk)
        if visit.closed_at is None:
            visit.closed_at, visit.closed_by = timezone.now(), actor
            visit.save(update_fields=["closed_at", "closed_by"])
            AuditEvent.objects.create(
                actor=actor, action="visit_closed", details={"operational_visit_id": visit.pk}
            )
    return JsonResponse({"saved": True})
