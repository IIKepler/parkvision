import json
import queue
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from io import BytesIO, StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from django.core.management import call_command
from django.db import connections
from django.test import Client, TestCase, TransactionTestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from operations.live_state import check_expiries, gap, observe, payload, zone_snapshot
from operations.live_transport import MAX_JPEG, jpeg_valid, validate_endpoint
from operations.live_worker import publish, reset_on_start
from operations.models import (
    AuditEvent,
    LiveCamera,
    LiveEvent,
    LiveExpiry,
    LiveParkingZone,
    LiveSession,
    LiveStay,
    ParkingPlayback,
    ParkingZone,
    ProcessingAlert,
    VideoAnalysis,
    VideoSource,
)
from operations.monitor_metrics import counts, summary
from operations.tests.test_visits import SETTINGS


@override_settings(**SETTINGS)
class MonitorIncrementTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("admin.increment", role="admin")
        self.guard = User.objects.create_user("guard.increment", role="guard")
        self.client.force_login(self.guard)
        self.source = VideoSource.objects.create(
            name="Fixture ficticio", video="fixture.mp4", size=1, created_by=self.admin
        )
        self.zone = ParkingZone.objects.create(source=self.source, name="A1", is_parking=True)
        self.analysis = VideoAnalysis.objects.create(
            source=self.source, status="completed", duration_ms=10000
        )

    def ensure(self):
        return self.client.post(
            reverse("parking_control", args=[self.source.pk]),
            json.dumps({"action": "ensure"}),
            content_type="application/json",
        )

    def test_play_ensure_reuses_and_preserves_saved_cursor(self):
        first = self.ensure().json()["run"]
        ParkingPlayback.objects.filter(pk=first["id"]).update(cursor_ms=3000, clock_ms=3000)
        second = self.ensure().json()["run"]
        self.assertEqual(second["id"], first["id"])
        self.assertEqual(second["cursor_ms"], 3000)
        self.assertEqual(ParkingPlayback.objects.count(), 1)

    def test_ensure_does_not_replace_manual_finished_or_obsolete_geometry(self):
        self.ensure()
        run = ParkingPlayback.objects.get()
        for change in (
            {"mode": "manual"},
            {"mode": "detection", "cursor_ms": 10000},
            {"cursor_ms": 0, "zones": []},
        ):
            ParkingPlayback.objects.filter(pk=run.pk).update(**change)
            response = self.ensure()
            self.assertEqual(response.status_code, 409)
            self.assertTrue(response.json()["review_only"])
            self.assertEqual(ParkingPlayback.objects.count(), 1)

    def test_missing_analysis_and_zones_do_not_create_or_queue(self):
        self.analysis.delete()
        self.assertEqual(self.ensure().status_code, 400)
        self.assertFalse(ParkingPlayback.objects.exists())
        self.assertFalse(VideoAnalysis.objects.exists())

    def test_metrics_unknown_counts_denominator_roles_and_no_mutation(self):
        ParkingZone.objects.create(source=self.source, name="A2", is_parking=True)
        ParkingZone.objects.create(source=self.source, name="Entrada", is_entry=True)
        VideoAnalysis.objects.create(source=self.source, status="failed", error="fixture")
        before = AuditEvent.objects.count()
        result = self.client.get(reverse("monitor_metrics")).json()
        self.assertNotIn("administration", result)
        self.assertEqual(result["cameras"][0]["unknown"], 2)
        self.assertIsNone(result["cameras"][0]["occupancy"])
        self.assertEqual(AuditEvent.objects.count(), before)
        self.assertFalse(ProcessingAlert.objects.exists())
        self.assertEqual(
            counts(["occupied", "free", "unknown"]),
            dict(occupied=1, free=1, unknown=1, total=3, coverage=66.7, occupancy=50),
        )
        self.assertIn("administration", summary(self.admin))

    def test_metric_snapshot_invalidated_by_zone_edit_hidden_sources_excluded(self):
        self.ensure()
        run = ParkingPlayback.objects.get()
        run.states = {str(self.zone.pk): {"state": "occupied"}}
        run.save()
        self.assertEqual(summary(self.guard)["cameras"][0]["occupied"], 1)
        self.zone.revision += 1
        self.zone.save()
        self.assertEqual(summary(self.guard)["cameras"][0]["unknown"], 1)
        self.source.is_enabled = False
        self.source.save()
        self.assertEqual(summary(self.admin)["cameras"], [])

    def test_four_tiles_pagination_and_legacy_visits_link(self):
        for n in range(4):
            VideoSource.objects.create(
                name=f"Fixture {n}", video="fixture.mp4", size=1, created_by=self.admin
            )
        response = self.client.get(reverse("monitoring"))
        self.assertContains(response, "data-parking-monitor", count=4)
        self.assertContains(
            self.client.get(reverse("monitoring") + "?page=2"), "data-parking-monitor", count=1
        )
        self.assertNotContains(response, "data-visits-workspace")
        self.assertRedirects(
            self.client.get(reverse("monitoring") + f"?source={self.source.pk}&visits=1"),
            reverse("visit_list") + f"?source={self.source.pk}",
        )

    def test_live_priority_keeps_mp4_queued_without_false_stall(self):
        LiveCamera.objects.create(endpoint="http://192.168.1.25/video", desired="running")
        self.analysis.status = "queued"
        self.analysis.created_at = timezone.now() - timedelta(minutes=5)
        self.analysis.save()
        with patch("operations.management.commands.analyze_videos.LocalDetector") as detector:
            call_command("analyze_videos", once=True, stdout=StringIO())
            detector.assert_not_called()
        self.analysis.refresh_from_db()
        self.assertEqual(self.analysis.status, "queued")
        self.client.post(reverse("notification_feed"))
        self.assertFalse(ProcessingAlert.objects.exists())


@override_settings(**SETTINGS)
class ConcurrentPlayTests(TransactionTestCase):
    def test_two_clients_create_only_one_run(self):
        from operations.models import Installation

        Installation.objects.get_or_create(pk=1)
        user = User.objects.create_user("parallel.guard", role="guard")
        source = VideoSource.objects.create(
            name="Fixture concurrencia", video="qa.mp4", size=1, created_by=user
        )
        ParkingZone.objects.create(source=source, name="A", is_parking=True)
        VideoAnalysis.objects.create(source=source, status="completed", duration_ms=10000)
        clients = [Client(), Client()]
        for client in clients:
            client.force_login(user)

        def execute(client):
            try:
                return client.post(
                    reverse("parking_control", args=[source.pk]),
                    json.dumps({"action": "ensure"}),
                    content_type="application/json",
                ).json()["run"]["id"]
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = list(executor.map(execute, clients))
        self.assertEqual(results[0], results[1])
        self.assertEqual(ParkingPlayback.objects.count(), 1)


@override_settings(**SETTINGS)
class LiveTests(TestCase):
    def test_maintenance_resume_preserves_stay_timer_and_records_gap(self):
        from operations.live_worker import resume_existing_session

        self.camera.desired = "running"
        self.camera.save()
        started = timezone.now() - timedelta(seconds=10)
        stay = LiveStay.objects.create(
            session=self.session,
            zone=self.zone,
            zone_name=self.zone.name,
            started_at=started,
            last_observed_at=started,
            limit_seconds=60,
        )
        with (
            TemporaryDirectory() as directory,
            patch("operations.live_worker.cache_dir", return_value=Path(directory)),
        ):
            resume_existing_session()
        stay.refresh_from_db()
        self.session.refresh_from_db()
        self.camera.refresh_from_db()
        self.assertEqual(stay.started_at, started)
        self.assertEqual(stay.limit_seconds, 60)
        self.assertIsNone(stay.ended_at)
        self.assertIsNone(self.session.ended_at)
        self.assertTrue(stay.uncertain)
        self.assertTrue(self.session.gap_open)
        self.assertEqual(self.camera.desired, "running")
        self.assertEqual(self.camera.generation, self.session.generation)

    def test_video_frames_do_not_advance_or_rewrite_analysis(self):
        from operations.live_worker import publish_preview

        self.camera.desired = "running"
        self.camera.save()
        with (
            TemporaryDirectory() as directory,
            patch("operations.live_state.cache_dir", return_value=Path(directory)),
            patch("operations.live_worker.cache_dir", return_value=Path(directory)),
        ):
            self.assertTrue(publish(self.camera, (1, timezone.now().timestamp(), b"fixture"), []))
            before = LiveEvent.objects.count()
            for sequence in range(2, 42):
                self.assertTrue(
                    publish_preview(self.camera, (sequence, timezone.now().timestamp(), b"fixture"))
                )
            self.camera.refresh_from_db()
            self.assertEqual(self.camera.image_seq, 1)
            self.assertEqual(self.camera.result_seq, 1)
            self.assertEqual(LiveEvent.objects.count(), before)
            state = payload(self.camera)
            self.assertEqual(state["preview"]["image_seq"], 41)
            self.assertTrue(state["observed"])
            self.assertEqual(len(list(Path(directory).glob("preview-*.jpg"))), 8)
            # A delayed analysis result must not move the visible video backwards.
            self.assertTrue(publish(self.camera, (20, timezone.now().timestamp(), b"fixture"), []))
            self.camera.refresh_from_db()
            self.assertEqual(payload(self.camera)["preview"]["image_seq"], 41)
            old = timezone.now() - timedelta(seconds=4)
            self.camera.result_at = self.camera.received_at = old
            self.camera.save()
            self.assertFalse(payload(self.camera)["observed"])
            self.assertTrue(payload(self.camera)["preview"]["image_fresh"])

    def test_transport_preview_remains_private_and_expires(self):
        import os

        from operations.live_worker import publish_preview

        self.camera.desired = "running"
        self.camera.save()
        with (
            TemporaryDirectory() as directory,
            patch("operations.live_state.cache_dir", return_value=Path(directory)),
            patch("operations.live_worker.cache_dir", return_value=Path(directory)),
        ):
            self.assertTrue(publish_preview(self.camera, (3, timezone.now().timestamp(), b"fixture")))
            url = reverse("live_preview_frame", args=[0, 3])
            self.assertEqual(self.client.get(url).status_code, 200)
            self.assertEqual(self.client.get(reverse("live_preview_frame", args=[0, 4])).status_code, 404)
            path = Path(directory) / "preview-0-3.jpg"
            old = (timezone.now() - timedelta(seconds=4)).timestamp()
            os.utime(path, (old, old))
            self.assertEqual(self.client.get(url).status_code, 404)
            self.client.logout()
            self.assertEqual(self.client.get(url).status_code, 302)

    def test_frame_handoff_is_bounded_and_locked_cleanup_is_retried(self):
        from operations.live_worker import clear_cache

        with TemporaryDirectory() as directory:
            cache = Path(directory)
            for seq in range(1, 12):
                (cache / f"frame-0-{seq}.jpg").write_bytes(b"fixture")
            with patch("operations.live_worker.cache_dir", return_value=cache):
                clear_cache(keep="frame-0-11.jpg")
                self.assertEqual(len(list(cache.glob("*.jpg"))), 8)
                with patch.object(Path, "unlink", side_effect=PermissionError("Windows lock")):
                    clear_cache()
                clear_cache()
                self.assertEqual(list(cache.iterdir()), [])

    def test_previous_fresh_frame_can_finish_loading_but_expired_frame_is_rejected(self):
        import os

        self.camera.desired = "probe"
        self.camera.image_seq = 4
        self.camera.received_at = timezone.now()
        self.camera.save()
        with (
            TemporaryDirectory() as directory,
            patch("operations.live_state.cache_dir", return_value=Path(directory)),
        ):
            frame = Path(directory) / "frame-0-3.jpg"
            frame.write_bytes(b"fixture")
            self.assertEqual(self.client.get(reverse("live_frame", args=[0, 3])).status_code, 200)
            old = (timezone.now() - timedelta(seconds=4)).timestamp()
            os.utime(frame, (old, old))
            self.assertEqual(self.client.get(reverse("live_frame", args=[0, 3])).status_code, 404)
            self.assertEqual(self.client.get(reverse("live_frame", args=[0, 5])).status_code, 404)
            self.assertEqual(self.client.get(reverse("live_frame", args=[99, 3])).status_code, 404)

    def test_analysis_can_start_from_connected_preview(self):
        self.camera.desired = "probe"
        self.camera.save()
        response = self.command("start")
        self.assertEqual(response.status_code, 200)
        self.camera.refresh_from_db()
        self.assertEqual(self.camera.desired, "running")

    def setUp(self):
        self.admin = User.objects.create_user("live.admin", role="admin")
        self.guard = User.objects.create_user("live.guard", role="guard")
        self.camera = LiveCamera.objects.create(endpoint="http://192.168.1.25:8080/video")
        self.zone = LiveParkingZone.objects.create(
            camera=self.camera,
            name="Fixture A",
            vertices=[[0, 0], [50, 0], [50, 50], [0, 50]],
            is_visitor=True,
            visitor_limit_seconds=60,
        )
        self.session = LiveSession.objects.create(
            camera=self.camera, generation=0, created_by=self.admin, zones=zone_snapshot(self.camera)
        )
        self.boxes = [dict(kind="car", xyxy=[0.1, 0.1, 0.3, 0.3])]
        self.now = timezone.now()
        self.client.force_login(self.admin)

    def command(self, action, **data):
        self.camera.refresh_from_db()
        if action == "zone":
            data["image_proof"] = payload(self.camera)["image_proof"]
        return self.client.post(
            reverse("live_control"),
            json.dumps(
                dict(action=action, generation=self.camera.generation, revision=self.camera.revision, **data)
            ),
            content_type="application/json",
        )

    def test_fresh_consecutive_samples_only_confirm_vehicle_and_clear(self):
        observe(self.session, self.boxes, self.now)
        self.assertFalse(LiveStay.objects.exists())
        observe(self.session, self.boxes, self.now + timedelta(seconds=2))
        self.assertEqual(self.session.states[str(self.zone.pk)]["state"], "occupied")
        self.assertEqual(LiveStay.objects.count(), 1)
        observe(self.session, [], self.now + timedelta(seconds=3))
        observe(self.session, [], self.now + timedelta(seconds=5))
        self.assertEqual(self.session.states[str(self.zone.pk)]["state"], "occupied")
        observe(self.session, [], self.now + timedelta(seconds=6))
        self.assertEqual(self.session.states[str(self.zone.pk)]["state"], "free")
        self.assertIsNotNone(LiveStay.objects.get().ended_at)

    def test_gap_resets_confirmation_preserves_stay_and_expiry_is_unique_uncertain(self):
        observe(self.session, self.boxes, self.now)
        observe(self.session, self.boxes, self.now + timedelta(seconds=2))
        gap(self.session, self.now + timedelta(seconds=6))
        self.assertEqual(self.session.states[str(self.zone.pk)]["state"], "unknown")
        self.assertIsNone(LiveStay.objects.get().ended_at)
        check_expiries(self.session, self.now + timedelta(seconds=65))
        check_expiries(self.session, self.now + timedelta(seconds=66))
        self.assertEqual(LiveExpiry.objects.count(), 1)
        self.assertIn("continuidad por verificar", LiveExpiry.objects.get().reason)
        observe(self.session, self.boxes, self.now + timedelta(seconds=67))
        self.assertEqual(self.session.states[str(self.zone.pk)]["state"], "unknown")

    def test_person_or_outside_polygon_does_not_count_as_vehicle(self):
        for second in range(5):
            observe(
                self.session,
                [dict(kind="person", xyxy=[0.1, 0.1, 0.3, 0.3]), dict(kind="car", xyxy=[0.7, 0.7, 0.9, 0.9])],
                self.now + timedelta(seconds=second),
            )
        self.assertEqual(self.session.states[str(self.zone.pk)]["state"], "free")
        self.assertFalse(LiveStay.objects.exists())

    def test_stale_or_mismatched_image_never_free(self):
        observe(self.session, [], self.now)
        observe(self.session, [], self.now + timedelta(seconds=2))
        observe(self.session, [], self.now + timedelta(seconds=3))
        self.camera.desired = "running"
        self.camera.image_seq = self.camera.result_seq = 10
        self.camera.received_at = self.camera.result_at = self.now + timedelta(seconds=3)
        self.assertEqual(
            payload(self.camera, self.now + timedelta(seconds=4))["states"][str(self.zone.pk)], "free"
        )
        self.assertEqual(
            payload(self.camera, self.now + timedelta(seconds=6))["states"][str(self.zone.pk)], "unknown"
        )
        self.camera.result_seq = 9
        self.assertFalse(payload(self.camera, self.now + timedelta(seconds=4))["observed"])

    def test_permissions_csrf_revision_endpoint_and_get_readonly(self):
        self.client.force_login(self.guard)
        self.assertEqual(
            self.command("configure", name="x", endpoint=self.camera.endpoint, enabled=True).status_code, 403
        )
        self.assertEqual(self.command("zone").status_code, 403)
        before = LiveEvent.objects.count()
        self.assertNotIn("endpoint", self.client.get(reverse("live_state")).json()["camera"])
        self.assertNotContains(self.client.get(reverse("live_monitor")), self.camera.endpoint)
        self.assertEqual(LiveEvent.objects.count(), before)
        protected = Client(enforce_csrf_checks=True)
        protected.force_login(self.guard)
        self.assertEqual(protected.post(reverse("live_control"), {"action": "start"}).status_code, 403)
        self.assertEqual(self.client.get(reverse("live_control")).status_code, 405)
        self.assertEqual(
            self.client.post(
                reverse("live_control"),
                json.dumps({"action": "stop", "revision": -1, "generation": 0}),
                content_type="application/json",
            ).status_code,
            409,
        )

    def test_start_stop_retains_history_and_restart_requires_human(self):
        self.assertEqual(self.command("start").status_code, 200)
        self.camera.refresh_from_db()
        self.assertEqual(self.camera.desired, "running")
        with (
            TemporaryDirectory() as directory,
            patch("operations.live_state.cache_dir", return_value=Path(directory)),
            patch("operations.live_worker.cache_dir", return_value=Path(directory)),
        ):
            reset_on_start()
        self.camera.refresh_from_db()
        self.assertEqual(self.camera.desired, "stopped")
        self.assertEqual(LiveSession.objects.count(), 2)
        self.assertFalse(LiveSession.objects.filter(ended_at=None).exists())

    def test_zone_requires_recent_probe_and_geometry_changes_blocked_running(self):
        data = dict(
            name="Nueva",
            vertices=[[0, 0], [25, 0], [25, 25]],
            visitor=True,
            enabled=True,
            limit=60,
            image_seq=1,
        )
        self.assertEqual(self.command("zone", **data).status_code, 400)
        self.camera.desired = "probe"
        self.camera.received_at = timezone.now()
        self.camera.image_seq = 1
        self.camera.save()
        self.assertEqual(self.command("zone", **data).status_code, 200)
        self.camera.desired = "running"
        self.camera.save()
        self.assertEqual(self.command("zone", **data).status_code, 400)

    def test_guard_limit_and_ack_do_not_release_space(self):
        self.client.force_login(self.guard)
        self.assertEqual(self.command("limit", zone=self.zone.pk, limit=120).status_code, 200)
        self.assertEqual(self.command("limit", zone=self.zone.pk, limit=0).status_code, 400)
        observe(self.session, self.boxes, self.now)
        observe(self.session, self.boxes, self.now + timedelta(seconds=2))
        check_expiries(self.session, self.now + timedelta(seconds=65))
        alert = LiveExpiry.objects.get()
        self.assertEqual(self.client.post(reverse("live_acknowledge", args=[alert.pk])).status_code, 302)
        self.assertIsNone(LiveStay.objects.get().ended_at)
        self.session.refresh_from_db()
        self.assertEqual(self.session.states[str(self.zone.pk)]["state"], "occupied")

    def test_publish_rejects_stale_generation_and_old_frame(self):
        self.camera.desired = "running"
        self.camera.save()
        with (
            TemporaryDirectory() as directory,
            patch("operations.live_state.cache_dir", return_value=Path(directory)),
            patch("operations.live_worker.cache_dir", return_value=Path(directory)),
        ):
            self.assertFalse(
                publish(self.camera, (1, (self.now - timedelta(seconds=4)).timestamp(), b"fixture"), [])
            )
            LiveCamera.objects.filter(pk=1).update(generation=99)
            self.assertFalse(publish(self.camera, (1, self.now.timestamp(), b"fixture"), []))
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_private_frame_authorization_freshness_and_no_cache(self):
        self.camera.desired = "probe"
        self.camera.image_seq = 3
        self.camera.received_at = timezone.now()
        self.camera.save()
        with (
            TemporaryDirectory() as directory,
            patch("operations.live_state.cache_dir", return_value=Path(directory)),
        ):
            (Path(directory) / "frame-0-3.jpg").write_bytes(b"fixture")
            response = self.client.get(reverse("live_frame", args=[0, 3]))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.content, b"fixture")
            self.assertIn("no-store", response["Cache-Control"])
            self.client.logout()
            self.assertEqual(self.client.get(reverse("live_frame", args=[0, 3])).status_code, 302)


class TransportTests(TestCase):
    def test_capture_split_jpegs_discards_backlog_and_closes_transport(self):
        from PIL import Image

        from operations.live_transport import capture

        output = BytesIO()
        Image.new("RGB", (32, 24), "navy").save(output, format="JPEG")
        jpeg = output.getvalue()
        response = MagicMock(status=200)
        response.getheader.return_value = "multipart/x-mixed-replace; boundary=frame"
        response.read1.side_effect = [
            b"--frame\r\n" + jpeg[:30],
            jpeg[30:] + b"\r\n--frame\r\n" + jpeg,
            KeyboardInterrupt(),
        ]
        transport = MagicMock()
        transport.getresponse.return_value = response
        channel = queue.Queue(maxsize=1)
        with (
            patch("operations.live_transport.http.client.HTTPConnection", return_value=transport),
            self.assertRaises(KeyboardInterrupt),
        ):
            capture("http://192.168.1.25/video", channel)
        sequence, _, data = channel.get_nowait()
        self.assertEqual(sequence, 2)
        self.assertEqual(data, jpeg)
        transport.close.assert_called_once()

    def test_redirect_does_not_follow_or_read_body(self):
        from operations.live_transport import capture

        response = MagicMock(status=302)
        transport = MagicMock()
        transport.getresponse.return_value = response
        with (
            patch("operations.live_transport.http.client.HTTPConnection", return_value=transport) as factory,
            patch("operations.live_transport.time.sleep", side_effect=KeyboardInterrupt),
            self.assertRaises(KeyboardInterrupt),
        ):
            capture("http://192.168.1.25/video", queue.Queue(maxsize=1))
        factory.assert_called_once()
        response.read1.assert_not_called()

    def test_allow_private_literal_only(self):
        for url in ["http://10.1.2.3/video", "http://172.16.2.3:8080/video", "http://192.168.0.2/video"]:
            self.assertEqual(validate_endpoint(url), url)
        for url in [
            "https://192.168.0.2/video",
            "http://localhost/video",
            "http://127.0.0.1/video",
            "http://169.254.1.2/video",
            "http://8.8.8.8/video",
            "http://192.168.1.2:0/video",
            "http://user:pass@192.168.1.2/video",
            "http://192.168.1.2/video?token=x",
            "http://[::1]/video",
            "http://192.168.1.2/video\r\nX:1",
            "http://172.32.1.1/video",
        ]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_endpoint(url)

    def test_invalid_and_oversized_jpeg_rejected(self):
        self.assertFalse(jpeg_valid(b"not-jpeg"))
        self.assertFalse(jpeg_valid(b"0" * (MAX_JPEG + 1)))
