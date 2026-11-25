"""One live supervisor, with bounded capture/inference subprocesses and PostgreSQL ownership."""

import json
import multiprocessing
import os
import queue
import time
from datetime import datetime
from datetime import timezone as utc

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
from .live_transport import capture, infer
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


class MonitorCaptures:
    def __init__(self, context):
        self.context = context
        self.channels = {}
        self.next_sync = 0
        self.next_frame = 0

    def stop(self, slot):
        channel = self.channels.pop(slot, None)
        if channel:
            _, process, frames = channel
            stop_process(process)
            frames.cancel_join_thread()
            frames.close()
        try:
            frame_path(slot).unlink(missing_ok=True)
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
                    process = self.context.Process(target=capture, args=(camera.endpoint, frames), daemon=True)
                    process.start()
                    self.channels[slot] = camera, process, frames
        if now >= self.next_frame:
            self.next_frame = now + 0.1
            for camera, _, frames in self.channels.values():
                try:
                    publish_frame(camera, frames.get_nowait())
                except (queue.Empty, PermissionError):
                    continue


def run(resume=False):
    if not advisory(LOCK_ID):
        raise RuntimeError("Ya hay un procesador en vivo conectado a esta base.")
    context = multiprocessing.get_context("spawn")
    monitor_captures = MonitorCaptures(context)
    capture_process = inference_process = None
    channels = []
    gpu = False
    current_key = None
    pending = None
    latest_packet = None
    last_sent_sequence = 0
    last_published_sequence = 0
    ready = False
    started = last_request = last_frame = last_health = 0
    last_reason = None

    def cleanup():
        nonlocal \
            capture_process, \
            inference_process, \
            channels, \
            gpu, \
            pending, \
            ready, \
            latest_packet, \
            last_sent_sequence, \
            last_published_sequence
        stop_process(capture_process)
        stop_process(inference_process)
        capture_process = inference_process = None
        for channel in channels:
            channel.cancel_join_thread()
            channel.close()
        channels = []
        if gpu:
            advisory(GPU_LOCK_ID, release=True)
        gpu = False
        pending, ready = None, False
        latest_packet, last_sent_sequence = None, 0
        last_published_sequence = 0
        clear_cache()

    try:
        if resume:
            resume_existing_session()
        else:
            reset_on_start()
        last_visit_check = 0.0
        while True:
            iteration_started = time.monotonic()
            monitor_captures.tick()
            if time.monotonic() - last_visit_check >= 1:
                from .operational_visits import observe

                observe()
                last_visit_check = time.monotonic()
            camera = LiveCamera.objects.first()
            key = (
                (camera.generation, camera.desired)
                if camera and camera.is_enabled and camera.desired != "stopped"
                else None
            )
            if key != current_key:
                cleanup()
                current_key = key
                if key:
                    frames, requests, results = (context.Queue(maxsize=1) for _ in range(3))
                    channels = [frames, requests, results]
                    capture_process = context.Process(
                        target=capture, args=(camera.endpoint, frames, camera.image_seq), daemon=True
                    )
                    capture_process.start()
            if not key:
                time.sleep(0.1 if monitor_captures.channels else 0.25)
                continue
            reason = None
            if not capture_process.is_alive():
                fail(camera, "La captura se detuvo. Comprueba la conexión e inicia nuevamente la cámara.")
                cleanup()
                current_key = None
                continue
            if camera.desired == "running" and not gpu:
                gpu = advisory(GPU_LOCK_ID)
                if gpu:
                    inference_process = context.Process(target=infer, args=(requests, results), daemon=True)
                    inference_process.start()
                    started = time.monotonic()
                else:
                    reason = "Esperando al análisis MP4 activo. La detección en vivo comenzará al terminar."
            if gpu:
                if not ready:
                    reason = "Preparando el modelo local. Imagen disponible sin detección vigente."
                failed = False
                try:
                    sequence, boxes = results.get_nowait()
                    if sequence == "ready":
                        ready = True
                    elif sequence == "error":
                        failed = True
                    elif pending and sequence == pending[0]:
                        publish(camera, pending, boxes)
                        pending = None
                except queue.Empty:
                    pass
                if (
                    failed
                    or not inference_process.is_alive()
                    or (not ready and time.monotonic() - started > 90)
                    or (pending and time.monotonic() - last_request > 30)
                ):
                    fail(
                        camera,
                        "El procesador en vivo no responde. Revisa el modelo local y reinicia el monitoreo.",
                    )
                    cleanup()
                    current_key = None
                    continue
            # Always drain capture, including while YOLO has an outstanding request.
            try:
                packet = frames.get_nowait()
                if packet[2] is not None and 0 <= timezone.now().timestamp() - packet[1] < 3:
                    latest_packet = packet
            except queue.Empty:
                pass
            now = time.monotonic()
            if (
                latest_packet is not None
                and latest_packet[0] != last_published_sequence
                and now - last_frame >= MIN_FRAME_INTERVAL
            ):
                if camera.desired == "probe":
                    published = publish(camera, latest_packet)
                else:
                    published = publish_preview(camera, latest_packet)
                if published:
                    last_published_sequence = latest_packet[0]
                last_frame = now
            if (
                camera.desired == "running"
                and gpu
                and ready
                and pending is None
                and latest_packet is not None
                and latest_packet[0] != last_sent_sequence
                and time.monotonic() - last_request >= MIN_FRAME_INTERVAL
                and 0 <= timezone.now().timestamp() - latest_packet[1] < 3
            ):
                pending = latest_packet
                requests.put_nowait((pending[0], pending[2]))
                last_sent_sequence = pending[0]
                last_request = time.monotonic()
            if now - last_health >= HEALTH_INTERVAL or reason != last_reason:
                stale(camera, reason)
                last_health, last_reason = now, reason
            time.sleep(max(0, SUPERVISOR_INTERVAL - (time.monotonic() - iteration_started)))
    except KeyboardInterrupt:
        pass
    finally:
        for slot in SLOTS:
            monitor_captures.stop(slot)
        cleanup()
        reset_on_start()
        advisory(LOCK_ID, release=True)
