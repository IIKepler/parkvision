from datetime import timedelta
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import Mock, patch

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import Client, SimpleTestCase, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from pypdf import PdfReader

from accounts.models import User
from operations.models import (
    AuditEvent,
    DetectionFrame,
    EntryEvent,
    ParkingZone,
    PresenceAlert,
    SimulationSession,
    VideoAnalysis,
    VideoSource,
    Visit,
    VisitAlert,
    ZoneEvaluation,
)
from operations.vision import LocalDetector
from operations.visits import VisitForm
from operations.zones_engine import claim_evaluation, enqueue_zone, evaluate

SETTINGS = dict(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)


def box(track, x, kind="car"):
    return {"track_id": track, "kind": kind, "xyxy": [x - 0.025, 0.1, x + 0.025, 0.2], "confidence": 0.9}


@override_settings(**SETTINGS)
class VisitTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("visits.admin", role="admin")
        cls.guard = User.objects.create_user("visits.guard", role="guard")
        cls.source = VideoSource.objects.create(
            name="Acceso QA", video="fixture.mp4", size=1, created_by=cls.admin
        )
        cls.analysis = VideoAnalysis.objects.create(
            source=cls.source,
            status="completed",
            duration_ms=120000,
            tracking_enabled=True,
            sample_fps=5,
            detected_classes=["person", "car"],
        )
        cls.zone = ParkingZone.objects.create(
            source=cls.source,
            name="Entrada QA",
            is_entry=True,
            vertices=[[40, 0], [90, 0], [80, 100], [40, 100]],
            x=40,
            y=0,
            width=50,
            height=100,
        )
        DetectionFrame.objects.bulk_create(
            [
                DetectionFrame(
                    analysis=cls.analysis,
                    timestamp_ms=t,
                    boxes=[box(1, 0.2 if t == 0 else 0.5), box(2, 0.6, "person"), box(3, 0.7)],
                )
                for t in [0, 200, 400, 600]
            ]
        )

    def setUp(self):
        self.client.force_login(self.guard)
        self.evaluation = enqueue_zone(self.zone, self.analysis)
        evaluate(claim_evaluation())
        self.entry = EntryEvent.objects.get(track_id=1)

    def session(self):
        response = self.client.post(reverse("simulation_create", args=[self.analysis.pk]))
        self.assertEqual(response.status_code, 302)
        return SimulationSession.objects.get(archived=False)

    def advance(self, session, target):
        session.refresh_from_db()
        response = self.client.post(
            reverse("simulation_control", args=[session.pk]),
            {"action": "advance", "version": session.version, "target_ms": target},
        )
        self.assertEqual(response.status_code, 302)
        session.refresh_from_db()

    def register(self, session, duration="1", unit="minutes", entry=None):
        entry = entry or self.entry
        return self.client.post(
            reverse("visit_register", args=[session.pk, entry.pk]),
            {"duration": duration, "unit": unit, "confirm_entry": "on"},
        )

    def test_crossings_initial_observations_and_deduplication(self):
        self.assertEqual(EntryEvent.objects.count(), 3)
        self.assertEqual(self.entry.timestamp_ms, 200)
        self.assertFalse(self.entry.initial_observation)
        self.assertTrue(EntryEvent.objects.get(track_id=2).initial_observation)
        self.assertEqual(EntryEvent.objects.get(track_id=2).kind, "person")
        self.assertTrue(self.evaluation.is_entry)
        enqueue_zone(self.zone, self.analysis)
        self.assertIsNone(claim_evaluation())
        self.assertEqual(EntryEvent.objects.count(), 3)

    def test_gap_is_uncertain_and_polygon_envelope_is_not_entry(self):
        self.zone.revision += 1
        self.zone.save()
        DetectionFrame.objects.create(
            analysis=self.analysis, timestamp_ms=3000, boxes=[box(1, 0.5), box(5, 0.89)]
        )
        DetectionFrame.objects.create(analysis=self.analysis, timestamp_ms=3200, boxes=[box(5, 0.89)])
        item = enqueue_zone(self.zone, self.analysis)
        evaluate(claim_evaluation())
        self.assertTrue(item.entries.get(track_id=1, timestamp_ms=3000).initial_observation)
        self.assertFalse(item.entries.filter(track_id=5).exists())

    def test_old_analyses_require_reanalysis_and_inactive_restrictions_do_not_alert(self):
        self.analysis.tracking_enabled = False
        self.analysis.save()
        self.assertEqual(
            self.client.post(reverse("simulation_create", args=[self.analysis.pk])).status_code, 404
        )
        self.zone.revision += 1
        self.zone.rule = "restricted_person"
        self.zone.restriction_active = False
        self.zone.save()
        item = enqueue_zone(self.zone, self.analysis)
        evaluate(claim_evaluation())
        item.refresh_from_db()
        self.assertEqual(item.status, "completed")
        self.assertFalse(item.entries.exists())
        self.assertFalse(item.alerts_enabled)
        self.assertFalse(item.alerts.exists())

    def test_manual_registration_units_future_events_and_duplicates(self):
        session = self.session()
        self.assertEqual(self.register(session).status_code, 404)
        self.advance(session, 200)
        self.assertEqual(self.register(session, "0.5", "hours").status_code, 302)
        visit = Visit.objects.get()
        self.assertEqual((visit.duration_seconds, visit.due_ms), (1800, 1800200))
        self.assertEqual(self.register(session).status_code, 200)
        self.assertEqual(Visit.objects.count(), 1)
        self.assertEqual(self.register(session, entry=EntryEvent.objects.get(track_id=2)).status_code, 404)
        self.assertTrue(AuditEvent.objects.filter(action="visit_registered").exists())
        self.client.post(reverse("simulation_create", args=[self.analysis.pk]))
        self.assertEqual(SimulationSession.objects.count(), 1)

    def test_expiry_exact_boundary_feed_acknowledgement_and_manual_exit(self):
        session = self.session()
        self.advance(session, 200)
        self.register(session)
        visit = Visit.objects.get()
        self.advance(session, visit.due_ms)
        self.assertFalse(VisitAlert.objects.exists())
        self.advance(session, visit.due_ms + 1)
        feed = reverse("notification_feed")
        data = self.client.post(feed).json()
        alert = VisitAlert.objects.get()
        entry = next(item for item in data["items"] if item["id"] == f"visit-{alert.pk}")
        self.assertFalse(entry["sound"])
        self.assertIn("Requiere revisión", entry["reason"])
        self.assertIn("00:01:00.200", entry["detail"])
        self.client.post(feed)
        self.assertEqual(VisitAlert.objects.count(), 1)
        url = reverse("visit_detail", args=[visit.pk])
        self.client.post(url, {"action": "close"})
        visit.refresh_from_db()
        self.assertIsNone(visit.closed_ms)
        self.client.post(url, {"action": "acknowledge"})
        self.assertFalse(self.client.post(feed).json()["items"])
        visit.refresh_from_db()
        self.assertIsNone(visit.closed_ms)
        self.client.post(url, {"action": "close", "confirm_exit": "yes"})
        visit.refresh_from_db()
        self.assertEqual(visit.closed_ms, visit.due_ms + 1)
        self.assertEqual(visit.closed_by, self.guard)
        self.client.post(url, {"action": "close", "confirm_exit": "yes"})
        self.assertEqual(AuditEvent.objects.filter(action="visit_closed").count(), 1)

    def test_shared_clock_pause_stale_commands_end_and_archive(self):
        session = self.session()
        url = reverse("simulation_control", args=[session.pk])
        now = timezone.now()
        with patch("operations.visits.timezone.now", return_value=now):
            self.client.post(url, {"action": "play", "version": 1})
        session.refresh_from_db()
        self.assertEqual(session.clock_ms(now + timedelta(seconds=10)), 10000)
        with patch("operations.visits.timezone.now", return_value=now + timedelta(seconds=10)):
            self.client.post(url, {"action": "pause", "version": 1})
            session.refresh_from_db()
            self.assertTrue(session.running)
            self.client.post(url, {"action": "pause", "version": 2})
        session.refresh_from_db()
        self.assertFalse(session.running)
        self.assertEqual(session.clock_ms(now + timedelta(hours=2)), 10000)
        self.advance(session, 200)
        self.assertEqual(session.position_ms, 10000)
        self.register(session, "2", "hours")
        self.advance(session, 120000)
        self.assertFalse(VisitAlert.objects.exists())
        response = self.client.post(reverse("simulation_state", args=[session.pk]))
        self.assertIn("Fin de observación", response.json()["html"])
        self.client.post(url, {"action": "archive", "version": session.version, "confirm": "yes"})
        session.refresh_from_db()
        self.assertTrue(session.archived)
        self.assertEqual(self.register(session).status_code, 404)
        self.session()
        self.assertEqual(SimulationSession.objects.count(), 2)
        self.assertEqual(Visit.objects.count(), 1)

    def test_roles_hidden_source_zone_csrf_and_reanalysis_isolation(self):
        session = self.session()
        self.advance(session, 200)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.guard)
        for name, args in [
            ("simulation_state", [session.pk]),
            ("simulation_control", [session.pk]),
            ("simulation_create", [self.analysis.pk]),
            ("visit_register", [session.pk, self.entry.pk]),
        ]:
            self.assertEqual(csrf.post(reverse(name, args=args)).status_code, 403)
        self.register(session)
        visit = Visit.objects.get()
        self.zone.is_enabled = False
        self.zone.save()
        self.assertEqual(self.client.get(reverse("visit_detail", args=[visit.pk])).status_code, 404)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("visit_detail", args=[visit.pk])).status_code, 200)
        second = VideoAnalysis.objects.create(
            source=self.source, status="completed", tracking_enabled=True, duration_ms=1000
        )
        other = SimulationSession.objects.create(analysis=second, created_by=self.admin, position_ms=1000)
        self.assertEqual(self.register(other).status_code, 404)
        self.source.is_enabled = False
        self.source.save()
        self.client.force_login(self.guard)
        self.assertEqual(self.client.post(reverse("simulation_state", args=[session.pk])).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(reverse("visit_list")).status_code, 302)

    def test_snapshot_report_and_confirmed_zone_deletion(self):
        session = self.session()
        self.advance(session, 200)
        self.register(session)
        self.advance(session, 70000)
        visit = Visit.objects.get()
        self.zone.name = "Nombre nuevo"
        self.zone.revision += 1
        self.zone.save()
        response = self.client.post(reverse("report_pdf", args=[self.analysis.pk]))
        self.assertEqual(response.status_code, 200)
        text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(response.content)).pages)
        self.assertIn("Visitas registradas", text)
        self.assertIn("Entrada QA", text)
        self.assertIn("Aviso de vencimiento", text)
        other = ParkingZone.objects.create(source=self.source, name="Conservar")
        self.client.force_login(self.admin)
        url = reverse("zone_delete", args=[self.zone.pk])
        self.assertContains(self.client.get(url), "visitas (1)")
        with patch("operations.zone_views.AuditEvent.objects.create", side_effect=RuntimeError("fixture")):
            with self.assertRaises(RuntimeError):
                self.client.post(url, {"confirm_delete": "yes"})
        self.assertTrue(Visit.objects.filter(pk=visit.pk).exists())
        self.client.post(url, {"confirm_delete": "yes"})
        self.assertFalse(Visit.objects.exists())
        self.assertFalse(EntryEvent.objects.exists())
        self.assertFalse(VisitAlert.objects.exists())
        self.assertTrue(ParkingZone.objects.filter(pk=other.pk).exists())
        self.assertTrue(VideoAnalysis.objects.filter(pk=self.analysis.pk).exists())

    def test_camera_deletion_includes_sessions_and_visit_history(self):
        session = self.session()
        self.advance(session, 200)
        self.register(session)
        self.client.force_login(self.admin)
        response = self.client.post(
            reverse("camera_delete", args=[self.source.pk]), {"confirm_delete": "yes"}
        )
        self.assertEqual(response.status_code, 302)
        for model in (VisitAlert, Visit, SimulationSession, EntryEvent, ZoneEvaluation, VideoAnalysis):
            self.assertFalse(model.objects.exists())

    def test_closed_visit_does_not_expire_and_late_registration_does(self):
        session = self.session()
        self.advance(session, 200)
        self.register(session)
        self.client.post(
            reverse("visit_detail", args=[Visit.objects.get().pk]),
            {"action": "close", "confirm_exit": "yes"},
        )
        self.advance(session, 70000)
        self.assertFalse(VisitAlert.objects.exists())
        self.register(session, entry=EntryEvent.objects.get(track_id=3))
        alert = VisitAlert.objects.get()
        self.assertEqual(alert.observed_ms, 70000)
        self.assertEqual(alert.visit.due_ms, 60000)

    def test_new_evaluation_does_not_change_existing_simulation(self):
        session = self.session()
        self.advance(session, 200)
        self.zone.revision += 1
        self.zone.save()
        revised = enqueue_zone(self.zone, self.analysis)
        evaluate(claim_evaluation())
        self.assertEqual(list(session.evaluations.values_list("pk", flat=True)), [self.evaluation.pk])
        self.assertEqual(self.register(session, entry=revised.entries.get(track_id=1)).status_code, 404)


class DurationTests(SimpleTestCase):
    def test_duration_validation(self):
        for value in ["0", "-1", "NaN", "Infinity", "999999999999999999999", ".01"]:
            form = VisitForm({"duration": value, "unit": "minutes", "confirm_entry": "on"})
            self.assertFalse(form.is_valid(), value)
        form = VisitForm({"duration": "1.5", "unit": "hours", "confirm_entry": "on"})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data["seconds"], 5400)

    def test_actual_bytetrack_preserves_boxes_and_resets_between_videos(self):
        import numpy as np
        import torch
        from ultralytics.engine.results import Boxes

        detector = LocalDetector.__new__(LocalDetector)
        detector.classes, detector.device = [2], "cpu"
        detector.model = Mock(names={2: "car"})
        result = SimpleNamespace(
            boxes=Boxes(torch.tensor([[10, 10, 40, 40, 0.9, 2]], dtype=torch.float32), (100, 100))
        )
        detector.model.predict.return_value = [result]
        detector.start_video(5)
        first = detector.detect(np.zeros((100, 100, 3), dtype=np.uint8), 0.35, 640)
        second = detector.detect(np.zeros((100, 100, 3), dtype=np.uint8), 0.35, 640)
        self.assertEqual(first[0]["track_id"], second[0]["track_id"])
        self.assertEqual(first[0]["kind"], "car")
        self.assertEqual(first[0]["xyxy"], [0.1, 0.1, 0.4, 0.4])
        detector.start_video(5)
        self.assertEqual(detector.tracker.frame_id, 0)


class VisitsMigrationTests(TransactionTestCase):
    def test_additive_migration_preserves_existing_zone_and_alert(self):
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(latest))
        old = [("operations", "0010_zone_deleted_audit")]
        executor.migrate(old)
        apps = executor.loader.project_state(old).apps
        user = apps.get_model("accounts", "User").objects.create(username="legacy.visits", role="admin")
        source = apps.get_model("operations", "VideoSource").objects.create(
            name="Legacy", video="fixture.mp4", size=1, created_by_id=user.pk
        )
        zone = apps.get_model("operations", "ParkingZone").objects.create(
            source_id=source.pk, name="Old zone", vertices=[[10, 10], [30, 10], [30, 30]]
        )
        analysis = apps.get_model("operations", "VideoAnalysis").objects.create(
            source_id=source.pk, status="completed"
        )
        evaluation = apps.get_model("operations", "ZoneEvaluation").objects.create(
            zone_id=zone.pk,
            analysis_id=analysis.pk,
            revision=1,
            zone_name=zone.name,
            bounds=[10, 10, 20, 20],
            threshold_seconds=1,
        )
        alert = apps.get_model("operations", "PresenceAlert").objects.create(
            evaluation_id=evaluation.pk, start_ms=0, end_ms=2000, note="Preservar nota"
        )
        MigrationExecutor(connection).migrate(latest)
        self.assertFalse(ParkingZone.objects.get(pk=zone.pk).is_entry)
        self.assertFalse(VideoAnalysis.objects.get(pk=analysis.pk).tracking_enabled)
        self.assertEqual(PresenceAlert.objects.get(pk=alert.pk).note, "Preservar nota")
        self.assertFalse(Visit.objects.exists())
