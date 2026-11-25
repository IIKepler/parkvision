"""Bounded MJPEG transport for the separate worker; never called by a web view."""

import base64
import http.client
import io
import ipaddress
import multiprocessing
import os
import queue
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit

MAX_JPEG = 2 * 1024 * 1024
PRIVATE = tuple(ipaddress.ip_network(net) for net in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))


def parent_alive():
    parent = multiprocessing.parent_process()
    return parent is None or parent.is_alive()


def validate_endpoint(value):
    try:
        if not isinstance(value, str) or len(value) > 400 or any(ord(c) < 33 or ord(c) > 126 for c in value):
            raise ValueError
        url = urlsplit(value)
        address = ipaddress.IPv4Address(url.hostname)
        if (
            url.scheme != "http"
            or url.username is not None
            or url.password is not None
            or url.query
            or url.fragment
            or not any(address in net for net in PRIVATE)
            or not 1 <= (url.port or 80) <= 65535
            or not url.path.startswith("/")
            or "\\" in value
            or url.netloc != f"{address}" + (f":{url.port}" if url.port else "")
        ):
            raise ValueError
        return value
    except (ValueError, TypeError, AttributeError):
        raise ValueError(
            "Usa HTTP con IPv4 privada literal, puerto válido y ruta, sin credenciales ni parámetros."
        ) from None


def camera_input(value):
    """Accept an IP Webcam address as typed in Monitoreo."""
    if isinstance(value, str):
        value = value.strip()
        if "://" not in value:
            host, slash, path = value.partition("/")
            if ":" not in host:
                host += ":8080"
            value = "http://" + host + slash + path
        if not urlsplit(value).path.strip("/"):
            value = value.rstrip("/") + "/video"
    return validate_endpoint(value)


def latest_put(channel, value):
    try:
        channel.put_nowait(value)
    except queue.Full:
        try:
            channel.get(timeout=0.05)
        except queue.Empty:
            pass
        try:
            channel.put_nowait(value)
        except queue.Full:
            pass


def jpeg_valid(data):
    from PIL import Image

    try:
        if len(data) > MAX_JPEG:
            return False
        with Image.open(io.BytesIO(data)) as image:
            return (
                image.format == "JPEG"
                and 0 < image.width <= 4096
                and 0 < image.height <= 4096
                and image.width * image.height <= 8_500_000
            )
    except Exception:
        return False


def capture(endpoint, channel, initial_sequence=0):
    """Literal host, no redirects/proxy; replace queued frames, reconnect with bounded delay."""
    validate_endpoint(endpoint)
    url = urlsplit(endpoint)
    sequence = initial_sequence
    while parent_alive():
        connection = http.client.HTTPConnection(url.hostname, url.port or 80, timeout=3)
        try:
            headers = {"Accept": "multipart/x-mixed-replace", "Connection": "close"}
            username, password = (
                os.environ.get("PARKVISION_LIVE_USERNAME"),
                os.environ.get("PARKVISION_LIVE_PASSWORD"),
            )
            if username and password:
                headers["Authorization"] = (
                    "Basic " + base64.b64encode(f"{username}:{password}".encode()).decode()
                )
            connection.request("GET", url.path, headers=headers)
            response = connection.getresponse()
            if response.status != 200 or not response.getheader("Content-Type", "").lower().startswith(
                "multipart/x-mixed-replace"
            ):
                raise ValueError("Respuesta no MJPEG")
            buffer = b""
            while parent_alive():
                chunk = response.read1(16384)
                if not chunk:
                    raise ValueError("Transmisión terminada")
                buffer += chunk
                while True:
                    start = buffer.find(b"\xff\xd8")
                    end = buffer.find(b"\xff\xd9", max(0, start + 2))
                    if start < 0:
                        buffer = buffer[-1:]
                        break
                    if end < 0:
                        buffer = buffer[start:]
                        if len(buffer) > MAX_JPEG:
                            raise ValueError("Imagen demasiado grande")
                        break
                    jpeg, buffer = buffer[start : end + 2], buffer[end + 2 :]
                    if not jpeg_valid(jpeg):
                        raise ValueError("Imagen inválida")
                    sequence += 1
                    latest_put(channel, (sequence, datetime.now(timezone.utc).timestamp(), jpeg))
        except Exception:
            # Never publish server responses, credentials or endpoint paths as errors.
            latest_put(channel, (0, datetime.now(timezone.utc).timestamp(), None))
        finally:
            connection.close()
        time.sleep(1)


def infer(requests, responses):
    import django

    django.setup()
    import cv2
    import numpy as np
    from django.conf import settings

    from .vision import LocalDetector

    try:
        detector = LocalDetector()
        responses.put(("ready", None))
        while parent_alive():
            try:
                sequence, jpeg = requests.get(timeout=1)
            except queue.Empty:
                continue
            frame = cv2.imdecode(np.frombuffer(jpeg, dtype=np.uint8), cv2.IMREAD_COLOR)
            if frame is None:
                raise ValueError("Imagen inválida")
            boxes = detector.detect(frame, 0.35, settings.VISION_IMAGE_SIZE)
            responses.put((sequence, boxes))
    except Exception:
        latest_put(responses, ("error", None))
