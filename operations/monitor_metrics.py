"""Read-only summaries. Stored MP4 samples are never live occupancy."""

from django.contrib.auth.decorators import login_required
from django.db.models import OuterRef, Prefetch, Subquery
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

from accounts.models import User

from .models import (
    AuditEvent,
    OperationalVisit,
    OperationalVisitExpiry,
    ParkingPlayback,
    ParkingZone,
    VideoAnalysis,
    VideoSource,
    VisitAlert,
)
from .parking import snapshot
from .parking_views import visible_expiries
from .visits import visible_visits
from .zone_views import visible_alerts


def counts(states):
    states = [value if value in {"free", "occupied"} else "unknown" for value in states]
    result = {key: states.count(key) for key in ("free", "occupied", "unknown")}
    result["total"] = sum(result.values())
    observed = result["free"] + result["occupied"]
    result["coverage"] = round(100 * observed / result["total"], 1) if result["total"] else None
    result["occupancy"] = round(100 * result["occupied"] / observed, 1) if observed else None
    return result


def summary(user):
    # No observe_* calls here: the authenticated POST feed owns those mutations.
    from .notifications import processing_alerts

    sources = (
        VideoSource.objects.filter(is_enabled=True)
        .annotate(
            latest_completed=Subquery(
                VideoAnalysis.objects.filter(source_id=OuterRef("pk"), status="completed")
                .order_by("-pk")
                .values("pk")[:1]
            )
        )
        .order_by("pk")
        .prefetch_related(
            Prefetch(
                "zones",
                queryset=ParkingZone.objects.filter(is_enabled=True, is_parking=True),
                to_attr="metric_zones",
            ),
            Prefetch(
                "parking_playbacks",
                queryset=ParkingPlayback.objects.select_related("analysis").order_by("-pk")[:1],
                to_attr="metric_runs",
            ),
        )
    )
    cameras = []
    for source in sources:
        run = source.metric_runs[0] if source.metric_runs else None
        zones = snapshot(source.metric_zones)
        valid = (
            run
            and run.analysis_id == source.latest_completed
            and run.analysis_id
            and run.analysis.status == "completed"
            and zones == run.zones
        )
        states = [
            run.states.get(str(z["id"]), {}).get("state", "unknown") if valid else "unknown" for z in zones
        ]
        cameras.append(
            dict(
                id=source.pk,
                name=source.name,
                origin="manual" if run and run.mode == "manual" else "mp4",
                cursor_ms=run.cursor_ms if run else None,
                **counts(states),
            )
        )
    pending = dict(
        presence=visible_alerts(user).filter(state="pending").count(),
        processing=processing_alerts(user).filter(acknowledged_at=None, resolved_at=None).count(),
        visits=VisitAlert.objects.filter(visit__in=visible_visits(user), acknowledged_at=None).count()
        + OperationalVisitExpiry.objects.filter(acknowledged_at=None).count(),
        parking=visible_expiries(user).filter(acknowledged_at=None).count(),
    )
    data = dict(
        queried_at=timezone.now().isoformat(),
        cameras=cameras,
        pending=pending,
        visits_open=visible_visits(user).filter(closed_ms=None).count()
        + OperationalVisit.objects.filter(closed_at=None).count(),
    )
    # Live tables are added by the additive migration; no stream is opened here.
    from .live_state import overview

    data["live"] = overview(user)
    data["pending"]["live"] = data["live"]["pending"]
    data["pending_total"] = sum(data["pending"].values())
    if user.is_administrator:
        from .analysis import worker_online

        data["administration"] = dict(
            users=User.objects.filter(is_active=True).count(),
            guards=User.objects.filter(is_active=True, role="guard").count(),
            queued=VideoAnalysis.objects.filter(status="queued").count(),
            running=VideoAnalysis.objects.filter(status="running").count(),
            worker_recent=worker_online(),
            activity=[
                dict(action=e.get_action_display(), at=e.created_at.isoformat())
                for e in AuditEvent.objects.all()[:10]
            ],
        )
    return data


@login_required
@require_GET
def metrics(request):
    return JsonResponse(summary(request.user))
