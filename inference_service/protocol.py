"""Wire format shared by the capture worker and the inference server."""

import io

MAX_JPEG = 2 * 1024 * 1024
MAX_RESULT = 65536
# COCO IDs in the validated YOLO26s export.
CLASSES = {
    0: ("person", "Persona"),
    2: ("car", "Auto"),
    3: ("motorcycle", "Moto"),
    5: ("bus", "Bus"),
    7: ("truck", "Camión"),
}


def valid_jpeg(data):
    from PIL import Image

    try:
        if not 0 < len(data) <= MAX_JPEG:
            return False
        with Image.open(io.BytesIO(data)) as image:
            return (
                image.format == "JPEG"
                and 0 < image.width <= 4096
                and 0 < image.height <= 4096
                and image.width * image.height <= 8_500_000
            )
    except (OSError, ValueError, Image.DecompressionBombError):
        return False


def detection(class_id, confidence, xyxy):
    kind, label = CLASSES[class_id]
    return {
        "xyxy": [round(float(v), 6) for v in xyxy],
        "kind": kind,
        "label": label,
        "class_id": class_id,
        "confidence": round(float(confidence), 4),
    }


def parse_result(data, sequence):
    if not isinstance(data, dict) or type(data.get("sequence")) is not int or data["sequence"] != sequence:
        raise ValueError("Identificador de fotograma incorrecto.")
    boxes = data.get("boxes")
    if not isinstance(boxes, list) or len(boxes) > 100:
        raise ValueError("Lista de detecciones inválida.")
    parsed = []
    for box in boxes:
        if not isinstance(box, dict):
            raise ValueError("Detección inválida.")
        cls, score, coords = box.get("class_id"), box.get("confidence"), box.get("xyxy")
        if (
            type(cls) is not int
            or cls not in CLASSES
            or not isinstance(coords, list)
            or len(coords) != 4
            or any(type(v) not in (float, int) or not 0 <= v <= 1 for v in [score, *coords])
            or coords[0] > coords[2]
            or coords[1] > coords[3]
        ):
            raise ValueError("Clase, confianza o coordenadas inválidas.")
        parsed.append(detection(cls, score, coords))
    return parsed
