"""One live supervisor, with bounded capture/inference subprocesses and PostgreSQL ownership."""

import json
import multiprocessing
import os
import queue
import time
from datetime import datetime
from datetime import timezone as utc

from django.conf import settings
from django.db import connection, transaction
from django.db.models import F
from django.utils import timezone

from .live_state import (
    cache_dir,
    check_expiries,
    fresh,
    gap,
    image_path,
    observe,
    preview_path,
    preview_payload,
)
from .live_transport import capture, infer, infer_remote
from .models import LiveCamera, LiveSession, MonitorCamera
from .monitor_channels import SLOTS, frame_path, publish_frame

LOCK_ID = 726042
GPU_LOCK_ID = 726043
MIN_FRAME_INTERVAL = 0.05
SUPERVISOR_INTERVAL = 0.025
HEALTH_INTERVAL = 0.25


def advisory(lock, release=False):
    with connection.cursor() as cursor:
        cursor.execute(
            "SELECT pg_advisory_unlock(%s)" if release else "SELECT pg_try_advisory_lock(%s)", [lock]
        )
        return cursor.fetchone()[0]


def clear_cache(keep=None):
    # Only our bounded disposable frames, never evidence or MP4 files.
    directory = cache_dir()
    if directory.exists():
        prefixes = (keep.split("-")[0],) if keep else ("frame", "preview")
        recent = [path for prefix in prefixes for path in directory.glob(f"{prefix}-*.jpg")]
        retained = set()
        if keep:
            # A short handoff window lets the browser finish fetching the previous frame.
            generation = keep.split("-")[1]
            candidates = [path for path in recent if path.name.startswith(f"{prefixes[0]}-{generation}-")]
            candidates.sort(key=lambda path: int(path.stem.rsplit("-", 1)[1]), reverse=True)
            retained = {path.name for path in candidates[:8]}
        disposable = [*recent, *(path for prefix in prefixes for path in directory.glob(f"{prefix}-*.tmp"))]
        if keep is None:
            disposable.extend(directory.glob("preview-*.json"))
        for path in disposable:
            if path.name in retained:
                continue
            try:
                path.unlink(missing_ok=True)
                if path.name.startswith("frame-"):
                    path.with_suffix(".json").unlink(missing_ok=True)
            except PermissionError:
                # Retry when Windows releases a frame being read.
                continue


def publish_preview(camera, packet):
    """Publish transport frames independently of the outstanding inference request."""
    sequence, captured_at, jpeg = packet
    if not fresh(datetime.fromtimestamp(captured_at, utc.utc), timezone.now()):
        return False
    if not LiveCamera.objects.filter(
        pk=camera.pk, generation=camera.generation, desired="running", is_enabled=True
    ).exists():
        return False
    directory = cache_dir()
    directory.mkdir(parents=True, exist_ok=True)
    path = preview_path(camera.generation, sequence)
    temporary = path.with_suffix(".tmp")
    pointer = directory / f"preview-{camera.generation}.json"
    try:
        temporary.write_bytes(jpeg)
        os.replace(temporary, path)
        os.utime(path, (captured_at, captured_at))
        metadata = pointer.with_suffix(".tmp")
        metadata.write_text(json.dumps({"sequence": sequence, "captured_at": captured_at}), encoding="utf-8")
        os.replace(metadata, pointer)
    except PermissionError:
        return False
    clear_cache(keep=path.name)
    return True


def publish(camera, packet, boxes=None):
    sequence, received, jpeg = packet
    received_at, now = datetime.fromtimestamp(received, utc.utc), timezone.now()
    if not fresh(received_at, now):
        return False
    with transaction.atomic():
        current = LiveCamera.objects.select_for_update().get(pk=camera.pk)
        if (
            current.generation != camera.generation
            or current.desired != camera.desired
            or not current.is_enabled
        ):
            return False
        if boxes is not None and current.desired != "running":
            return False
        directory = cache_dir()
        directory.mkdir(parents=True, exist_ok=True)
        path = image_path(camera.generation, sequence)
        temporary = path.with_suffix(".tmp")
        temporary.write_bytes(jpeg)
        os.replace(temporary, path)
        os.utime(path, (received_at.timestamp(), received_at.timestamp()))
        current.image_seq, current.received_at, current.heartbeat_at = sequence, received_at, now
        current.reason = ""
        current.status = "En vivo"
        if boxes is not None:
            metadata = path.with_suffix(".json")
            temporary_metadata = metadata.with_suffix(".json.tmp")
            temporary_metadata.write_text(
                json.dumps(
                    {
                        "generation": current.generation,
                        "sequence": sequence,
                        "captured_at": received,
                        "boxes": boxes[:100],
                    }
                ),
                encoding="utf-8",
            )
            os.replace(temporary_metadata, metadata)
            session = LiveSession.objects.select_for_update().get(
                camera=current, generation=current.generation, ended_at=None
            )
            observe(session, boxes, received_at)
            check_expiries(session, now)
            current.result_seq, current.result_at = sequence, now
        else:
            current.result_at, current.result_seq = None, 0
        current.save()
    clear_cache(keep=path.name)
    return True


def stale(camera, reason=None):
    now = timezone.now()
    with transaction.atomic():
        current = LiveCamera.objects.select_for_update().get(pk=camera.pk)
        if current.generation != camera.generation:
            return
        current.heartbeat_at = now
        if not fresh(current.received_at, now):
            preview = preview_payload(current, now)
            current.status = "En vivo" if preview else ("Error" if reason else "Sin señal")
            current.reason = reason or (
                "Esperando resultados del análisis."
                if preview
                else "No se reciben imágenes recientes. Comprueba la cámara y la red local."
            )
            current.received_at = current.result_at = None
            current.image_seq = current.result_seq = 0
            if not preview:
                clear_cache()
        elif reason:
            current.reason = reason
        current.save()
        session = (
            current.sessions.select_for_update().filter(generation=current.generation, ended_at=None).first()
        )
        if session:
            if not fresh(current.result_at, now) or not fresh(current.received_at, now):
                gap(session, now)
            else:
                check_expiries(session, now)


def stop_process(process):
    if process:
        if process.is_alive():
            process.terminate()
        process.join(timeout=3)
        if process.is_alive():
            process.kill()
            process.join(timeout=3)


def reset_on_start():
    from .live_views import finish

    with transaction.atomic():
        MonitorCamera.objects.filter(active=True).update(active=False, revision=F("revision") + 1)
        camera = LiveCamera.objects.select_for_update().first()
        if camera:
            finish(camera, timezone.now())
            camera.desired, camera.status, camera.reason = "stopped", "Detenida", ""
            camera.generation += 1
            camera.save()
    clear_cache()


def fail(camera, reason):
    from .live_views import finish

    with transaction.atomic():
        current = LiveCamera.objects.select_for_update().get(pk=camera.pk)
        if current.generation != camera.generation:
            return
        finish(current, timezone.now())
        current.desired, current.status, current.reason = "stopped", "Error", reason
        current.generation += 1
        current.save()


def resume_existing_session():
    """Explicit maintenance handoff: preserve timers and record the observation gap."""
    with transaction.atomic():
        current = LiveCamera.objects.select_for_update().first()
        if current:
            preview = preview_payload(current)
            if preview:
                current.image_seq = max(current.image_seq, preview["image_seq"])
            if current.desired == "running":
                session = LiveSession.objects.select_for_update().get(
                    camera=current, generation=current.generation, ended_at=None
                )
                gap(session, timezone.now(), "Reinicio del procesador; continuidad por revisar.")
            current.received_at = current.result_at = None
            current.result_seq = 0
            current.status = "Conectando" if current.desired != "stopped" else "Detenida"
            current.reason = ""
            current.save()
    clear_cache()


class SharedInference:
    """One model, one outstanding request, and one replaceable candidate per slot."""

    def __init__(self, context):
        self.context = context
        self.process = None
        self.requests = self.results = None
        self.latest = {}
        self.pending = None
        self.busy = self.ready = False
        self.last_slot = 0
        self.request_id = 0
        from .browser_inference import BrowserQueue

        self.browser = BrowserQueue() if settings.LIVE_INFERENCE == "browser" else None
        self.remote = settings.LIVE_INFERENCE == "remote"
        self.remote_retry_at = 0.0
        self.last_request = self.next_attempt = 0.0
        self.wait_reason = ""

    def offer(self, slot, camera, packet):
        self.latest[slot] = camera, packet

    def forget(self, slot):
        self.latest.pop(slot, None)
        if self.pending and self.pending[0] == slot:
            # Keep the worker busy until the old reply arrives, but discard its result.
            self.pending = None

    def stop(self):
        if self.browser and self.browser.token:
            self.browser.clear()
        if self.process is not None:
            stop_process(self.process)
            for channel in (self.requests, self.results):
                channel.cancel_join_thread()
                channel.close()
            if not self.remote:
                advisory(GPU_LOCK_ID, release=True)
        self.process = self.pending = None
        self.busy = self.ready = False
        self.latest.clear()
        self.remote_retry_at = 0.0

    def tick(self, enabled):
        now = time.monotonic()
        if not enabled:
            self.stop()
            return ""
        if self.browser:
            if self.busy:
                done, boxes = self.browser.poll()
                if done:
                    self.complete(boxes)
            if not self.busy:
                self.dispatch(now)
            return ""
        if self.process is None:
            if now < self.next_attempt:
                return self.wait_reason
            if not self.remote and not advisory(GPU_LOCK_ID):
                self.wait_reason = "Esperando al procesador de análisis."
                self.next_attempt = now + 0.5
                return self.wait_reason
            self.requests, self.results = (self.context.Queue(maxsize=1) for _ in range(2))
            self.process = self.context.Process(
                target=infer_remote if self.remote else infer, args=(self.requests, self.results), daemon=True
            )
            self.process.start()
            self.started = now

        try:
            token, boxes = self.results.get_nowait()
        except queue.Empty:
            token, boxes = None, None
        if (
            token == "error"
            or not self.process.is_alive()
            or (not self.ready and now - self.started > 90)
            or (self.busy and now - self.last_request > 30)
        ):
            self.stop()
            self.wait_reason = (
                "El servicio ONNX no responde. Reintentando."
                if self.remote
                else "El procesador en vivo no responde. Revisa el modelo local."
            )
            self.next_attempt = now + 10
            raise RuntimeError(self.wait_reason)
        if token == "ready":
            self.ready = True
        elif self.busy and token == self.request_id:
            if boxes == "unavailable":
                self.remote_retry_at = now + 1
                boxes = None
            self.complete(boxes)
        if not self.ready:
            if self.remote:
                return "Preparando el cliente ONNX. Imagen disponible sin detección vigente."
            return "Preparando el modelo local. Imagen disponible sin detección vigente."
        if now < self.remote_retry_at:
            return "Servicio ONNX no disponible. Reintentando."
        if not self.busy:
            self.dispatch(now)
        return ""

    def complete(self, boxes):
        if self.pending and boxes is not None:
            slot, camera, packet = self.pending
            if slot == 1:
                publish(camera, packet, boxes)
            else:
                try:
                    publish_frame(camera, packet, boxes)
                except PermissionError:
                    pass  # Retry with the next frame after a Windows reader releases the cache.
        self.busy = False
        self.pending = None

    def dispatch(self, now):
        if now - self.last_request >= MIN_FRAME_INTERVAL:
            # Start just after the last served slot, even when Camera 1 is idle.
            slot_count = 1 + len(SLOTS)
            for offset in range(slot_count):
                slot = (self.last_slot + offset) % slot_count + 1
                candidate = self.latest.pop(slot, None)
                if candidate is None:
                    continue
                camera, packet = candidate
                if not fresh(datetime.fromtimestamp(packet[1], utc.utc), timezone.now()):
                    continue
                self.request_id += 1
                if self.browser:
                    self.browser.submit(packet)
                else:
                    self.requests.put_nowait((self.request_id, packet[2]))
                self.pending = slot, camera, packet
                self.busy = True
                self.last_request, self.last_slot = now, slot
                break


class MonitorCaptures:
    def __init__(self, context, inference):
        self.context = context
        self.inference = inference
        self.channels = {}
        self.next_sync = 0
        self.next_frame = 0

    def stop(self, slot):
        self.inference.forget(slot)
        channel = self.channels.pop(slot, None)
        if channel:
            _, process, frames = channel
            stop_process(process)
            frames.cancel_join_thread()
            frames.close()
        for analyzed in (False, True):
            try:
                frame_path(slot, analyzed).unlink(missing_ok=True)
            except PermissionError:
                pass  # A Windows reader may still hold the previous revision.

    def tick(self):
        now = time.monotonic()
        if now >= self.next_sync:
            self.next_sync = now + 0.5
            active = MonitorCamera.objects.filter(active=True).in_bulk()
            for slot in SLOTS:
                camera = active.get(slot)
                channel = self.channels.get(slot)
                if channel and camera and channel[0].revision == camera.revision and channel[1].is_alive():
                    continue
                if channel:
                    self.stop(slot)
                if camera:
                    frames = self.context.Queue(maxsize=1)
                    process = self.context.Process(
                        target=capture, args=(camera.endpoint, frames, 0, camera.vertical), daemon=True
                    )
                    process.start()
                    self.channels[slot] = camera, process, frames
        if now >= self.next_frame:
            self.next_frame = now + 0.1
            for camera, _, frames in self.channels.values():
                try:
                    packet = frames.get_nowait()
                    if packet[2] is None:
                        self.inference.forget(camera.slot)
                    else:
                        self.inference.offer(camera.slot, camera, packet)
                    publish_frame(camera, packet)
                except (queue.Empty, PermissionError):
                    continue


def run(resume=False):
    if not advisory(LOCK_ID):
        raise RuntimeError("Ya hay un procesador en vivo conectado a esta base.")
    context = multiprocessing.get_context("spawn")
    inference = SharedInference(context)
    monitor_captures = MonitorCaptures(context, inference)
    capture_process = frames = None
    current_key = latest_packet = None
    last_published_sequence = 0
    last_frame = last_health = last_visit_check = 0.0
    last_reason = None

    def stop_primary():
        nonlocal capture_process, frames, latest_packet, last_published_sequence
        inference.forget(1)
        stop_process(capture_process)
        if frames is not None:
            frames.cancel_join_thread()
            frames.close()
        capture_process = frames = latest_packet = None
        last_published_sequence = 0
        clear_cache()

    try:
        if resume:
            resume_existing_session()
        else:
            reset_on_start()
        while True:
            now = time.monotonic()
            monitor_captures.tick()
            if now - last_visit_check >= 1:
                from .operational_visits import observe

                observe()
                last_visit_check = now
            camera = LiveCamera.objects.first()
            key = (
                (camera.generation, camera.desired)
                if camera and camera.is_enabled and camera.desired != "stopped"
                else None
            )
            if key != current_key:
                stop_primary()
                current_key = key
                if key:
                    frames = context.Queue(maxsize=1)
                    capture_process = context.Process(
                        target=capture, args=(camera.endpoint, frames, camera.image_seq, camera.vertical), daemon=True
                    )
                    capture_process.start()
            running = bool(key and camera.desired == "running")
            if key:
                if not capture_process.is_alive():
                    fail(camera, "La captura se detuvo. Comprueba la conexión e inicia nuevamente la cámara.")
                    stop_primary()
                    current_key = None
                    continue
                try:
                    packet = frames.get_nowait()
                    if packet[2] is None:
                        latest_packet = None
                        inference.forget(1)
                    elif fresh(datetime.fromtimestamp(packet[1], utc.utc), timezone.now()):
                        latest_packet = packet
                        if running:
                            inference.offer(1, camera, packet)
                except queue.Empty:
                    pass
                if (
                    latest_packet
                    and latest_packet[0] != last_published_sequence
                    and now - last_frame >= MIN_FRAME_INTERVAL
                ):
                    publisher = publish_preview if running else publish
                    if publisher(camera, latest_packet):
                        last_published_sequence = latest_packet[0]
                    last_frame = now
            try:
                reason = inference.tick(running or bool(monitor_captures.channels))
            except RuntimeError as error:
                reason = str(error)
                if running and not inference.remote:
                    fail(camera, reason)
                    stop_primary()
                    current_key = None
                    continue
            if key and (now - last_health >= HEALTH_INTERVAL or reason != last_reason):
                stale(camera, reason if running else None)
                last_health, last_reason = now, reason
            interval = SUPERVISOR_INTERVAL if key or monitor_captures.channels else 0.25
            time.sleep(max(0, interval - (time.monotonic() - now)))
    except KeyboardInterrupt:
        pass
    finally:
        for slot in SLOTS:
            monitor_captures.stop(slot)
        stop_primary()
        inference.stop()
        reset_on_start()
        advisory(LOCK_ID, release=True)
