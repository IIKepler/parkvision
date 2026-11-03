"""Reglas sobre detecciones de MP4; no infiere disponibilidad ni identidad."""

import logging
from copy import deepcopy

from django.db import transaction
from django.utils import timezone

from .models import EntryEvent, ParkingZone, PresenceAlert, VideoAnalysis, VideoSource, ZoneEvaluation
from .vision import heartbeat
from .zone_geometry import polygon_covers_center, polygon_from_vertices


def enqueue_zone(zone, analysis):
    if not zone.is_enabled or analysis.status != "completed" or zone.source_id != analysis.source_id:
        return None
    if not zone.is_entry and zone.rule != ParkingZone.Rule.PRESENCE and not zone.restriction_active:
        return None
    threshold = 5 if zone.rule == ParkingZone.Rule.PERSON else 30
    evaluation, _ = ZoneEvaluation.objects.get_or_create(
        zone=zone,
        analysis=analysis,
        revision=zone.revision,
        defaults={
            "zone_name": zone.name,
            "bounds": zone.bounds,
            "vertices": deepcopy(zone.vertices),
            "is_entry": zone.is_entry,
            "alerts_enabled": zone.rule == ParkingZone.Rule.PRESENCE or zone.restriction_active,
            "rule": zone.rule,
            "threshold_seconds": zone.threshold_seconds
            if zone.rule == ParkingZone.Rule.PRESENCE
            else threshold,
        },
    )
    if evaluation.status == "failed":
        ZoneEvaluation.objects.filter(pk=evaluation.pk, status="failed").update(status="queued", error="")
    return evaluation


@transaction.atomic
def enqueue_analysis(analysis):
    if not VideoSource.objects.select_for_update().filter(pk=analysis.source_id).first():
        return
    if not VideoAnalysis.objects.filter(pk=analysis.pk).exists():
        return
    for zone in ParkingZone.objects.filter(source=analysis.source, is_enabled=True):
        enqueue_zone(zone, analysis)


@transaction.atomic
def claim_evaluation():
    evaluation = (
        ZoneEvaluation.objects.select_for_update(skip_locked=True)
        .filter(status="queued")
        .order_by("id")
        .first()
    )
    if evaluation:
        evaluation.status = "running"
        evaluation.save(update_fields=["status"])
    return evaluation


def contains_vehicle(bounds, boxes, rule=ParkingZone.Rule.PRESENCE, vertices=None, *, polygon=None):
    if vertices is not None and polygon is None:
        polygon = polygon_from_vertices(vertices)
    x, y, width, height = [value / 100 for value in bounds]
    aliases = {"Auto": "car", "Moto": "motorcycle", "Bus": "bus", "Camión": "truck", "Persona": "person"}
    kinds = {"person"} if rule == ParkingZone.Rule.PERSON else {"car", "motorcycle", "bus", "truck"}
    # Old detections used COCO IDs, while custom weights may use different IDs.
    legacy = {0: "person", 2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
    return any(
        box.get("kind", aliases.get(box.get("label"), legacy.get(box.get("class_id")))) in kinds
        and (
            polygon_covers_center(polygon, box)
            if polygon is not None
            else (
                x <= (box["xyxy"][0] + box["xyxy"][2]) / 2 <= x + width
                and y <= (box["xyxy"][1] + box["xyxy"][3]) / 2 <= y + height
            )
        )
        for box in boxes
    )


def evaluate(evaluation):
    if not ZoneEvaluation.objects.filter(pk=evaluation.pk).exists():
        return
    try:
        analysis = evaluation.analysis
        if analysis.status != "completed":
            raise ValueError("El análisis de origen no está completo.")
        if (
            evaluation.alerts_enabled
            and evaluation.rule == ParkingZone.Rule.PERSON
            and "person" not in analysis.detected_classes
        ):
            ZoneEvaluation.objects.filter(pk=evaluation.pk, status="running").update(
                status="failed",
                error="Este análisis no incluyó personas. Reanaliza con un modelo que incluya person.",
                finished_at=timezone.now(),
            )
            return
        maximum_gap = 1750 / max(1, analysis.sample_fps)
        samples = positives = longest = 0
        start = last = None
        intervals = []
        entries, previous = [], {}
        polygon = polygon_from_vertices(evaluation.vertices) if evaluation.vertices is not None else None

        def close_interval():
            nonlocal longest
            if start is not None:
                longest = max(longest, last - start)
                duration = last - start
                threshold = evaluation.threshold_seconds * 1000
                reached = (
                    duration >= threshold
                    if evaluation.rule == ParkingZone.Rule.PRESENCE
                    else duration > threshold
                )
                if reached and evaluation.alerts_enabled:
                    intervals.append((start, last))

        for frame in analysis.frames.order_by("timestamp_ms").iterator(chunk_size=500):
            timestamp = frame.timestamp_ms
            if evaluation.is_entry and analysis.tracking_enabled:
                for box in frame.boxes:
                    track_id, kind = box.get("track_id"), box.get("kind")
                    if not isinstance(track_id, int) or isinstance(track_id, bool) or track_id <= 0:
                        continue
                    if kind not in {"person", "car", "truck", "bus", "motorcycle"}:
                        continue
                    category = "person" if kind == "person" else "vehicle"
                    key = (track_id, category)
                    inside = contains_vehicle(
                        evaluation.bounds,
                        [box],
                        ParkingZone.Rule.PERSON if category == "person" else ParkingZone.Rule.PRESENCE,
                        polygon=polygon,
                    )
                    last_seen = previous.get(key)
                    known = last_seen is not None and timestamp - last_seen[0] <= maximum_gap
                    if inside and (not known or not last_seen[1]):
                        entries.append(
                            EntryEvent(
                                evaluation=evaluation,
                                track_id=track_id,
                                kind=category,
                                timestamp_ms=timestamp,
                                initial_observation=not known,
                                box=box["xyxy"],
                            )
                        )
                    previous[key] = (timestamp, inside)
            positive = contains_vehicle(evaluation.bounds, frame.boxes, evaluation.rule, polygon=polygon)
            if start is not None and (not positive or timestamp - last > maximum_gap):
                close_interval()
                start = last = None
            if positive:
                if start is None:
                    start = timestamp
                last = timestamp
                positives += 1
            samples += 1
            if samples % 500 == 0:
                heartbeat()
        close_interval()
        if not samples:
            raise ValueError("El análisis no contiene muestras para evaluar.")
        with transaction.atomic():
            current = ZoneEvaluation.objects.select_for_update().filter(pk=evaluation.pk).first()
            if current is None or current.status != "running":
                return
            PresenceAlert.objects.bulk_create(
                [PresenceAlert(evaluation=current, start_ms=a, end_ms=b) for a, b in intervals]
            )
            EntryEvent.objects.bulk_create(entries)
            current.status = "completed"
            current.samples, current.positive_samples, current.longest_ms = samples, positives, longest
            current.finished_at = timezone.now()
            current.save()
    except (VideoAnalysis.DoesNotExist, ZoneEvaluation.DoesNotExist):
        return
    except Exception:
        logging.getLogger(__name__).exception("No se pudo evaluar la zona %s", evaluation.pk)
        ZoneEvaluation.objects.filter(pk=evaluation.pk, status="running").update(
            status="failed",
            error="No se pudo evaluar la zona. Revisa el análisis y vuelve a solicitarla.",
            finished_at=timezone.now(),
        )
