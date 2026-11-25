from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from operations.models import (
    AuditEvent,
    ParkingZone,
    PresenceAlert,
    VideoAnalysis,
    VideoSource,
    ZoneEvaluation,
)


@override_settings(
    SECURE_SSL_REDIRECT=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class NotificationReviewTests(TestCase):
    def test_empty_monitoring_opens_phone_connection(self):
        self.source.is_enabled = False
        self.source.save()
        self.assertRedirects(self.client.get(reverse("monitoring")), reverse("live_monitor"))
        response = self.client.get(reverse("live_monitor"))
        self.assertContains(response, "Aún no hay cámaras configuradas.")

    def test_technical_review_does_not_resolve_fault(self):
        from operations.models import ProcessingAlert

        alert = ProcessingAlert.objects.create(
            analysis=self.alert.evaluation.analysis, kind="failed", reason="Archivo de prueba"
        )
        url = reverse("notification_review", args=[f"processing-{alert.pk}"])
        response = self.client.post(url, {"decision": "dismissed", "note": "Ensayo", "version": 0})
        self.assertEqual(response.status_code, 200)
        alert.refresh_from_db()
        self.assertIsNotNone(alert.acknowledged_at)
        self.assertIsNone(alert.resolved_at)
        first_ack = alert.acknowledged_at
        response = self.client.post(
            url, {"decision": "confirmed", "note": "Falla verificada", "version": response.json()["version"]}
        )
        self.assertEqual(response.status_code, 200)
        alert.refresh_from_db()
        self.assertEqual(alert.acknowledged_at, first_ack)
        self.assertIsNone(alert.resolved_at)

    def setUp(self):
        self.user = User.objects.create_user("review.guard", role="guard")
        self.source = VideoSource.objects.create(
            name="Fixture sintético", video="fixture.mp4", size=1, created_by=self.user
        )
        analysis = VideoAnalysis.objects.create(source=self.source)
        zone = ParkingZone.objects.create(source=self.source, name="Zona de prueba")
        evaluation = ZoneEvaluation.objects.create(
            zone=zone,
            analysis=analysis,
            revision=1,
            zone_name=zone.name,
            bounds=[0, 0, 10, 10],
            threshold_seconds=10,
        )
        self.alert = PresenceAlert.objects.create(evaluation=evaluation, start_ms=0, end_ms=11000)
        self.key = f"zone-{self.alert.pk}"
        self.url = reverse("notification_review", args=[self.key])
        self.client.force_login(self.user)

    def test_discard_correct_and_keep_evidence(self):
        self.assertEqual(self.client.post(self.url, {"decision": "dismissed", "version": 0}).status_code, 400)
        response = self.client.post(
            self.url, {"decision": "dismissed", "note": "Oclusión revisada", "version": 0}
        )
        self.assertEqual(response.status_code, 200)
        version = response.json()["version"]
        self.assertEqual(
            self.client.post(
                self.url, {"decision": "confirmed", "note": "Evidencia revisada", "version": 0}
            ).status_code,
            409,
        )
        response = self.client.post(
            self.url, {"decision": "confirmed", "note": "Corrección por evidencia", "version": version}
        )
        self.assertEqual(response.status_code, 200)
        self.alert.refresh_from_db()
        self.assertEqual(self.alert.state, "confirmed")
        records = AuditEvent.objects.filter(details__notification_key=self.key).order_by("pk")
        self.assertEqual(records.count(), 2)
        self.assertEqual(records.first().details["decision"], "dismissed")
        self.assertEqual(records.last().details["previous_decision"], version)
        self.assertTrue(ZoneEvaluation.objects.filter(pk=self.alert.evaluation_id).exists())
        self.assertContains(
            self.client.get(reverse("notification_history", args=[self.key])), "Corrección por evidencia"
        )

    def test_permissions_csrf_and_method(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.user)
        self.assertEqual(csrf.post(self.url, {"decision": "confirmed", "version": 0}).status_code, 403)
        self.source.is_enabled = False
        self.source.save()
        self.assertEqual(self.client.post(self.url, {"decision": "confirmed", "version": 0}).status_code, 404)
        self.assertEqual(self.client.get(reverse("notification_history", args=[self.key])).status_code, 404)

    def test_pending_feed_has_review_contract(self):
        response = self.client.post(reverse("notification_feed"))
        item = next(i for i in response.json()["items"] if i["id"] == self.key)
        self.assertEqual(item["review_url"], self.url)
        self.assertEqual(item["review_version"], 0)
