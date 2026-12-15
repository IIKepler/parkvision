"""YOLO26s FP32 with external per-class NMS. No PyTorch dependency."""

import hashlib

import cv2
import numpy as np
import onnxruntime as ort

from .protocol import CLASSES, detection, valid_jpeg

MODEL_SHA256 = "315a7a5f078dadab44da75580189de13b5735d6692a07cfb725d42b3b57ffa94"


class Detector:
    def __init__(self, path, provider="CPUExecutionProvider"):
        with open(path, "rb") as model:
            if hashlib.file_digest(model, "sha256").hexdigest() != MODEL_SHA256:
                raise ValueError("El archivo no corresponde al modelo ONNX validado.")
        if (
            provider not in {"CPUExecutionProvider", "CUDAExecutionProvider"}
            or provider not in ort.get_available_providers()
        ):
            raise ValueError("Proveedor ONNX solicitado no disponible.")
        options = ort.SessionOptions()
        options.intra_op_num_threads = 4
        options.inter_op_num_threads = 1
        options.enable_mem_pattern = False
        self.session = ort.InferenceSession(str(path), options, providers=[provider])
        if self.session.get_providers()[0] != provider:
            raise RuntimeError("ONNX Runtime no pudo activar el proveedor solicitado.")
        self.input_name = self.session.get_inputs()[0].name

    def detect(self, jpeg, size):
        if not valid_jpeg(jpeg):
            raise ValueError("JPEG inválido.")
        try:
            image = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR)
        except cv2.error as error:
            raise ValueError("JPEG ilegible.") from error
        if image is None:
            raise ValueError("JPEG ilegible.")
        h, w = image.shape[:2]
        gain = size / max(h, w)
        width, height = max(1, round(w * gain)), max(1, round(h * gain))
        dx, dy = (size - width) % 32 / 2, (size - height) % 32 / 2
        left, top = round(dx - 0.1), round(dy - 0.1)
        resized = cv2.resize(image, (width, height), interpolation=cv2.INTER_LINEAR)
        padded = cv2.copyMakeBorder(
            resized, top, round(dy + 0.1), left, round(dx + 0.1), cv2.BORDER_CONSTANT, value=(114, 114, 114)
        )
        tensor = np.ascontiguousarray(padded[:, :, ::-1].transpose(2, 0, 1)[None], dtype=np.float32)
        tensor /= np.float32(255)
        rows = self.session.run(None, {self.input_name: tensor})[0][0].T
        scores = rows[:, 4:].max(axis=1)
        classes = rows[:, 4:].argmax(axis=1)
        mask = (scores > 0.35) & np.isin(classes, list(CLASSES))
        scores, classes = scores[mask], classes[mask]
        # OpenCV NMS takes top-left x/y, width and height in pixel coordinates.
        rects = rows[mask, :4].copy()
        rects[:, :2] -= rects[:, 2:] / 2
        kept = []
        for cls in np.unique(classes):
            indices = np.flatnonzero(classes == cls)
            keep = cv2.dnn.NMSBoxes(rects[indices].tolist(), scores[indices].tolist(), 0.35, 0.70)
            kept.extend(indices[np.asarray(keep, dtype=int).ravel()])
        result = []
        for i in sorted(kept, key=lambda i: -scores[i])[:100]:
            x, y, width, height = rects[i]
            coords = [
                (x - left) / (gain * w),
                (y - top) / (gain * h),
                (x + width - left) / (gain * w),
                (y + height - top) / (gain * h),
            ]
            result.append(detection(int(classes[i]), scores[i], np.clip(coords, 0, 1)))
        return result
