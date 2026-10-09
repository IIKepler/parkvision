from datetime import timedelta
from unittest.mock import patch

from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from operations.models import ParkingZone, PresenceAlert, ProcessingAlert, VideoAnalysis, VideoSource
from operations.vision import save_batch
from operations.zones_engine import claim_evaluation, contains_vehicle, enqueue_zone, evaluate


@override_settings(
    SECURE_SSL_REDIRECT=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class NotificationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("notice.admin", role="admin")
        cls.guard = User.objects.create_user("notice.guard", role="guard")
        cls.source = VideoSource.objects.create(
            name="Prueba", size=1, video="fixture.mp4", created_by=cls.admin
        )

    def setUp(self):
        self.client.force_login(self.guard)
        self.url = reverse("notification_feed")

    def test_permissions_csrf_and_no_alerts_on_idle(self):
        self.assertEqual(self.client.post(self.url).json()["items"], [])
        self.assertEqual(self.client.get(self.url).status_code, 405)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.guard)
        self.assertEqual(csrf.post(self.url).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.post(self.url).status_code, 302)

    def test_overlay_controls_are_available_to_guard(self):
        response = self.client.get(reverse("dashboard"))
        for attribute in [
            'popovertarget="notification-panel"',
            'popover="auto"',
            'aria-controls="notification-panel"',
            'aria-expanded="false"',
            "data-notification-close",
            "data-alert-badge",
        ]:
            self.assertContains(response, attribute)

    def test_stall_threshold_dedup_recovery_and_failure_sound(self):
        now = timezone.now()
        job = VideoAnalysis.objects.create(source=self.source, status="running", started_at=now)
        with patch("operations.notifications.timezone.now", return_value=now + timedelta(seconds=30)):
            self.assertEqual(self.client.post(self.url).json()["items"], [])
        with patch("operations.notifications.timezone.now", return_value=now + timedelta(seconds=31)):
            item = self.client.post(self.url).json()["items"][0]
            self.assertTrue(item["sound"])
            self.client.post(self.url)
            self.assertEqual(ProcessingAlert.objects.count(), 1)
        # Simulate fresh results after the incident, not merely a worker heartbeat.
        save_batch(job.pk, [], result_at=now + timedelta(seconds=32))
        self.assertEqual(self.client.post(self.url).json()["items"], [])
        self.assertIsNotNone(ProcessingAlert.objects.get().resolved_at)
        job.refresh_from_db()
        job.status, job.error = "failed", "No se puede abrir el archivo."
        job.save()
        item = self.client.post(self.url).json()["items"][0]
        self.assertFalse(item["sound"])
        self.assertEqual(item["reason"], job.error)

    def test_hidden_sources_and_acknowledgement(self):
        job = VideoAnalysis.objects.create(source=self.source, status="failed", error="Fallo controlado")
        self.client.post(self.url)
        alert = ProcessingAlert.objects.get(analysis=job)
        acknowledge = reverse("processing_alert_acknowledge", args=[alert.pk])
        self.assertEqual(self.client.post(acknowledge).status_code, 302)
        self.client.post(acknowledge)
        alert.refresh_from_db()
        self.assertEqual(alert.acknowledged_by, self.guard)
        self.assertEqual(self.client.post(self.url).json()["items"], [])
        self.source.is_enabled = False
        self.source.save()
        self.assertEqual(
            self.client.get(reverse("processing_alert_detail", args=[alert.pk])).status_code, 404
        )
        self.assertEqual(self.client.post(acknowledge).status_code, 404)

    def test_video_with_processing_alert_preserves_history(self):
        job = VideoAnalysis.objects.create(source=self.source, status="failed")
        self.client.post(self.url)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse("camera_delete", args=[self.source.pk])).status_code, 200)
        self.assertTrue(VideoSource.objects.filter(pk=self.source.pk).exists())
        self.assertTrue(ProcessingAlert.objects.filter(analysis=job).exists())

    def test_person_rule_needs_active_restriction_and_person_analysis(self):
        zone = ParkingZone.objects.create(source=self.source, name="Restringida", rule="restricted_person")
        job = VideoAnalysis.objects.create(source=self.source, status="completed")
        self.assertIsNone(enqueue_zone(zone, job))
        zone.restriction_active = True
        zone.save()
        enqueue_zone(zone, job)
        evaluation = claim_evaluation()
        evaluate(evaluation)
        evaluation.refresh_from_db()
        self.assertEqual(evaluation.status, "failed")
        self.assertIn("no incluyó personas", evaluation.error)
        self.assertFalse(PresenceAlert.objects.exists())

    def test_person_after_five_seconds_and_vehicle_isolation(self):
        zone = ParkingZone.objects.create(
            source=self.source, name="Restringida", rule="restricted_person", restriction_active=True
        )
        box = {"kind": "person", "class_id": 4, "label": "Persona", "xyxy": [0.15, 0.15, 0.3, 0.3]}
        self.assertFalse(contains_vehicle(zone.bounds, [box]))
        self.assertTrue(contains_vehicle(zone.bounds, [box], zone.rule))
        for end in [5000, 5200]:
            job = VideoAnalysis.objects.create(
                source=self.source, status="completed", detected_classes=["person"]
            )
            for ms in range(0, end + 1, 200):
                job.frames.create(timestamp_ms=ms, boxes=[box])
            enqueue_zone(zone, job)
            evaluate(claim_evaluation())
            self.assertEqual(job.zone_evaluations.get().alerts.count(), int(end > 5000))
        item = self.client.post(self.url).json()["items"][0]
        self.assertTrue(item["sound"])
        self.assertIn("no identifica intrusos", item["reason"])

    def test_vehicle_authorization_is_not_invented(self):
        zone = ParkingZone.objects.create(
            source=self.source, name="Plaza", rule="restricted_vehicle", restriction_active=True
        )
        job = VideoAnalysis.objects.create(source=self.source, status="completed", sample_fps=1)
        for ms in range(0, 32000, 1000):
            job.frames.create(timestamp_ms=ms, boxes=[{"kind": "car", "xyxy": [0.15, 0.15, 0.3, 0.3]}])
        enqueue_zone(zone, job)
        evaluate(claim_evaluation())
        item = self.client.post(self.url).json()["items"][0]
        self.assertIn("requiere revisión", item["reason"])
        self.assertIn("no acredita infracción", item["reason"])
