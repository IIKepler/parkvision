from io import BytesIO
from unittest.mock import patch

from django.test import Client, TestCase, override_settings
from django.urls import reverse
from pypdf import PdfReader

from accounts.models import User
from operations.models import (
    AuditEvent,
    DetectionFrame,
    ParkingZone,
    PresenceAlert,
    ProcessingAlert,
    VideoAnalysis,
    VideoSource,
    ZoneEvaluation,
)
from operations.zones_engine import enqueue_analysis, evaluate


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class ZoneDeleteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("delete.admin", role="admin")
        cls.guard = User.objects.create_user("delete.guard", role="guard")
        cls.source = VideoSource.objects.create(
            name="Camera fixture", video="fixture.mp4", size=1, created_by=cls.admin
        )
        cls.analysis = VideoAnalysis.objects.create(source=cls.source, status="completed")
        cls.frame = DetectionFrame.objects.create(analysis=cls.analysis, timestamp_ms=0, boxes=[])
        cls.zone = ParkingZone.objects.create(
            source=cls.source, name="Zona a eliminar", vertices=[[10, 10], [40, 10], [40, 40]]
        )
        cls.other = ParkingZone.objects.create(source=cls.source, name="Zona conservada")
        for zone in (cls.zone, cls.other):
            for revision, status in ((1, "completed"), (2, "running"), (3, "queued")):
                evaluation = ZoneEvaluation.objects.create(
                    zone=zone,
                    analysis=cls.analysis,
                    revision=revision,
                    zone_name=zone.name,
                    bounds=zone.bounds,
                    vertices=zone.vertices,
                    threshold_seconds=1,
                    status=status,
                )
                if status == "completed":
                    PresenceAlert.objects.create(
                        evaluation=evaluation,
                        start_ms=0,
                        end_ms=2000,
                        state="confirmed",
                        reviewed_by=cls.admin,
                        note="Revision que no debe copiarse a auditoria",
                    )
        cls.audit = AuditEvent.objects.create(actor=cls.admin, action=AuditEvent.Action.ZONE_SAVED)
        cls.technical = ProcessingAlert.objects.create(analysis=cls.analysis, kind="failed")

    def setUp(self):
        self.client.force_login(self.admin)
        self.url = reverse("zone_delete", args=[self.zone.pk])

    def test_confirmation_get_cancel_and_unconfirmed_post_preserve_history(self):
        response = self.client.get(self.url)
        self.assertContains(response, "Esta acción es permanente")
        self.assertContains(response, reverse("zone_list"))
        self.assertEqual(response.context["evaluation_count"], 3)
        self.assertEqual(response.context["alert_count"], 1)
        for value in (None, "", "no", "true"):
            response = self.client.post(self.url, {} if value is None else {"confirm_delete": value})
            self.assertContains(response, "Debes confirmar")
        self.assertEqual(ParkingZone.objects.count(), 2)
        self.assertEqual(ZoneEvaluation.objects.count(), 6)
        self.assertEqual(PresenceAlert.objects.count(), 2)
        self.assertFalse(AuditEvent.objects.filter(action="zone_deleted").exists())

    def test_confirmed_delete_preserves_camera_other_zone_and_audit(self):
        response = self.client.post(self.url, {"confirm_delete": "yes"})
        self.assertRedirects(response, reverse("zone_list"))
        self.assertFalse(ParkingZone.objects.filter(pk=self.zone.pk).exists())
        self.assertFalse(ZoneEvaluation.objects.filter(zone_id=self.zone.pk).exists())
        self.assertEqual(
            list(PresenceAlert.objects.values_list("evaluation__zone_id", flat=True)), [self.other.pk]
        )
        self.assertEqual(self.other.evaluations.count(), 3)
        for record in (self.source, self.analysis, self.frame, self.technical, self.audit):
            record.refresh_from_db()
        event = AuditEvent.objects.get(action="zone_deleted")
        self.assertEqual(event.actor, self.admin)
        self.assertEqual(
            event.details,
            {
                "zone_id": self.zone.pk,
                "source_id": self.source.pk,
                "nombre": self.zone.name,
                "evaluations": 3,
                "alerts": 1,
            },
        )
        self.assertEqual(self.client.post(self.url, {"confirm_delete": "yes"}).status_code, 404)
        self.assertEqual(AuditEvent.objects.filter(action="zone_deleted").count(), 1)
        response = self.client.post(reverse("report_pdf", args=[self.analysis.pk]))
        self.assertEqual(response.status_code, 200)
        text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(response.content)).pages)
        self.assertNotIn(self.zone.name, text)
        self.assertIn(self.other.name, text)

    def test_permissions_methods_csrf_and_button_visibility(self):
        self.assertContains(self.client.get(reverse("zone_list")), self.url)
        self.assertEqual(self.client.delete(self.url).status_code, 405)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.admin)
        self.assertEqual(csrf.post(self.url, {"confirm_delete": "yes"}).status_code, 403)
        self.client.force_login(self.guard)
        self.assertNotContains(self.client.get(reverse("zone_list")), self.url)
        self.assertEqual(self.client.get(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url, {"confirm_delete": "yes"}).status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(self.url).status_code, 302)
        self.assertEqual(self.client.post(self.url, {"confirm_delete": "yes"}).status_code, 302)
        self.assertTrue(ParkingZone.objects.filter(pk=self.zone.pk).exists())

    def test_failure_rolls_back_zone_history_and_audit(self):
        with patch("operations.zone_views.AuditEvent.objects.create", side_effect=RuntimeError("fixture")):
            with self.assertRaises(RuntimeError):
                self.client.post(self.url, {"confirm_delete": "yes"})
        self.assertTrue(ParkingZone.objects.filter(pk=self.zone.pk).exists())
        self.assertEqual(self.zone.evaluations.count(), 3)
        self.assertEqual(PresenceAlert.objects.count(), 2)
        self.assertFalse(AuditEvent.objects.filter(action="zone_deleted").exists())

    def test_running_worker_does_not_recreate_deleted_history(self):
        item = self.zone.evaluations.get(status="running")
        DetectionFrame.objects.bulk_create(
            [
                DetectionFrame(analysis=self.analysis, timestamp_ms=timestamp, boxes=[])
                for timestamp in range(200, 1200, 200)
            ]
        )
        deleted = False

        def delete_during_evaluation(*args, **kwargs):
            nonlocal deleted
            if not deleted:
                self.assertEqual(self.client.post(self.url, {"confirm_delete": "yes"}).status_code, 302)
                deleted = True
            return True

        with patch("operations.zones_engine.contains_vehicle", side_effect=delete_during_evaluation):
            evaluate(item)
        evaluate(item)
        enqueue_analysis(self.analysis)
        self.assertFalse(ZoneEvaluation.objects.filter(zone_id=self.zone.pk).exists())
        self.assertEqual(PresenceAlert.objects.count(), 1)

    def test_empty_disabled_rectangle_can_be_deleted(self):
        zone = ParkingZone.objects.create(source=self.source, name="Sin evaluar", is_enabled=False)
        response = self.client.post(reverse("zone_delete", args=[zone.pk]), {"confirm_delete": "yes"})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(ParkingZone.objects.filter(pk=zone.pk).exists())
        self.assertEqual(AuditEvent.objects.get(action="zone_deleted").details["evaluations"], 0)
