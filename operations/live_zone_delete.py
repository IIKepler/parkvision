"""Explicit deletion of one live zone and its zonal history; preserve unrelated records."""

from .models import AuditEvent, LiveEvent, LiveExpiry, LiveMapPlacement, LiveStay


def delete_zone(zone, actor=None):
    key = str(zone.pk)
    counts = dict(
        stays=LiveStay.objects.filter(zone=zone).count(),
        expiries=LiveExpiry.objects.filter(stay__zone=zone).count(),
        events=LiveEvent.objects.filter(session__camera=zone.camera, zone_key=zone.pk).count(),
        placements=LiveMapPlacement.objects.filter(zone=zone).count(),
    )
    LiveExpiry.objects.filter(stay__zone=zone).delete()
    LiveStay.objects.filter(zone=zone).delete()
    LiveEvent.objects.filter(session__camera=zone.camera, zone_key=zone.pk).delete()
    LiveMapPlacement.objects.filter(zone=zone).delete()
    for session in zone.camera.sessions.select_for_update():
        if any(str(z["id"]) == key for z in session.zones):
            session.zones = [z for z in session.zones if str(z["id"]) != key]
            session.states.pop(key, None)
            session.save(update_fields=["zones", "states"])
    pk = zone.pk
    zone.delete()
    AuditEvent.objects.create(
        actor=actor,
        action="zone_deleted",
        details={"origin": "live", "zone_id": pk, "deleted": counts, "maintenance": actor is None},
    )
    return counts
