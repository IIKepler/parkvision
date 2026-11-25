"""Exercise the real supervisor with controlled capture/inference, never a camera or GPU."""

import queue
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.utils import timezone

from accounts.models import User
from operations import live_worker
from operations.models import Installation, LiveCamera, LiveSession


class LiveScheduleTests(TestCase):
    def test_fast_inference_consumes_latest_frames_without_accumulating_requests(self):
        Installation.objects.get_or_create(pk=1, defaults={"name": "Prueba", "parking_name": "Prueba"})
        user = User.objects.create_user("schedule.admin", role="admin")
        camera = LiveCamera.objects.create(
            endpoint="http://192.168.1.20:8080/video", desired="running", generation=1
        )
        LiveSession.objects.create(camera=camera, generation=1, created_by=user, zones=[])
        epoch = timezone.now()

        class Clock:
            elapsed = 0.0
            sequence = 0
            pending = None

            def __init__(self):
                self.channels, self.dispatches, self.processes = [], [], []

            def frame(self):
                self.sequence += 1
                frames = self.channels[0]
                while not frames.empty():
                    frames.get_nowait()
                frames.put_nowait(
                    (self.sequence, (epoch + timedelta(seconds=self.elapsed)).timestamp(), b"synthetic")
                )

            def sleep(self, seconds):
                self.elapsed += seconds
                if self.elapsed >= 1.4:
                    raise KeyboardInterrupt
                frames, requests, responses = self.channels
                if self.pending and self.elapsed - self.pending[0] >= 0.08:
                    responses.put_nowait((self.pending[1], []))
                    self.pending = None
                try:
                    sequence, _ = requests.get_nowait()
                    if self.pending:
                        raise AssertionError("A second inference was queued while one was still running.")
                    self.pending = (self.elapsed, sequence)
                    self.dispatches.append((self.elapsed, sequence))
                except queue.Empty:
                    pass
                self.frame()

        clock = Clock()

        class Process:
            def __init__(self, target, args, daemon):
                self.target, self.args, self.alive = target, args, False
                clock.processes.append(self)

            def start(self):
                self.alive = True
                if self.target is live_worker.capture:
                    clock.frame()
                else:
                    self.args[1].put_nowait(("ready", None))

            def is_alive(self):
                return self.alive

            def terminate(self):
                self.alive = False

            kill = terminate

            def join(self, timeout=None):
                pass

        class Channel(queue.Queue):
            def cancel_join_thread(self):
                pass

            def close(self):
                pass

        class Context:
            def Queue(self, maxsize):
                channel = Channel(maxsize=maxsize)
                clock.channels.append(channel)
                return channel

        Context.Process = Process

        with (
            TemporaryDirectory() as directory,
            override_settings(LIVE_CACHE_ROOT=Path(directory)),
            patch.object(live_worker, "advisory", return_value=True),
            patch.object(live_worker.multiprocessing, "get_context", return_value=Context()),
            patch.object(live_worker.time, "monotonic", side_effect=lambda: 100 + clock.elapsed),
            patch.object(live_worker.time, "sleep", side_effect=clock.sleep),
            patch.object(timezone, "now", side_effect=lambda: epoch + timedelta(seconds=clock.elapsed)),
            patch.object(live_worker, "stale", wraps=live_worker.stale) as health,
        ):
            live_worker.run(resume=True)
        self.assertGreaterEqual(len(clock.dispatches), 7)
        self.assertTrue(all(b[1] > a[1] for a, b in zip(clock.dispatches, clock.dispatches[1:])))
        self.assertTrue(all(channel.maxsize == 1 for channel in clock.channels))
        self.assertLessEqual(health.call_count, 10)
        self.assertTrue(all(not process.is_alive() for process in clock.processes))
