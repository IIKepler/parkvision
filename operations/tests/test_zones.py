import tempfile
from io import BytesIO, StringIO
from pathlib import Path
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from pypdf import PdfReader

from accounts.models import User
from operations.models import (
    AuditEvent,
    DetectionFrame,
    Installation,
    ParkingZone,
    PresenceAlert,
    VideoAnalysis,
    VideoSource,
    ZoneEvaluation,
)
from operations.reports import build_report
from operations.zone_views import zone_summary
from operations.zones_engine import claim_evaluation, enqueue_analysis, enqueue_zone, evaluate

BOX = {"xyxy": [0.15, 0.15, 0.3, 0.3], "label": "Auto", "class_id": 2, "confidence": 0.9}


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class ZoneTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("zones.admin", role="admin")
        cls.guard = User.objects.create_user("zones.guard", role="guard")

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        settings = override_settings(MEDIA_ROOT=self.root)
        settings.enable()
        self.addCleanup(settings.disable)
        self.source = VideoSource.objects.create(
            name="MP4 de prueba",
            size=12,
            created_by=self.admin,
            video=SimpleUploadedFile("test.mp4", b"test fixture"),
        )
        self.zone = ParkingZone.objects.create(source=self.source, name="Zona A", threshold_seconds=1)
        self.analysis = VideoAnalysis.objects.create(
            source=self.source,
            status="completed",
            samples=11,
            sample_fps=5,
            duration_ms=2200,
            model_name="fixture",
            engine_version="fixture",
        )
        self.client.force_login(self.admin)

    def frames(self, empty=(), times=None):
        DetectionFrame.objects.bulk_create(
            [
                DetectionFrame(
                    analysis=self.analysis, timestamp_ms=timestamp, boxes=[] if timestamp in empty else [BOX]
                )
                for timestamp in (times if times is not None else range(0, 2200, 200))
            ]
        )

    def evaluate(self):
        enqueue_zone(self.zone, self.analysis)
        evaluation = claim_evaluation()
        evaluate(evaluation)
        evaluation.refresh_from_db()
        return evaluation

    def data(self, **values):
        return {
            "source": self.source.pk,
            "name": "Zona nueva",
            "x": 10,
            "y": 10,
            "width": 30,
            "height": 30,
            "threshold_seconds": 1,
            "is_enabled": "on",
            **values,
        }

    def test_presence_threshold_and_deduplication(self):
        self.frames()
        item = self.evaluate()
        self.assertEqual(item.status, "completed")
        self.assertEqual((item.samples, item.positive_samples, item.longest_ms), (11, 11, 2000))
        alert = PresenceAlert.objects.get()
        self.assertEqual((alert.start_ms, alert.end_ms), (0, 2000))
        enqueue_zone(self.zone, self.analysis)
        self.assertIsNone(claim_evaluation())
        self.assertEqual(PresenceAlert.objects.count(), 1)

    def test_missing_or_empty_samples_break_presence(self):
        self.frames(empty=[600, 1400])
        item = self.evaluate()
        self.assertEqual(item.longest_ms, 400)
        self.assertFalse(item.alerts.exists())
        self.analysis.frames.all().delete()
        self.frames(times=[0, 200, 400, 1600, 1800, 2000])
        item.status = "queued"
        item.save()
        item = claim_evaluation()
        evaluate(item)
        item.refresh_from_db()
        self.assertEqual(item.longest_ms, 400)
        self.assertFalse(item.alerts.exists())

    def test_empty_detection_never_means_free(self):
        self.frames(empty=range(0, 2200, 200))
        item = self.evaluate()
        self.assertEqual(item.positive_samples, 0)
        self.assertEqual(zone_summary(self.zone)["label"], "Sin detección concluyente")
        self.assertFalse(item.alerts.exists())

    def test_outside_zone_and_disabled_zone(self):
        self.zone.x = 60
        self.zone.save()
        self.frames()
        item = self.evaluate()
        self.assertEqual(item.positive_samples, 0)
        self.zone.is_enabled = False
        self.zone.save()
        self.assertIsNone(enqueue_zone(self.zone, self.analysis))

    def test_missing_frames_fail_honestly(self):
        with self.assertLogs("operations.zones_engine", level="ERROR"):
            item = self.evaluate()
        self.assertEqual(item.status, "failed")
        self.assertFalse(item.alerts.exists())

    def test_edit_snapshots_old_configuration_and_queues_new_revision(self):
        self.frames()
        previous = self.evaluate()
        response = self.client.post(reverse("zone_edit", args=[self.zone.pk]), self.data(name="Zona A", x=50))
        self.assertEqual(response.status_code, 302)
        self.zone.refresh_from_db()
        self.assertEqual(self.zone.revision, 2)
        previous.refresh_from_db()
        self.assertEqual(previous.bounds, [10, 10, 30, 30])
        self.assertEqual(self.zone.evaluations.count(), 2)
        self.assertEqual(zone_summary(self.zone)["status"], "queued")

    def test_geometry_validation(self):
        for changes in [
            {"x": -1},
            {"width": 0},
            {"x": 90, "width": 20},
            {"x": float("nan")},
            {"height": float("inf")},
            {"threshold_seconds": 0},
        ]:
            zone = ParkingZone(source=self.source, name="Invalid", **changes)
            with self.assertRaises(ValidationError):
                zone.full_clean()

    def test_zone_create_and_admin_only_mutations(self):
        response = self.client.post(reverse("zone_create"), self.data())
        self.assertEqual(response.status_code, 302)
        zone = ParkingZone.objects.get(name="Zona nueva")
        self.assertEqual(zone.evaluations.count(), 1)
        self.assertTrue(AuditEvent.objects.filter(action="zone_saved").exists())
        self.client.force_login(self.guard)
        for name, args in [("zone_create", []), ("zone_edit", [zone.pk]), ("zone_evaluate", [zone.pk])]:
            self.assertEqual(self.client.post(reverse(name, args=args), self.data()).status_code, 403)

    def test_evaluation_requires_matching_completed_source(self):
        self.analysis.status = "failed"
        self.analysis.save()
        self.assertIsNone(enqueue_zone(self.zone, self.analysis))
        other = VideoSource.objects.create(name="Other", video="other.mp4", size=1, created_by=self.admin)
        self.analysis.source, self.analysis.status = other, "completed"
        self.analysis.save()
        self.assertIsNone(enqueue_zone(self.zone, self.analysis))

    def test_automatic_queue_after_new_analysis(self):
        enqueue_analysis(self.analysis)
        self.assertEqual(ZoneEvaluation.objects.count(), 1)

    def test_worker_recovers_and_processes_zone_without_loading_yolo(self):
        self.frames()
        item = enqueue_zone(self.zone, self.analysis)
        item.status = "running"
        item.save()
        with patch("operations.management.commands.analyze_videos.LocalDetector") as detector:
            call_command("analyze_videos", once=True, stdout=StringIO())
        detector.assert_not_called()
        item.refresh_from_db()
        self.assertEqual(item.status, "completed")
        self.assertEqual(item.alerts.count(), 1)

    def test_worker_queues_zones_when_yolo_job_completes(self):
        self.analysis.status = "queued"
        self.analysis.save()

        def completed(job, detector):
            VideoAnalysis.objects.filter(pk=job.pk).update(status="completed")

        with (
            patch("operations.management.commands.analyze_videos.LocalDetector"),
            patch("operations.management.commands.analyze_videos.process_job", side_effect=completed),
        ):
            call_command("analyze_videos", once=True, stdout=StringIO())
        self.assertEqual(ZoneEvaluation.objects.get().status, "queued")

    def test_review_is_audited_and_cannot_overwrite(self):
        self.frames()
        self.evaluate()
        alert = PresenceAlert.objects.get()
        url = reverse("alert_detail", args=[alert.pk])
        self.client.force_login(self.guard)
        self.assertEqual(
            self.client.post(url, {"state": "confirmed", "note": "Presencia revisada en MP4."}).status_code,
            302,
        )
        alert.refresh_from_db()
        self.assertEqual(alert.state, "confirmed")
        self.assertEqual(alert.reviewed_by, self.guard)
        self.client.post(url, {"state": "dismissed", "note": "No debe sobrescribir"})
        alert.refresh_from_db()
        self.assertEqual(alert.state, "confirmed")
        self.assertEqual(AuditEvent.objects.filter(action="alert_reviewed").count(), 1)

    def test_permissions_csrf_and_source_visibility(self):
        self.frames()
        self.evaluate()
        alert = PresenceAlert.objects.get()
        urls = [
            reverse("zone_evaluate", args=[self.zone.pk]),
            reverse("zone_create"),
            reverse("alert_detail", args=[alert.pk]),
            reverse("report_pdf", args=[self.analysis.pk]),
        ]
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.admin)
        for url in urls:
            self.assertEqual(csrf.post(url).status_code, 403)
        self.assertEqual(self.client.get(reverse("report_pdf", args=[self.analysis.pk])).status_code, 405)
        self.client.force_login(self.guard)
        self.source.is_enabled = False
        self.source.save()
        self.assertEqual(self.client.get(reverse("alert_detail", args=[alert.pk])).status_code, 404)
        self.assertEqual(self.client.get(reverse("zone_status", args=[self.zone.pk])).status_code, 404)
        self.assertEqual(self.client.post(reverse("report_pdf", args=[self.analysis.pk])).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(reverse("zone_list")).status_code, 302)

    def test_unconfirmed_video_delete_preserves_zone_history(self):
        self.client.post(reverse("camera_delete", args=[self.source.pk]))
        self.assertTrue(VideoSource.objects.filter(pk=self.source.pk).exists())
        self.assertTrue(Path(self.source.video.path).exists())

    def test_deleted_camera_cannot_enqueue_stale_analysis(self):
        evaluation = self.evaluate()
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(
                reverse("camera_delete", args=[self.source.pk]),
                {"confirm_delete": "yes"},
            )
        self.assertFalse(ZoneEvaluation.objects.filter(pk=evaluation.pk).exists())
        enqueue_analysis(self.analysis)
        evaluate(evaluation)
        self.assertFalse(ZoneEvaluation.objects.exists())
        self.assertFalse(PresenceAlert.objects.exists())

    def test_pdf_export_and_no_banner(self):
        self.frames()
        self.evaluate()
        response = self.client.post(reverse("report_pdf", args=[self.analysis.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/pdf")
        self.assertIn("no-store", response["Cache-Control"])
        text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(response.content)).pages)
        self.assertIn("Sin sitio piloto", text)
        self.assertIn("Zona A", text)
        self.assertIn("Pendiente", text)
        self.assertIn("no se identifica", text.lower())
        self.assertTrue(AuditEvent.objects.filter(action="report_exported").exists())
        self.assertNotContains(self.client.get(reverse("dashboard")), "environment-note")

    def test_pdf_pagination_long_text_and_markup_escape(self):
        self.frames()
        item = self.evaluate()
        alerts = [
            PresenceAlert(
                evaluation=item,
                pk=index + 1,
                start_ms=index * 1000,
                end_ms=(index + 3) * 1000,
                note="<b>Nota & revisión</b> " * 15,
            )
            for index in range(45)
        ]
        data = build_report(Installation.objects.get(pk=1), self.analysis, [item], alerts)
        reader = PdfReader(BytesIO(data))
        self.assertGreater(len(reader.pages), 2)
        self.assertIn("Alerta #45", "\n".join(page.extract_text() for page in reader.pages))
        self.assertIn("<b>Nota & revisión</b>", "\n".join(page.extract_text() for page in reader.pages))

    def test_invalid_report_filter_is_not_silently_ignored(self):
        response = self.client.get(reverse("report_list"), {"source": "not-an-id"})
        self.assertIn("source", response.context["form"].errors)
        self.assertEqual(response.context["page_obj"].paginator.count, 0)
