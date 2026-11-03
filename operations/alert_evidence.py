"""Deterministic private schematics from historical MP4 evidence, never imagery inference."""

from .models import ZoneEvaluation
from .parking import build_timeline
from .zones_engine import contains_vehicle

LABELS = {"occupied": "Ocupado observado", "free": "Libre estimado", "unknown": "No verificable"}


def rectangle(bounds):
    x, y, w, h = bounds
    return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]


def scene(zones, timeline, timestamp, target, source, manual=False):
    states = {z["id"]: "unknown" for z in zones}
    for ms, key, value in sorted(timeline):
        if ms <= timestamp and key in states and value in LABELS:
            states[key] = value
    # Equal-sized roofless tiles are conceptual, not a camera-to-ground homography.
    ordered = sorted(
        zones,
        key=lambda z: (
            sum(p[1] for p in z["vertices"]) / len(z["vertices"]),
            sum(p[0] for p in z["vertices"]) / len(z["vertices"]),
        ),
    )
    tiles = []
    for i, zone in enumerate(ordered):
        state = "unknown" if manual else states[zone["id"]]
        tiles.append(
            dict(
                name=zone["name"],
                state=state,
                label=LABELS[state],
                target=zone["id"] == target,
                x=24 + (i % 4) * 144,
                y=24 + (i // 4) * 150,
                number=i + 1,
            )
        )
    return dict(
        tiles=tiles,
        height=max(198, 48 + ((len(tiles) + 3) // 4) * 150),
        seconds=None if manual else timestamp / 1000,
        source=source,
        manual=manual,
        target=target,
    )


def add_people(result, analysis, zones, timestamp):
    if analysis is None or result["manual"]:
        return
    frame = analysis.frames.filter(timestamp_ms__lte=timestamp).order_by("-timestamp_ms").first()
    if frame is None or timestamp - frame.timestamp_ms > max(1000, 2000 / analysis.sample_fps):
        return
    by_number = sorted(
        zones,
        key=lambda z: (
            sum(p[1] for p in z["vertices"]) / len(z["vertices"]),
            sum(p[0] for p in z["vertices"]) / len(z["vertices"]),
        ),
    )
    for tile, zone in zip(result["tiles"], by_number):
        tile["person"] = contains_vehicle(
            [0, 0, 100, 100], frame.boxes, rule="restricted_person", vertices=zone["vertices"]
        )
        if tile["person"]:
            tile["label"] += " · Persona detectada"


def presence_scene(alert, user):
    evaluation = alert.evaluation
    evaluations = ZoneEvaluation.objects.filter(
        analysis=evaluation.analysis, created_at__lte=evaluation.created_at
    ).order_by("zone_id", "-revision")
    if not user.is_administrator:
        evaluations = evaluations.filter(zone__is_enabled=True)
    selected = {evaluation.zone_id: evaluation}
    for item in evaluations:
        selected.setdefault(item.zone_id, item)
    zones = [
        dict(id=e.zone_id, name=e.zone_name, vertices=e.vertices or rectangle(e.bounds))
        for e in selected.values()
    ]
    # Vehicle occupancy is separate from a person-presence rule.
    timeline = build_timeline(evaluation.analysis, zones)
    result = scene(
        zones,
        timeline,
        min(alert.end_ms, alert.start_ms + 2000),
        evaluation.zone_id,
        evaluation.analysis.source.name,
    )
    add_people(result, evaluation.analysis, zones, min(alert.end_ms, alert.start_ms + 2000))
    result["reason"] = alert.reason
    return result


def parking_scene(alert, user):
    run = alert.playback
    zones = run.zones
    if not user.is_administrator:
        allowed = set(run.source.zones.filter(is_enabled=True).values_list("pk", flat=True))
        zones = [z for z in zones if z["id"] in allowed]
    result = scene(zones, run.timeline, alert.due_ms, alert.zone_key, run.source.name, run.mode == "manual")
    add_people(result, run.analysis, zones, alert.due_ms)
    result["reason"] = (
        "Prueba manual: no se conserva un fotograma histórico asociado al reloj acelerado."
        if run.mode == "manual"
        else "Estados de la sesión al vencer el plazo de visitas."
    )
    return result
