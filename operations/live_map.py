"""Local schematic map; positions never establish observed occupancy."""

import json
import math

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .live_state import payload
from .live_views import camera_for
from .maqueta_map import maqueta_slots
from .models import AuditEvent, Installation, LiveMapPlacement, LiveParkingZone


def placements(camera, zones):
    stored = list(
        LiveMapPlacement.objects.filter(Q(zone__isnull=True) | Q(zone__camera=camera)).order_by("pk")
    )
    linked = {item.zone_id: item for item in stored if item.zone_id is not None}
    ordered = sorted(
        zones,
        key=lambda z: (
            sum(p[1] for p in z["vertices"]) / max(1, len(z["vertices"])),
            sum(p[0] for p in z["vertices"]) / max(1, len(z["vertices"])),
            z["id"],
        ),
    )
    count = len(ordered)
    rows = max(2, math.ceil(count / 10))
    columns = max(1, math.ceil(count / rows))
    result = []
    for i, zone in enumerate(ordered):
        default = dict(
            x=5 + (i % columns + 0.5) * 90 / columns - min(12, 82 / columns) / 2,
            y=10 + (i // columns) * 62 / max(1, rows - 1),
            width=min(12, 82 / columns),
            height=min(24, 45 / rows),
            angle=0,
            accessible=False,
            revision=0,
        )
        item = dict(id=zone["id"], name=zone["name"], visitor=zone["visitor"], vertices=[], **default)
        saved = linked.get(zone["id"])
        if saved:
            item.update(
                name=saved.name or zone["name"],
                visitor=saved.is_visitor if saved.name else zone["visitor"],
                **{
                    key: getattr(saved, key)
                    for key in ("x", "y", "width", "height", "angle", "accessible", "revision", "vertices")
                },
            )
        result.append(item)
    for saved in stored:
        if saved.zone_id is None:
            result.append(
                dict(
                    id=f"map-{saved.pk}",
                    name=saved.name,
                    visitor=saved.is_visitor,
                    **{
                        key: getattr(saved, key)
                        for key in (
                            "x",
                            "y",
                            "width",
                            "height",
                            "angle",
                            "accessible",
                            "revision",
                            "vertices",
                        )
                    },
                )
            )
    return result


def validate_position(data):
    values = {}
    for key, low, high in [
        ("x", 0, 100),
        ("y", 0, 100),
        ("width", 2, 30),
        ("height", 2, 40),
        ("angle", -180, 180),
    ]:
        value = data.get(key)
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
            or not low <= value <= high
        ):
            raise ValueError("Revisa posición, tamaño y orientación del plano.")
        values[key] = value
    angle = math.radians(values["angle"])
    dx = abs(math.cos(angle)) * values["width"] / 2 + abs(math.sin(angle)) * values["height"] / 2
    dy = abs(math.sin(angle)) * values["width"] / 2 + abs(math.cos(angle)) * values["height"] / 2
    cx, cy = values["x"] + values["width"] / 2, values["y"] + values["height"] / 2
    if cx - dx < -1e-7 or cx + dx > 100 + 1e-7 or cy - dy < -1e-7 or cy + dy > 100 + 1e-7:
        raise ValueError("La plaza debe quedar dentro del plano, incluida su rotación.")
    if type(data.get("accessible")) is not bool:
        raise ValueError("Indica si la plaza es accesible.")
    values["accessible"] = data["accessible"]
    return values


def validate_vertices(vertices):
    if vertices == []:
        return []
    if not isinstance(vertices, list) or len(vertices) != 4:
        raise ValueError("La plaza debe tener cuatro vértices.")
    for point in vertices:
        if (
            not isinstance(point, list)
            or len(point) != 2
            or any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1 for v in point)
        ):
            raise ValueError("Revisa las coordenadas de los vértices.")
    crosses = []
    for i in range(4):
        a, b, c = vertices[i], vertices[(i + 1) % 4], vertices[(i + 2) % 4]
        crosses.append((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0]))
    if not (all(value > 1e-6 for value in crosses) or all(value < -1e-6 for value in crosses)):
        raise ValueError("Los vértices no pueden cruzarse, coincidir ni hundirse hacia el interior.")
    return vertices


@login_required
@require_GET
def state(request):
    camera = camera_for(request.user).first()
    data = payload(camera) if camera else dict(zones=[], states={}, observed=False, remaining_ms=0)
    if settings.MAQUETA_MAP and request.GET.get("layout") != "editable":
        slots = maqueta_slots(data["zones"], data["states"])
    else:
        slots = placements(camera, data["zones"])
        for slot in slots:
            slot["state"] = data["states"].get(str(slot["id"]), "unknown")
    remaining = (
        max(0, int((3 - (timezone.now() - camera.result_at).total_seconds()) * 1000))
        if camera and camera.result_at
        else 0
    )
    return JsonResponse(
        dict(slots=slots, observed=data["observed"], remaining_ms=min(remaining, data["remaining_ms"]))
    )


@login_required
@require_POST
def save(request):
    if not request.user.is_administrator:
        return JsonResponse({"error": "Solo administración puede configurar plazas."}, status=403)
    try:
        data = json.loads(request.body)
        if not isinstance(data, dict):
            raise ValueError("Solicitud inválida.")
        values = validate_position(data)
        if "vertices" in data:
            values["vertices"] = validate_vertices(data["vertices"])
        name = data.get("name")
        visitor = data.get("visitor")
        if not isinstance(name, str) or not name.strip() or len(name.strip()) > 100:
            raise ValueError("Escribe un nombre de plaza de hasta 100 caracteres.")
        if type(visitor) is not bool or (visitor and values["accessible"]):
            raise ValueError("Elige un solo tipo de plaza.")
        revision = data.get("revision")
        if type(revision) is not int or revision < 0:
            raise ValueError("Revisión de plaza inválida.")
        identity = data.get("id")
        with transaction.atomic():
            Installation.objects.select_for_update().get(pk=1)
            from accounts.models import User

            actor = get_object_or_404(User, pk=request.user.pk, is_active=True)
            if not actor.is_administrator:
                return JsonResponse({"error": "Solo administración puede configurar plazas."}, status=403)
            if identity is None:
                item = LiveMapPlacement()
                current_revision = 0
            elif isinstance(identity, str) and identity.startswith("map-") and identity[4:].isdigit():
                item = get_object_or_404(
                    LiveMapPlacement.objects.select_for_update(), pk=int(identity[4:]), zone__isnull=True
                )
                current_revision = item.revision
            elif type(identity) is int and identity > 0:
                zone = get_object_or_404(LiveParkingZone, pk=identity)
                item = LiveMapPlacement.objects.select_for_update().filter(zone=zone).first()
                current_revision = item.revision if item else 0
                item = item or LiveMapPlacement(zone=zone)
            else:
                raise ValueError("Selecciona una plaza válida.")
            if revision != current_revision:
                return JsonResponse(
                    {"error": "La plaza cambió. Actualiza el mapa antes de guardar."}, status=409
                )
            item.name, item.is_visitor = name.strip(), visitor
            for key, value in values.items():
                setattr(item, key, value)
            item.revision = current_revision + 1
            item.save()
            AuditEvent.objects.create(
                actor=actor,
                action=AuditEvent.Action.LIVE_CHANGED,
                details={
                    "action": "map_save",
                    "placement_id": item.pk,
                    "zone_id": item.zone_id,
                    "revision": item.revision,
                },
            )
            return JsonResponse({"id": item.zone_id or f"map-{item.pk}", "revision": item.revision})
    except (ValueError, TypeError, KeyError) as error:
        return JsonResponse({"error": str(error) or "Solicitud inválida."}, status=400)
