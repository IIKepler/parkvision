from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from operations.alert_evidence import parking_scene, presence_scene
from operations.models import (
    DetectionFrame,
    ParkingExpiry,
    ParkingPlayback,
    ParkingZone,
    PresenceAlert,
    VideoAnalysis,
    VideoSource,
    ZoneEvaluation,
)
from operations.parking import snapshot
from operations.tests.test_visits import SETTINGS


@override_settings(**SETTINGS)
class AlertEvidenceTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("evidence.admin", role="admin")
        self.guard = User.objects.create_user("evidence.guard", role="guard")
        self.source = VideoSource.objects.create(name="QA", video="qa.mp4", size=1, created_by=self.admin)
        self.zone = ParkingZone.objects.create(
            source=self.source, name="<script>zona</script>", is_parking=True
        )
        self.analysis = VideoAnalysis.objects.create(
            source=self.source, status="completed", duration_ms=20000
        )
        self.run = ParkingPlayback.objects.create(
            source=self.source,
            analysis=self.analysis,
            created_by=self.admin,
            mode="detection",
            zones=snapshot([self.zone]),
            timeline=[
                [2000, self.zone.pk, "occupied"],
                [8000, self.zone.pk, "free"],
                [10000, self.zone.pk, "unknown"],
            ],
        )
        self.alert = ParkingExpiry.objects.create(
            playback=self.run,
            zone_key=self.zone.pk,
            stay=1,
            zone_name=self.zone.name,
            started_ms=2000,
            due_ms=5000,
        )
        self.client.force_login(self.guard)

    def test_historical_state_does_not_follow_current_session_or_zone(self):
        self.run.states = {str(self.zone.pk): {"state": "free"}}
        self.run.save()
        self.zone.name = "Changed"
        self.zone.save()
        scene = parking_scene(self.alert, self.guard)
        self.assertEqual(scene["tiles"][0]["state"], "occupied")
        self.assertEqual(scene["tiles"][0]["name"], "<script>zona</script>")
        self.alert.due_ms = 9000
        self.assertEqual(parking_scene(self.alert, self.guard)["tiles"][0]["state"], "free")
        self.alert.due_ms = 12000
        self.assertEqual(parking_scene(self.alert, self.guard)["tiles"][0]["state"], "unknown")

    def test_manual_never_reconstructs_unrecorded_occupancy(self):
        self.run.mode = "manual"
        result = parking_scene(self.alert, self.guard)
        self.assertTrue(result["manual"])
        self.assertIsNone(result["seconds"])
        self.assertEqual(result["tiles"][0]["state"], "unknown")

    def test_private_page_svg_and_escaped_names(self):
        url = reverse("parking_evidence", args=[self.alert.pk])
        self.assertContains(self.client.get(url), "VISTA CENITAL DEMOSTRATIVA")
        feed = self.client.post(reverse("notification_feed")).json()
        item = next(i for i in feed["items"] if i["id"] == f"parking-{self.alert.pk}")
        self.assertEqual(item["url"], url)
        response = self.client.get(url + "?imagen=svg")
        self.assertEqual(response["Content-Type"], "image/svg+xml")
        self.assertNotContains(response, "<script>")
        self.source.is_enabled = False
        self.source.save()
        self.assertEqual(self.client.get(url).status_code, 404)
        self.assertEqual(self.client.get(url + "?imagen=svg").status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)

    def test_disabled_zone_excluded_and_direct_access_denied(self):
        self.zone.is_enabled = False
        self.zone.save()
        self.assertEqual(parking_scene(self.alert, self.guard)["tiles"], [])
        self.assertEqual(self.client.get(reverse("parking_evidence", args=[self.alert.pk])).status_code, 404)

    def test_presence_uses_saved_geometry_and_missing_samples_unknown(self):
        evaluation = ZoneEvaluation.objects.create(
            zone=self.zone,
            analysis=self.analysis,
            revision=1,
            zone_name="Original",
            bounds=[10, 10, 30, 30],
            threshold_seconds=10,
            status="completed",
        )
        alert = PresenceAlert.objects.create(evaluation=evaluation, start_ms=0, end_ms=6000)
        self.zone.x = 70
        self.zone.save()
        self.assertEqual(presence_scene(alert, self.guard)["tiles"][0]["state"], "unknown")
        for ms in range(0, 3000, 500):
            DetectionFrame.objects.create(
                analysis=self.analysis,
                timestamp_ms=ms,
                boxes=[{"kind": "car", "xyxy": [0.15, 0.15, 0.25, 0.25]}],
            )
        self.assertEqual(presence_scene(alert, self.guard)["tiles"][0]["state"], "occupied")
        response = self.client.get(reverse("alert_detail", args=[alert.pk]))
        self.assertContains(response, "Original")
        self.assertContains(response, 'data-start="2.000"')

    def test_person_detection_is_separate_from_vehicle_occupancy(self):
        DetectionFrame.objects.create(
            analysis=self.analysis,
            timestamp_ms=5000,
            boxes=[{"kind": "person", "xyxy": [0.15, 0.15, 0.2, 0.2]}],
        )
        result = parking_scene(self.alert, self.guard)
        self.assertTrue(result["tiles"][0]["person"])
        self.assertEqual(result["tiles"][0]["state"], "occupied")
        self.alert.due_ms = 12000
        self.assertNotIn("person", parking_scene(self.alert, self.guard)["tiles"][0])
