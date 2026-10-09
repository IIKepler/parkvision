import tempfile
from datetime import timedelta
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from operations.analysis import worker_online
from operations.models import AuditEvent, DetectionFrame, VideoAnalysis, VideoSource, VisionWorker
from operations.vision import claim_job, process_job, save_batch


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class AnalysisTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("analysis.admin", role=User.Role.ADMIN)
        cls.guard = User.objects.create_user("analysis.guard")

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.weights = self.root / "fixture.pt"
        self.weights.write_bytes(b"test availability only; not model weights")
        configuration = override_settings(MEDIA_ROOT=self.root, VISION_MODEL_PATH=self.weights)
        configuration.enable()
        self.addCleanup(configuration.disable)
        self.source = VideoSource.objects.create(
            name="Prueba local",
            size=10,
            created_by=self.admin,
            video=SimpleUploadedFile("camera.mp4", b"invalid fixture for API tests"),
        )
        self.client.force_login(self.admin)
        self.start_url = reverse("analysis_start", args=[self.source.pk])
        self.cancel_url = reverse("analysis_cancel", args=[self.source.pk])
        self.status_url = reverse("analysis_status", args=[self.source.pk])

    def start(self):
        return self.client.post(self.start_url, HTTP_ACCEPT="application/json")

    def test_worker_survives_camera_deleted_during_analysis(self):
        self.start()
        with (
            patch("operations.management.commands.analyze_videos.LocalDetector"),
            patch(
                "operations.management.commands.analyze_videos.process_job",
                side_effect=lambda job, detector: VideoSource.objects.filter(pk=job.source_id).delete(),
            ),
        ):
            call_command("analyze_videos", once=True, stdout=StringIO())
        self.assertFalse(VideoAnalysis.objects.exists())

    def test_queue_duplicate_retry_and_audit(self):
        self.assertEqual(self.start().status_code, 202)
        job = VideoAnalysis.objects.get()
        self.assertEqual(self.start().json()["analysis"]["id"], job.pk)
        self.assertEqual(VideoAnalysis.objects.count(), 1)
        self.assertEqual(AuditEvent.objects.filter(action="analysis_queued").count(), 1)
        with self.assertRaises(IntegrityError), transaction.atomic():
            VideoAnalysis.objects.create(source=self.source, requested_by=self.admin)
        job.status = "failed"
        job.save()
        self.assertEqual(self.start().status_code, 202)
        self.assertEqual(VideoAnalysis.objects.count(), 2)

    def test_permissions_visibility_csrf_and_methods(self):
        self.start()
        job = VideoAnalysis.objects.get()
        frames_url = reverse("analysis_frames", args=[self.source.pk, job.pk])
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.admin)
        for url in [self.start_url, self.cancel_url]:
            self.assertEqual(csrf.post(url).status_code, 403)
            self.assertEqual(self.client.get(url).status_code, 405)
        self.client.force_login(self.guard)
        for url in [self.start_url, self.cancel_url]:
            self.assertEqual(self.client.post(url).status_code, 403)
        for url in [self.status_url, frames_url]:
            self.assertEqual(self.client.get(url).status_code, 200)
        self.source.is_enabled = False
        self.source.save()
        for url in [self.status_url, frames_url]:
            self.assertEqual(self.client.get(url).status_code, 404)
        self.client.logout()
        for url in [self.status_url, frames_url]:
            self.assertEqual(self.client.get(url).status_code, 302)

    def test_completed_video_can_be_reanalyzed_after_worker_returns(self):
        previous = VideoAnalysis.objects.create(source=self.source, status="completed", progress=100)
        DetectionFrame.objects.create(analysis=previous, timestamp_ms=0, boxes=[])
        response = self.start()
        self.assertEqual(response.status_code, 202)
        self.assertFalse(response.json()["worker_online"])
        queued_id = response.json()["analysis"]["id"]
        self.assertNotEqual(queued_id, previous.pk)
        self.assertEqual(self.start().json()["analysis"]["id"], queued_id)
        VisionWorker.objects.create(name="local", is_running=True, heartbeat_at=timezone.now())
        self.assertTrue(self.client.get(self.status_url).json()["worker_online"])
        job = claim_job()
        self.assertEqual(job.pk, queued_id)
        save_batch(
            job.pk, [DetectionFrame(analysis=job, timestamp_ms=0, boxes=[])], status="completed", progress=100
        )
        self.assertEqual(self.client.get(self.status_url).json()["analysis"]["status"], "completed")
        previous.refresh_from_db()
        self.assertEqual(previous.status, "completed")
        self.assertEqual(previous.frames.count(), 1)

    def test_missing_model_or_video_does_not_queue(self):
        self.weights.unlink()
        self.assertEqual(self.start().status_code, 503)
        self.weights.write_bytes(b"test fixture")
        Path(self.source.video.path).unlink()
        self.assertEqual(self.start().status_code, 409)
        self.assertFalse(VideoAnalysis.objects.exists())

    def test_worker_presence_and_cancel_prevents_late_writes(self):
        self.assertFalse(worker_online())
        VisionWorker.objects.create(name="local", is_running=True, heartbeat_at=timezone.now())
        self.assertTrue(worker_online())
        VisionWorker.objects.update(heartbeat_at=timezone.now() - timedelta(minutes=2))
        self.assertFalse(worker_online())
        self.start()
        job = claim_job()
        self.assertIsNone(claim_job())
        self.assertEqual(self.client.post(self.cancel_url, HTTP_ACCEPT="application/json").status_code, 200)
        from operations.vision import AnalysisCancelled

        with self.assertRaises(AnalysisCancelled):
            save_batch(job.pk, [DetectionFrame(analysis=job, timestamp_ms=0, boxes=[])], progress=100)
        self.assertFalse(DetectionFrame.objects.exists())
        job.refresh_from_db()
        self.assertEqual(job.status, "cancelled")
        self.assertTrue(AuditEvent.objects.filter(action="analysis_cancelled").exists())

    def test_result_windows_empty_samples_and_source_isolation(self):
        job = VideoAnalysis.objects.create(source=self.source, requested_by=self.admin, status="completed")
        for timestamp in [0, 9800, 10000, 19800, 20000]:
            DetectionFrame.objects.create(analysis=job, timestamp_ms=timestamp, boxes=[])
        url = reverse("analysis_frames", args=[self.source.pk, job.pk])
        response = self.client.get(url, {"start_ms": "10000"})
        self.assertEqual([f["timestamp_ms"] for f in response.json()["frames"]], [9800, 10000, 19800])
        self.assertIn("no-store", response["Cache-Control"])
        for value in ["nan", "-1", str(2**54)]:
            self.assertEqual(self.client.get(url, {"start_ms": value}).status_code, 400)
        other = VideoSource.objects.create(name="Other", video="missing.mp4", size=1, created_by=self.admin)
        self.assertEqual(
            self.client.get(reverse("analysis_frames", args=[other.pk, job.pk])).status_code, 404
        )
        job.status = "failed"
        job.save()
        self.assertEqual(self.client.get(url).json()["frames"], [])

    def test_bad_video_fails_without_invented_results(self):
        self.start()
        job = claim_job()
        with self.assertLogs("operations.vision", level="ERROR"):
            process_job(job, detector=FixtureDetector())
        job.refresh_from_db()
        self.assertEqual(job.status, "failed")
        self.assertEqual(job.samples, 0)
        self.assertFalse(job.frames.exists())

    def test_decoder_timestamps_and_empty_detections_are_persisted(self):
        import cv2
        import numpy as np

        writer = cv2.VideoWriter(self.source.video.path, cv2.VideoWriter_fourcc(*"mp4v"), 10, (64, 48))
        self.assertTrue(writer.isOpened())
        for _ in range(20):
            writer.write(np.zeros((48, 64, 3), dtype=np.uint8))
        writer.release()
        self.start()
        job = claim_job()
        process_job(job, detector=FixtureDetector())
        job.refresh_from_db()
        self.assertEqual(job.status, "completed", job.error)
        self.assertEqual(job.progress, 100)
        self.assertEqual((job.width, job.height), (64, 48))
        self.assertEqual(job.duration_ms, 2000)
        self.assertEqual(list(job.frames.values_list("timestamp_ms", flat=True)), list(range(0, 2000, 200)))
        self.assertTrue(all(frame.boxes == [] for frame in job.frames.all()))

    def test_missing_source_and_nonmonotonic_timestamps_fail(self):
        import numpy as np

        self.start()
        job = claim_job()
        with patch("cv2.VideoCapture") as constructor:
            capture = constructor.return_value
            capture.isOpened.return_value = True
            capture.get.return_value = 10
            capture.read.return_value = (True, np.zeros((48, 64, 3), dtype=np.uint8))
            with self.assertLogs("operations.vision", level="ERROR"):
                process_job(job, detector=FixtureDetector())
        job.refresh_from_db()
        self.assertEqual(job.status, "failed")
        self.assertIn("sincronizar", job.error)
        self.assertFalse(job.frames.exists())


class FixtureDetector:
    name = "fixture.pt"
    sha256 = "0" * 64
    version = "fixture"
    description = "fixture"

    def detect(self, frame, confidence, image_size):
        return []
