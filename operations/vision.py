"""Inferencia local: se importa unicamente en el proceso de analisis."""

import hashlib
import logging
import math
import os
import time
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import DetectionFrame, VideoAnalysis, VisionWorker

logger = logging.getLogger(__name__)
VEHICLES = {"car": "Auto", "motorcycle": "Moto", "bus": "Bus", "truck": "Camión"}
OBJECTS = {**VEHICLES, "person": "Persona"}


class AnalysisError(Exception):
    pass


class AnalysisCancelled(Exception):
    pass


class LocalDetector:
    tracking_enabled = True

    def __init__(self):
        weights = settings.VISION_MODEL_PATH
        if not weights.is_file():
            raise AnalysisError("Falta el modelo local. Ejecuta scripts/prepare_vision.py.")
        os.environ["YOLO_OFFLINE"] = "true"
        config_directory = settings.BASE_DIR / "runtime" / "yolo"
        config_directory.mkdir(parents=True, exist_ok=True)
        os.environ["YOLO_CONFIG_DIR"] = str(config_directory)
        os.environ["YOLO_AUTOINSTALL"] = "false"
        import torch
        import ultralytics
        from ultralytics import YOLO

        ultralytics.settings.update({"sync": False})
        torch.set_num_threads(min(4, os.cpu_count() or 1))
        self.device = settings.VISION_DEVICE
        if self.device == "auto":
            self.device = "0" if torch.cuda.is_available() else "cpu"
        self.description = torch.cuda.get_device_name(0) if self.device == "0" else self.device
        with weights.open("rb") as handle:
            self.sha256 = hashlib.file_digest(handle, "sha256").hexdigest()
        self.version = ultralytics.__version__
        self.name = weights.name
        self.model = YOLO(str(weights), task="detect")
        self.classes = [key for key, name in self.model.names.items() if name in OBJECTS]
        self.detected_classes = [self.model.names[key] for key in self.classes]
        if not self.classes:
            raise AnalysisError("El modelo no contiene las clases de vehículos esperadas.")
        self.tracker = None

    def start_video(self, sample_fps):
        # Import only in the worker; no auto-install, appearance model or downloaded weights.
        from ultralytics.trackers.byte_tracker import BYTETracker
        from ultralytics.utils import ROOT, YAML, IterableSimpleNamespace

        config = YAML.load(ROOT / "cfg" / "trackers" / "bytetrack.yaml")
        config["track_buffer"] = max(1, int(sample_fps))
        self.tracker = BYTETracker(IterableSimpleNamespace(**config))

    def detect(self, frame, confidence, image_size):
        result = self.model.predict(
            frame,
            classes=self.classes,
            conf=confidence,
            imgsz=image_size,
            device=self.device,
            verbose=False,
            save=False,
            max_det=100,
        )[0]
        boxes = []
        for box in result.boxes:
            class_id = int(box.cls.item())
            boxes.append(
                {
                    "xyxy": [round(max(0, min(1, v)), 6) for v in box.xyxyn[0].cpu().tolist()],
                    "label": OBJECTS[self.model.names[class_id]],
                    "kind": self.model.names[class_id],
                    "class_id": class_id,
                    "confidence": round(float(box.conf.item()), 4),
                }
            )
        if self.tracker is not None:
            for track in self.tracker.update(result.boxes.cpu().numpy()):
                index = int(track[-1])
                if 0 <= index < len(boxes):
                    boxes[index]["track_id"] = int(track[4])
        return boxes


def heartbeat():
    VisionWorker.objects.update_or_create(
        name="local", defaults={"heartbeat_at": timezone.now(), "is_running": True}
    )


@transaction.atomic
def claim_job(job_id=None):
    jobs = VideoAnalysis.objects.filter(status="queued")
    if job_id is not None:
        jobs = jobs.filter(pk=job_id)
    job = jobs.select_for_update(skip_locked=True).order_by("id").first()
    if job:
        job.status = "running"
        job.started_at = timezone.now()
        job.save(update_fields=["status", "started_at"])
    return job


@transaction.atomic
def save_batch(job_id, frames, **values):
    job = VideoAnalysis.objects.select_for_update().filter(pk=job_id).first()
    if job is None or job.status != "running":
        raise AnalysisCancelled
    DetectionFrame.objects.bulk_create(frames)
    if frames:
        values["result_at"] = timezone.now()
    for key, value in values.items():
        setattr(job, key, value)
    job.save(update_fields=list(values))


def process_job(job, detector=None):
    capture = None
    try:
        import cv2

        cv2.setNumThreads(2)
        source_path = Path(job.source.video.path)
        if not source_path.is_file():
            raise AnalysisError("El archivo de video ya no está disponible.")
        detector = detector or LocalDetector()
        heartbeat()
        capture = cv2.VideoCapture(str(source_path))
        if not capture.isOpened():
            raise AnalysisError("No se puede decodificar el MP4. Revisa su formato o vuelve a cargarlo.")
        fps = capture.get(cv2.CAP_PROP_FPS)
        estimated_frames = capture.get(cv2.CAP_PROP_FRAME_COUNT)
        if not math.isfinite(fps) or fps <= 0:
            raise AnalysisError("El video no tiene una frecuencia de fotogramas válida.")
        sample_fps = max(1, min(job.sample_fps, int(fps)))
        tracking = getattr(detector, "tracking_enabled", False) is True
        if tracking:
            detector.start_video(sample_fps)
        save_batch(
            job.pk,
            [],
            model_sha256=detector.sha256,
            engine_version=detector.version,
            model_name=detector.name,
            device=detector.description,
            sample_fps=sample_fps,
            detected_classes=getattr(detector, "detected_classes", list(VEHICLES)),
            tracking_enabled=tracking,
        )
        batch, samples, frame_index, next_ms, previous_ms = [], 0, 0, 0.0, -1.0
        last_flush = time.monotonic()
        width, height = 0, 0
        while True:
            success, frame = capture.read()
            if not success:
                break
            timestamp = capture.get(cv2.CAP_PROP_POS_MSEC)
            if not math.isfinite(timestamp) or timestamp < 0 or timestamp <= previous_ms:
                raise AnalysisError(
                    "No se pueden sincronizar los tiempos del video. Convierte el archivo a MP4 H.264."
                )
            previous_ms = timestamp
            height, width = frame.shape[:2]
            frame_index += 1
            if timestamp + 0.01 >= next_ms:
                boxes = detector.detect(frame, job.confidence, job.image_size)
                batch.append(DetectionFrame(analysis_id=job.pk, timestamp_ms=round(timestamp), boxes=boxes))
                samples += 1
                next_ms = timestamp + 1000 / sample_fps
            if len(batch) >= 10 or time.monotonic() - last_flush >= 1:
                progress = min(99, int(100 * frame_index / estimated_frames)) if estimated_frames > 0 else 0
                save_batch(
                    job.pk,
                    batch,
                    samples=samples,
                    processed_ms=round(timestamp),
                    progress=progress,
                    width=frame.shape[1],
                    height=frame.shape[0],
                )
                batch = []
                heartbeat()
                last_flush = time.monotonic()
        if not samples:
            raise AnalysisError("El archivo no contiene fotogramas de video legibles.")
        if estimated_frames > 0 and frame_index + 2 < estimated_frames * 0.99:
            raise AnalysisError("La decodificación terminó antes del final del video. Revisa el archivo.")
        duration = round(previous_ms + 1000 / fps)
        save_batch(
            job.pk,
            batch,
            status="completed",
            progress=100,
            samples=samples,
            processed_ms=round(previous_ms),
            duration_ms=duration,
            finished_at=timezone.now(),
            width=width,
            height=height,
        )
    except AnalysisCancelled:
        return
    except Exception as error:
        logger.exception("Fallo en analisis %s", job.pk)
        text = (
            str(error)
            if isinstance(error, AnalysisError)
            else "No se pudo completar el análisis. Revisa el registro local y reintenta."
        )
        VideoAnalysis.objects.filter(pk=job.pk, status="running").update(
            status="failed", error=text[:300], finished_at=timezone.now()
        )
    finally:
        if capture is not None:
            capture.release()
