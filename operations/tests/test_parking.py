import json

from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from operations.models import (
    DetectionFrame,
    ParkingExpiry,
    ParkingPlayback,
    ParkingZone,
    VideoAnalysis,
    VideoSource,
)
from operations.parking import build_timeline, snapshot
from operations.tests.test_visits import SETTINGS


@override_settings(**SETTINGS)
class ParkingTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("parking.admin", role="admin")
        cls.guard = User.objects.create_user("parking.guard", role="guard")
        cls.source = VideoSource.objects.create(name="QA", video="qa.mp4", size=1, created_by=cls.admin)
        cls.zone = ParkingZone.objects.create(
            source=cls.source,
            name="A1",
            is_parking=True,
            is_visitor=True,
            visitor_limit_seconds=60,
            vertices=[[0, 0], [50, 0], [50, 50], [0, 50]],
        )
        cls.analysis = VideoAnalysis.objects.create(source=cls.source, status="completed", duration_ms=180000)

    def setUp(self):
        self.client.force_login(self.guard)

    def command(self, action, **extra):
        data = {"action": action, **extra}
        run = ParkingPlayback.objects.first()
        if run:
            data.update(id=run.pk, version=run.version)
        return self.client.post(
            reverse("parking_control", args=[self.source.pk]),
            json.dumps(data),
            content_type="application/json",
        )

    def create(self, mode="manual", speed=60):
        response = self.command("create", mode=mode, speed=speed)
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()["run"]

    def test_manual_clock_expiry_unique_and_exit_new_stay(self):
        self.create()
        self.command("occupancy", zone=self.zone.pk, state="occupied")
        self.command("tick", cursor_ms=1000)
        self.assertEqual(ParkingExpiry.objects.count(), 1)
        self.command("tick", cursor_ms=2000)
        self.assertEqual(ParkingExpiry.objects.count(), 1)
        self.command("occupancy", zone=self.zone.pk, state="free")
        self.command("occupancy", zone=self.zone.pk, state="occupied")
        self.command("tick", cursor_ms=3000)
        self.assertEqual(ParkingExpiry.objects.count(), 2)

    def test_unknown_keeps_stay_and_never_becomes_free(self):
        self.create()
        self.command("occupancy", zone=self.zone.pk, state="occupied")
        self.command("occupancy", zone=self.zone.pk, state="unknown")
        result = self.command("tick", cursor_ms=1000).json()["run"]
        self.assertEqual(result["states"][str(self.zone.pk)]["state"], "unknown")
        self.assertEqual(ParkingExpiry.objects.count(), 1)

    def test_reload_get_does_not_advance_clock(self):
        self.create()
        self.command("tick", cursor_ms=1000)
        url = reverse("parking_state", args=[self.source.pk])
        self.assertEqual(self.client.get(url).json()["run"]["clock_ms"], 60000)
        self.assertEqual(self.client.get(url).json()["run"]["clock_ms"], 60000)

    def test_stale_tab_and_seek_rejected_without_change(self):
        run = self.create()
        self.command("tick", cursor_ms=1000)
        url = reverse("parking_control", args=[self.source.pk])
        response = self.client.post(
            url,
            json.dumps(dict(action="tick", id=run["id"], version=0, cursor_ms=2000)),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual(self.command("tick", cursor_ms=25000).status_code, 400)
        self.assertEqual(self.command("tick", cursor_ms=0).status_code, 400)
        self.assertEqual(ParkingPlayback.objects.first().clock_ms, 60000)

    def test_mode_isolation_and_configuration_change(self):
        self.create(mode="detection")
        self.assertEqual(ParkingPlayback.objects.first().speed, 1)
        self.assertEqual(self.command("occupancy", zone=self.zone.pk, state="occupied").status_code, 400)
        self.zone.revision += 1
        self.zone.save()
        self.assertEqual(self.command("tick", cursor_ms=1000).status_code, 409)

    def test_permissions_csrf_and_hidden_source(self):
        url = reverse("parking_control", args=[self.source.pk])
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.guard)
        self.assertEqual(client.post(url, "{}", content_type="application/json").status_code, 403)
        self.assertEqual(self.client.get(url).status_code, 405)
        self.source.is_enabled = False
        self.source.save()
        self.assertEqual(self.command("create", mode="manual").status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(reverse("parking_state", args=[self.source.pk])).status_code, 302)

    def test_alert_in_global_feed_and_acknowledgement(self):
        self.create()
        self.command("occupancy", zone=self.zone.pk, state="occupied")
        self.command("tick", cursor_ms=1000)
        feed = self.client.post(reverse("notification_feed")).json()
        self.assertTrue(any(i["id"].startswith("parking-") for i in feed["items"]))
        alert = ParkingExpiry.objects.get()
        self.client.post(reverse("parking_acknowledge", args=[alert.pk]))
        alert.refresh_from_db()
        self.assertEqual(alert.acknowledged_by, self.guard)
        self.assertEqual(ParkingExpiry.objects.count(), 1)

    def test_timeline_debounce_person_exclusion_gap_and_free(self):
        car = {"kind": "car", "xyxy": [0.1, 0.1, 0.2, 0.2]}
        person = {"kind": "person", "xyxy": [0.1, 0.1, 0.2, 0.2]}
        for ms in range(0, 8500, 500):
            boxes = [car] if ms <= 2500 or ms == 3500 else [person]
            DetectionFrame.objects.create(analysis=self.analysis, timestamp_ms=ms, boxes=boxes)
        DetectionFrame.objects.create(analysis=self.analysis, timestamp_ms=15000, boxes=[])
        timeline = build_timeline(self.analysis, snapshot([self.zone]))
        self.assertEqual(timeline[0], [2000, self.zone.pk, "occupied"])
        self.assertIn([7000, self.zone.pk, "free"], timeline)
        self.assertIn([9000, self.zone.pk, "unknown"], timeline)

    def test_polygon_excludes_envelope_and_missing_samples(self):
        self.zone.vertices = [[0, 0], [50, 0], [0, 50]]
        for ms in range(0, 4000, 500):
            DetectionFrame.objects.create(
                analysis=self.analysis,
                timestamp_ms=ms,
                boxes=[{"kind": "car", "xyxy": [0.39, 0.39, 0.41, 0.41]}],
            )
        timeline = build_timeline(self.analysis, snapshot([self.zone]))
        self.assertEqual(timeline[0], [3000, self.zone.pk, "free"])
        self.assertFalse(any(event[2] == "occupied" for event in timeline))

    def test_new_session_keeps_old_alerts(self):
        self.create()
        self.command("occupancy", zone=self.zone.pk, state="occupied")
        self.command("tick", cursor_ms=1000)
        self.create()
        self.assertEqual(ParkingPlayback.objects.count(), 2)
        self.assertEqual(ParkingExpiry.objects.count(), 1)

    def test_two_minutes_equal_two_hours_and_natural_loop(self):
        self.zone.visitor_limit_seconds = 7200
        self.zone.save()
        self.create()
        self.command("occupancy", zone=self.zone.pk, state="occupied")
        for cursor in range(10000, 120000, 10000):
            self.command("tick", cursor_ms=cursor)
        self.assertEqual(ParkingExpiry.objects.count(), 0)
        self.command("tick", cursor_ms=120000)
        self.assertEqual(ParkingPlayback.objects.first().clock_ms, 7200000)
        self.assertEqual(ParkingExpiry.objects.count(), 1)
        for cursor in range(130000, 180001, 10000):
            self.command("tick", cursor_ms=cursor)
        self.assertEqual(self.command("tick", cursor_ms=500).status_code, 200)
        self.assertEqual(ParkingPlayback.objects.first().clock_ms, 10830000)
        self.assertEqual(ParkingExpiry.objects.count(), 1)

    def test_detected_stay_expires_before_confirmed_exit(self):
        for ms in range(0, 70000, 500):
            DetectionFrame.objects.create(
                analysis=self.analysis,
                timestamp_ms=ms,
                boxes=[{"kind": "car", "xyxy": [0.1, 0.1, 0.2, 0.2]}] if ms < 64000 else [],
            )
        self.create(mode="detection")
        for cursor in range(10000, 70001, 10000):
            self.command("tick", cursor_ms=cursor)
        run = ParkingPlayback.objects.first()
        self.assertEqual(run.states[str(self.zone.pk)]["state"], "free")
        self.assertIsNone(run.states[str(self.zone.pk)]["started"])
        self.assertEqual(ParkingExpiry.objects.count(), 1)
        self.assertEqual(self.command("tick", cursor_ms=1000).status_code, 400)

    def test_monitoring_and_alert_page_render(self):
        self.assertContains(self.client.get(reverse("monitoring")), "Monitoreo de espacios")
        self.assertContains(self.client.get(reverse("parking_alerts")), "Plazos de estacionamiento")
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("monitoring")), "data-account-settings")

    def test_disabled_zone_snapshot_hidden_from_guard(self):
        self.create()
        self.zone.is_enabled = False
        self.zone.save()
        result = self.client.get(reverse("parking_state", args=[self.source.pk])).json()["run"]
        self.assertEqual(result["zones"], [])
        self.assertEqual(result["states"], {})

    def test_zone_deletion_removes_only_its_playback_history(self):
        other = ParkingZone.objects.create(source=self.source, name="A2", is_parking=True)
        self.create()
        self.command("occupancy", zone=self.zone.pk, state="occupied")
        self.command("tick", cursor_ms=1000)
        self.client.force_login(self.admin)
        self.client.post(reverse("zone_delete", args=[self.zone.pk]), {"confirm_delete": "yes"})
        run = ParkingPlayback.objects.first()
        self.assertNotIn(str(self.zone.pk), run.states)
        self.assertIn(str(other.pk), run.states)
        self.assertEqual(ParkingExpiry.objects.count(), 0)
