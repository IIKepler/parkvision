"""Live observation transitions. No capture or inference imports in web code."""

import json
from datetime import datetime, timedelta
from datetime import timezone as utc

from django.conf import settings
from django.core import signing
from django.utils import timezone
from shapely.geometry import Polygon

from .models import LiveCamera, LiveEvent, LiveExpiry, LiveStay
from .zones_engine import contains_vehicle

FRESH_SECONDS = 3


def cache_dir():
    return settings.LIVE_CACHE_ROOT


def image_path(generation, sequence):
    return cache_dir() / f"frame-{int(generation)}-{int(sequence)}.jpg"


def detections(camera, now):
    path = image_path(camera.generation, camera.result_seq).with_suffix(".json")
    try:
        if path.stat().st_size > 100000:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["sequence"] != camera.result_seq or data["generation"] != camera.generation:
            return None
        if not fresh(datetime.fromtimestamp(data["captured_at"], utc.utc), now):
            return None
        return data["boxes"]
    except (OSError, ValueError, KeyError, TypeError):
        return None


def preview_path(generation, sequence):
    return cache_dir() / f"preview-{int(generation)}-{int(sequence)}.jpg"


def preview_payload(camera, now=None):
    """Short-lived transport metadata; it never establishes occupancy or identity."""
    if not camera.is_enabled or camera.desired != "running":
        return None
    now = now or timezone.now()
    try:
        path = cache_dir() / f"preview-{int(camera.generation)}.json"
        if path.stat().st_size > 1024:
            return None
        data = json.loads(path.read_text(encoding="utf-8"))
        sequence = int(data["sequence"])
        captured = datetime.fromtimestamp(data["captured_at"], utc.utc)
        if sequence <= 0 or not fresh(captured, now):
            return None
        return dict(
            generation=camera.generation,
            image_seq=sequence,
            image_fresh=True,
            received_at=captured.isoformat(),
            remaining_ms=max(0, int((FRESH_SECONDS - (now - captured).total_seconds()) * 1000)),
            is_preview=True,
        )
    except (OSError, ValueError, KeyError, TypeError, OverflowError):
        return None


def fresh(value, now):
    return value is not None and 0 <= (now - value).total_seconds() < FRESH_SECONDS


def zone_snapshot(camera):
    return [
        dict(
            id=z.pk,
            name=z.name,
            vertices=z.vertices,
            revision=z.revision,
            visitor=z.is_visitor,
            limit=z.visitor_limit_seconds,
        )
        for z in camera.zones.filter(is_enabled=True).order_by("pk")
    ]


def payload(camera, now=None):
    now = now or timezone.now()
    preview = preview_payload(camera, now)
    session = camera.sessions.filter(generation=camera.generation).first()
    image_fresh = camera.is_enabled and camera.desired != "stopped" and fresh(camera.received_at, now)
    observed = (
        image_fresh
        and fresh(camera.result_at, now)
        and camera.result_seq == camera.image_seq
        and camera.desired == "running"
    )
    zones = session.zones if session and session.ended_at is None else zone_snapshot(camera)
    states = {
        str(z["id"]): (
            session.states.get(str(z["id"]), {}).get("state", "unknown")
            if observed and session
            else "unknown"
        )
        for z in zones
    }
    status, reason = camera.status, camera.reason
    if preview:
        status = "En vivo"
    elif not image_fresh:
        if camera.desired == "stopped" or not camera.is_enabled:
            status = "Error" if camera.status == "Error" else "Detenida"
        elif fresh(camera.requested_at, now):
            status = "Conectando"
        else:
            status = "Sin señal"
            if not fresh(camera.heartbeat_at, now):
                reason = "Procesador en vivo sin respuesta reciente. Inicia o revisa runlocal."
    return dict(
        name=camera.name,
        enabled=camera.is_enabled,
        desired=camera.desired,
        generation=camera.generation,
        revision=camera.revision,
        status=status,
        reason=reason,
        image_proof=signing.dumps(
            [camera.generation, camera.image_seq, camera.received_at.timestamp()], salt="live-frame"
        )
        if image_fresh
        else None,
        remaining_ms=max(0, int((3 - (now - camera.received_at).total_seconds()) * 1000))
        if image_fresh
        else 0,
        image_fresh=image_fresh,
        preview=preview,
        observed=observed,
        image_seq=camera.image_seq,
        result_seq=camera.result_seq,
        received_at=camera.received_at.isoformat() if camera.received_at else None,
        result_at=camera.result_at.isoformat() if camera.result_at else None,
        boxes=detections(camera, now) if observed else None,
        zones=zones,
        states=states,
        session=session.pk if session else None,
    )


def check_expiries(session, now):
    for stay in session.stays.filter(ended_at=None, limit_seconds__isnull=False):
        if now >= stay.started_at + timedelta(seconds=stay.limit_seconds):
            uncertain = stay.uncertain or session.gap_open
            reason = (
                "Plazo desde inicio superado; continuidad por verificar."
                if uncertain
                else "Permanencia observada supera el plazo configurado. Requiere revisión."
            )
            LiveExpiry.objects.get_or_create(stay=stay, defaults={"reason": reason, "created_at": now})


def gap(session, now, reason="Sin inferencia reciente; continuidad por verificar."):
    if not session.gap_open:
        LiveEvent.objects.create(session=session, created_at=now, kind="gap", reason=reason)
    session.gap_open = True
    for value in session.states.values():
        value.update(state="unknown", candidate=None, since=None)
    session.stays.filter(ended_at=None).update(uncertain=True)
    session.save(update_fields=["states", "gap_open"])
    check_expiries(session, now)


def observe(session, boxes, now):
    if session.last_observed_at and (not fresh(session.last_observed_at, now)):
        gap(session, now)
    if session.gap_open:
        LiveEvent.objects.create(
            session=session,
            created_at=now,
            kind="recovered",
            reason="Observación recuperada; confirmaciones reiniciadas.",
        )
    session.gap_open = False
    for zone in session.zones:
        value = session.states.setdefault(str(zone["id"]), dict(state="unknown", candidate=None, since=None))
        positive = contains_vehicle([0, 0, 100, 100], boxes, polygon=Polygon(zone["vertices"]))
        candidate = "occupied" if positive else "free"
        stamp = now.timestamp()
        if value["candidate"] != candidate or value["since"] is None or stamp < value["since"]:
            value.update(candidate=candidate, since=stamp)
        if stamp - value["since"] >= (2 if positive else 3) and value["state"] != candidate:
            value["state"] = candidate
            LiveEvent.objects.create(
                session=session,
                created_at=now,
                zone_key=zone["id"],
                kind=candidate,
                reason="Ocupado observado" if positive else "Libre estimado desde muestras válidas",
            )
            if positive:
                LiveStay.objects.get_or_create(
                    session=session,
                    zone_id=zone["id"],
                    ended_at=None,
                    defaults=dict(
                        zone_name=zone["name"],
                        started_at=now,
                        last_observed_at=now,
                        limit_seconds=zone["limit"] if zone["visitor"] else None,
                    ),
                )
            else:
                check_expiries(session, now)
                session.stays.filter(zone_id=zone["id"], ended_at=None).update(
                    ended_at=now, last_observed_at=now
                )
        if positive and value["state"] == "occupied":
            session.stays.filter(zone_id=zone["id"], ended_at=None).update(last_observed_at=now)
    session.last_observed_at = now
    session.save(update_fields=["states", "gap_open", "last_observed_at"])
    check_expiries(session, now)


def visible_vehicles(observations):
    """Each view covers the whole site. Never add counts across angles."""
    counts = []
    for boxes, remaining in observations:
        if isinstance(boxes, list) and all(isinstance(b, dict) and "kind" in b for b in boxes):
            count = sum(b["kind"] in ("car", "truck", "bus", "motorcycle") for b in boxes)
            counts.append((count, remaining))
    return max(counts, default=(None, 0))


def overview(user):
    from .maqueta_map import maqueta_slots
    from .models import MonitorCamera
    from .monitor_channels import read_frame
    from .monitor_metrics import counts

    camera = LiveCamera.objects.filter(is_enabled=True).first()
    alerts = LiveExpiry.objects.filter(acknowledged_at=None)
    if not user.is_administrator:
        alerts = alerts.filter(stay__session__camera__is_enabled=True, stay__zone__is_enabled=True)
    result = {"camera": None, "channels": [], "pending": alerts.count()}
    observations = []
    if camera:
        data = payload(camera)
        result["camera"] = dict(
            id=camera.pk,
            name=camera.name,
            origin="live",
            status=data["status"],
            received_at=data["received_at"],
            observation_ms=data["remaining_ms"] if data["observed"] else 0,
            **counts(list(data["states"].values())),
        )
        observations.append((data["boxes"], data["remaining_ms"]))
    if settings.MAQUETA_MAP:
        slots = maqueta_slots(data["zones"], data["states"]) if camera else maqueta_slots([], {})
        result["occupancy"] = dict(
            **counts([slot["state"] for slot in slots]),
            observation_ms=data["remaining_ms"] if camera and data["observed"] else 0,
        )
    for channel in MonitorCamera.objects.order_by("slot"):
        observation = read_frame(channel, True, observation=True) if channel.active else None
        if observation is not None:
            status = "En vivo · con análisis"
            observations.append((observation["boxes"], observation["remaining_ms"]))
        elif not channel.active:
            status = "Desconectada"
        elif read_frame(channel, False, signal=True):
            status = "En vivo · sin análisis reciente"
        else:
            status = "Sin señal"
        result["channels"].append(dict(slot=channel.slot, name=f"Cámara {channel.slot}", status=status))
    if user.is_administrator:
        result["visible_vehicles"], result["vehicles_ms"] = visible_vehicles(observations)
    return result
