"""Normalized zone geometry shared by validation and evaluation."""

import math

from django.core.exceptions import ValidationError
from shapely.geometry import Point, Polygon


def polygon_from_vertices(vertices):
    if not isinstance(vertices, list) or not 3 <= len(vertices) <= 20:
        raise ValidationError("El polígono debe tener entre 3 y 20 puntos.")
    for point in vertices:
        if (
            not isinstance(point, list)
            or len(point) != 2
            or any(
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not 0 <= value <= 100
                or not math.isfinite(value)
                for value in point
            )
        ):
            raise ValidationError("Cada punto debe tener dos coordenadas finitas entre 0 y 100 %.")
    if len({tuple(point) for point in vertices}) != len(vertices):
        raise ValidationError("Los puntos no pueden repetirse.")
    polygon = Polygon(vertices)
    if not polygon.is_valid or polygon.area <= 1e-8:
        raise ValidationError("El contorno no puede cruzarse ni tener un área nula.")
    return polygon


def polygon_covers_center(polygon, box):
    x1, y1, x2, y2 = box["xyxy"]
    return polygon.covers(Point((x1 + x2) * 50, (y1 + y2) * 50))
