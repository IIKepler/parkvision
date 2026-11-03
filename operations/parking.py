"""Parking playback rules. All times are MP4 milliseconds, never wall time."""

from shapely.geometry import Polygon

from .models import ParkingExpiry
from .zones_engine import contains_vehicle


def snapshot(zones):
    return [
        dict(
            id=z.pk,
            name=z.name,
            revision=z.revision,
            visitor=z.is_visitor,
            limit=z.visitor_limit_seconds,
            vertices=z.vertices
            or [[z.x, z.y], [z.x + z.width, z.y], [z.x + z.width, z.y + z.height], [z.x, z.y + z.height]],
        )
        for z in zones
    ]


def build_timeline(analysis, zones):
    """Debounce consecutive valid samples; missing samples invalidate observation."""
    polygons = {z["id"]: Polygon(z["vertices"]) for z in zones}
    states = {z["id"]: {"state": "unknown", "candidate": None, "since": 0} for z in zones}
    events, previous = [], None
    gap = max(1000, 2000 / analysis.sample_fps)
    for frame in analysis.frames.order_by("timestamp_ms").iterator():
        ms = frame.timestamp_ms
        if previous is not None and ms - previous > gap:
            for key, state in states.items():
                events.append([int(previous + gap), key, "unknown"])
                state.update(state="unknown", candidate=None)
        previous = ms
        for key, polygon in polygons.items():
            positive = contains_vehicle([0, 0, 100, 100], frame.boxes, polygon=polygon)
            candidate = "occupied" if positive else "free"
            state = states[key]
            if state["candidate"] != candidate:
                state.update(candidate=candidate, since=ms)
            if state["state"] != candidate and ms - state["since"] >= (2000 if positive else 3000):
                events.append([ms, key, candidate])
                state["state"] = candidate
    if previous is not None:
        for key in states:
            events.append([int(min(analysis.duration_ms, previous + gap)), key, "unknown"])
    return sorted(events)


def initial_states(zones):
    return {str(z["id"]): dict(state="unknown", stay=0, started=None) for z in zones}


def transition(run, key, state, clock):
    value = run.states[str(key)]
    if state == "occupied" and value["started"] is None:
        value["stay"] += 1
        value["started"] = clock
    elif state == "free":
        # Check expiry before closing; a valid empty sample must not erase an overdue stay.
        check_expiries(run, clock)
        value["started"] = None
    value["state"] = state


def check_expiries(run, clock):
    for zone in run.zones:
        value = run.states[str(zone["id"])]
        started = value["started"]
        if zone["visitor"] and started is not None and clock >= started + zone["limit"] * 1000:
            ParkingExpiry.objects.get_or_create(
                playback=run,
                zone_key=zone["id"],
                stay=value["stay"],
                defaults=dict(
                    zone_name=zone["name"], started_ms=started, due_ms=started + zone["limit"] * 1000
                ),
            )


def advance(run, cursor):
    delta = cursor - run.cursor_ms
    if run.mode == "detection":
        if delta < 0:
            raise ValueError("Para repetir el video inicia una sesión nueva; las alertas se conservan.")
        for ms, key, state in run.timeline:
            if run.cursor_ms < ms <= cursor:
                check_expiries(run, ms)
                transition(run, key, state, ms)
        run.clock_ms = cursor
    else:
        # Natural loop is permitted only after reaching the last 2 s of the clip.
        if delta < 0:
            duration = run.analysis.duration_ms if run.analysis else 0
            if not duration or run.cursor_ms < duration - 2000 or cursor > 2000:
                raise ValueError("Una búsqueda no avanza el reloj. Reanuda desde la posición guardada.")
            delta += duration
        run.clock_ms += delta * run.speed
    run.cursor_ms = cursor
    check_expiries(run, run.clock_ms)


def payload(run):
    return dict(
        id=run.pk,
        mode=run.mode,
        speed=run.speed,
        cursor_ms=run.cursor_ms,
        clock_ms=run.clock_ms,
        version=run.version,
        zones=run.zones,
        states=run.states,
        alerts=[
            dict(
                id=a.pk,
                zone_key=a.zone_key,
                zone=a.zone_name,
                due_ms=a.due_ms,
                acknowledged=bool(a.acknowledged_at),
            )
            for a in run.expiries.order_by("-pk")
        ],
    )


def delete_zone_playback_history(zone):
    """Caller holds source lock; remove just this zone from multi-zone sessions."""
    expiries = ParkingExpiry.objects.filter(playback__source=zone.source, zone_key=zone.pk)
    count = expiries.count()
    expiries.delete()
    changed = 0
    for run in zone.source.parking_playbacks.select_for_update():
        if str(zone.pk) not in run.states:
            continue
        run.zones = [z for z in run.zones if z["id"] != zone.pk]
        run.timeline = [event for event in run.timeline if event[1] != zone.pk]
        run.states.pop(str(zone.pk))
        run.version += 1
        run.save(update_fields=["zones", "timeline", "states", "version"])
        changed += 1
    return {"parking_expiries": count, "parking_sessions_updated": changed}
