"""Geometry from the printed model, separate from camera polygons."""

from collections import defaultdict


def maqueta_slots(zones, states):
    by_name = defaultdict(list)
    for zone in zones:
        by_name[zone["name"].strip().upper()].append(zone["id"])

    sides = (
        ("A", 12, (27, 77, 127, 177, 227, 277, 341)),
        ("B", 200, (27, 89, 139, 189, 239)),
    )
    slots = []
    for side, x, positions in sides:
        for index, y in enumerate(positions, start=1):
            name = f"{side}{index:02d}"
            accessible = name in {"A07", "B01"}
            matches = by_name[name]
            state = states.get(str(matches[0]), "unknown") if len(matches) == 1 else "unknown"
            slots.append(
                dict(
                    id=f"maqueta-{name}",
                    name=name,
                    x=x,
                    y=y,
                    width=85,
                    height=48 if accessible else 50,
                    visitor=name == "A01",
                    accessible=accessible,
                    state=state,
                )
            )
    return slots
