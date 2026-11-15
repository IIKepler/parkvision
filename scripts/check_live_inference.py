"""Smoke test of the live subprocess with existing weights and a synthetic blank JPEG.

Uses the shared PostgreSQL GPU lock. Does not contact a camera or measure accuracy.
"""

import io
import multiprocessing
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")


def main():
    import django

    django.setup()
    from PIL import Image

    from operations.live_transport import infer
    from operations.live_worker import GPU_LOCK_ID, advisory, stop_process

    if not advisory(GPU_LOCK_ID):
        raise RuntimeError("Procesador ocupado: no se interrumpe trabajo existente.")
    context = multiprocessing.get_context("spawn")
    requests, responses = context.Queue(1), context.Queue(1)
    worker = context.Process(target=infer, args=(requests, responses), daemon=True)
    try:
        worker.start()
        message = responses.get(timeout=90)
        if message[0] != "ready":
            raise RuntimeError("No se pudo cargar el modelo local.")
        output = io.BytesIO()
        Image.new("RGB", (640, 360), "#233943").save(output, format="JPEG")
        requests.put((1, output.getvalue()))
        sequence, boxes = responses.get(timeout=30)
        assert sequence == 1 and isinstance(boxes, list), "Inferencia sin respuesta válida"
        print(
            "Smoke de inferencia en vivo aprobado: proceso separado, pesos locales existentes, imagen sintética. No mide precisión."
        )
    finally:
        stop_process(worker)
        requests.close()
        responses.close()
        advisory(GPU_LOCK_ID, release=True)


if __name__ == "__main__":
    main()
