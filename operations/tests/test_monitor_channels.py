import json
import tempfile
import time
from pathlib import Path

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from operations.live_state import image_path
from operations.models import LiveCamera, MonitorCamera
from operations.monitor_channels import publish_frame


@override_settings(
    SECURE_SSL_REDIRECT=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class MonitorChannelTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("monitor.admin", role="admin")
        self.guard = User.objects.create_user("monitor.guard", role="guard")
        self.client.force_login(self.admin)

    def control(self, slot, revision=0, action="start", **fields):
        return self.client.post(
            reverse("monitor_channel_control", args=[slot]), dict(action=action, revision=revision, **fields)
        )

    def frame(self, slot):
        return self.client.get(reverse("monitor_channel_frame", args=[slot]))

    def test_vertical_is_independent_and_admin_only(self):
        endpoint = "http://10.0.0.2:8080/video"
        self.assertEqual(self.control(2, endpoint=endpoint, vertical="1").status_code, 200)
        self.assertTrue(MonitorCamera.objects.get(slot=2).vertical)
        self.assertEqual(self.control(2, 1, vertical="0").status_code, 400)
        self.client.force_login(self.guard)
        self.assertEqual(self.control(2, 1, vertical="0").status_code, 403)
        self.assertEqual(self.control(2, 1, "stop").status_code, 200)
        self.assertEqual(self.control(2, 2).status_code, 200)
        self.assertTrue(MonitorCamera.objects.get(slot=2).vertical)
        self.assertFalse(MonitorCamera(slot=3).vertical)

    def test_portrait_preserves_upright_bytes_and_rotates_landscape_clockwise(self):
        from io import BytesIO

        from PIL import Image

        from operations.live_transport import portrait_jpeg

        image = Image.new("RGB", (120, 60), "black")
        image.paste("white", (0, 0, 60, 60))
        buf = BytesIO()
        image.save(buf, "JPEG")
        rotated = portrait_jpeg(buf.getvalue())
        self.assertEqual(portrait_jpeg(rotated), rotated)
        with Image.open(BytesIO(rotated)) as frame:
            self.assertEqual(frame.size, (60, 120))
            self.assertGreater(frame.getpixel((30, 20))[0], 240)
            self.assertLess(frame.getpixel((30, 100))[0], 15)

    def test_configure_three_and_stop_one(self):
        primary = LiveCamera.objects.create(endpoint="http://10.0.0.1:8080/video", desired="running")
        for slot in (2, 3):
            self.assertEqual(self.control(slot, endpoint=f"10.0.0.{slot}").status_code, 200)
        with tempfile.TemporaryDirectory() as tmp, override_settings(LIVE_CACHE_ROOT=Path(tmp)):
            for camera in MonitorCamera.objects.all():
                self.assertEqual(camera.endpoint, f"http://10.0.0.{camera.slot}:8080/video")
                publish_frame(camera, (1, time.time(), bytes([camera.slot])))
            self.assertEqual(self.frame(2).content, bytes([2]))
            self.assertEqual(self.frame(3).content, bytes([3]))
            self.assertEqual(self.control(2, 1, "stop").status_code, 200)
            self.assertEqual(self.frame(2).status_code, 204)
            self.assertEqual(self.frame(3).content, bytes([3]))
            self.assertEqual(self.control(2, 2).status_code, 200)
            self.assertEqual(self.frame(2).status_code, 204)  # Old revision.
            camera = MonitorCamera.objects.get(pk=2)
            publish_frame(camera, (2, time.time() - 5, b"expired"))
            self.assertEqual(self.frame(2).status_code, 204)
            primary.refresh_from_db()
            self.assertEqual(primary.desired, "running")

    def test_dashboard_uses_best_current_view_only_for_admin(self):
        now = timezone.now()
        primary = LiveCamera.objects.create(
            name="Principal", desired="running", received_at=now, result_at=now, image_seq=1, result_seq=1
        )
        second, third = [MonitorCamera.objects.create(slot=slot, active=True, revision=1) for slot in (2, 3)]

        def count():
            return self.client.get(reverse("monitor_metrics")).json()["live"]["visible_vehicles"]

        def publish(camera, kinds, age=0):
            boxes = [{"kind": kind} for kind in kinds.split()]
            publish_frame(camera, (1, time.time() - age, b"frame"), boxes)

        with tempfile.TemporaryDirectory() as tmp, override_settings(LIVE_CACHE_ROOT=Path(tmp)):
            self.assertIsNone(count())
            path = image_path(primary.generation, 1).with_suffix(".json")
            path.write_text(
                json.dumps(
                    dict(
                        generation=primary.generation,
                        sequence=1,
                        captured_at=now.timestamp(),
                        boxes=[{"kind": "car"}] * 3 + [{"kind": "person"}],
                    )
                ),
                encoding="utf8",
            )
            self.assertEqual(count(), 3)
            publish(second, "bus car truck person")
            publish(third, "motorcycle car car")
            self.assertEqual(count(), 3)
            primary.desired = "stopped"
            primary.save()
            publish(third, "car")
            self.assertEqual(count(), 3)
            publish(second, "car car car", age=5)
            self.assertEqual(count(), 1)
            publish(second, "truck truck")
            second.revision += 1
            second.save()
            publish(third, "person")
            self.assertEqual(count(), 0)
            publish(third, "")
            self.assertEqual(count(), 0)
            third.active = False
            third.save()
            self.assertIsNone(count())
            self.client.force_login(self.guard)
            self.assertNotIn("visible_vehicles", self.client.get(reverse("monitor_metrics")).json()["live"])

    def test_dashboard_lists_channels_without_exposing_endpoints(self):
        second = MonitorCamera.objects.create(slot=2, active=True, endpoint="http://10.0.0.2:8080/video")
        MonitorCamera.objects.create(slot=3, active=False, endpoint="http://10.0.0.3:8080/video")
        with tempfile.TemporaryDirectory() as tmp, override_settings(LIVE_CACHE_ROOT=Path(tmp)):
            publish_frame(second, (1, time.time(), b"frame"))
            self.client.force_login(self.guard)
            live = self.client.get(reverse("monitor_metrics")).json()["live"]
            self.assertIsNone(live["camera"])
            self.assertEqual(
                live["channels"],
                [
                    {"slot": 2, "name": "Cámara 2", "status": "En vivo · sin análisis reciente"},
                    {"slot": 3, "name": "Cámara 3", "status": "Desconectada"},
                ],
            )
            self.assertNotIn("visible_vehicles", live)
            publish_frame(second, (1, time.time(), b"frame"), [])
            self.assertEqual(
                self.client.get(reverse("monitor_metrics")).json()["live"]["channels"][0]["status"],
                "En vivo · con análisis",
            )

    def test_validation_permissions_and_conflicts(self):
        self.assertEqual(self.control(2, endpoint="https://example.org/video").status_code, 400)
        self.assertEqual(self.control(5, endpoint="10.0.0.5").status_code, 404)
        self.assertEqual(self.control(2, endpoint="10.0.0.2:8081").status_code, 200)
        self.assertEqual(self.control(2, 0, "stop").status_code, 409)
        self.assertContains(self.client.get(reverse("live_monitor")), 'class="live-camera-card"', count=1)
        self.client.force_login(self.guard)
        self.assertNotContains(self.client.get(reverse("live_monitor")), "10.0.0.2")
        self.assertEqual(self.control(2, 1, endpoint="10.0.0.4").status_code, 403)
        self.assertEqual(self.control(2, 1, "stop").status_code, 200)
        self.client.logout()
        self.assertEqual(self.frame(2).status_code, 302)

    def test_analyzed_bundle_matches_source_and_falls_back_to_fresh_preview(self):
        with tempfile.TemporaryDirectory() as tmp, override_settings(LIVE_CACHE_ROOT=Path(tmp)):
            for slot in (2, 3, 4):
                self.control(slot, endpoint=f"10.0.0.{slot}")
                camera = MonitorCamera.objects.get(slot=slot)
                url = reverse("monitor_channel_frame", args=[slot]) + "?analysis=1"
                boxes = [{"label": f"channel-{slot}", "xyxy": [0, 0, 1, 1]}]
                analyzed = (1, time.time(), f"analyzed-{slot}".encode())
                publish_frame(camera, analyzed, boxes)
                publish_frame(camera, (2, time.time(), b"latest"))
                response = self.client.get(url)
                size = int(response["X-Detection-Bytes"])
                self.assertEqual(json.loads(response.content[:size]), boxes)
                self.assertEqual(response.content[size:], analyzed[2])
                self.assertEqual(self.frame(slot).content, b"latest")
                publish_frame(camera, (3, time.time() - 5, b"stale"), [])
                self.assertEqual(self.client.get(url).content, b"latest")
                publish_frame(camera, analyzed, boxes)
                self.control(slot, camera.revision, "stop")
                self.control(slot, camera.revision + 1)
                self.assertEqual(self.client.get(url).status_code, 204)
                camera.refresh_from_db()
                publish_frame(camera, analyzed, boxes)
                publish_frame(camera, (0, time.time(), None))
                self.assertEqual(self.client.get(url).status_code, 204)

    def test_add_only_requested_cards_and_preserve_existing_connections(self):
        url = reverse("live_monitor")
        self.assertNotContains(self.client.get(url), 'class="live-camera-card"')
        for slot in range(1, 5):
            data = {"slot": slot, "endpoint": f"10.0.0.{slot}"}
            self.assertRedirects(self.client.post(url, data), url)
            self.assertEqual(self.client.post(url, data).status_code, 409)
            page = self.client.get(url)
            self.assertContains(page, 'class="live-camera-card"', count=slot)
            self.assertContains(page, "Añadir cámara", count=int(slot < 4))
            if slot == 1:
                LiveCamera.objects.update(desired="running")
                self.assertContains(
                    self.client.post(url, {"slot": 2, "endpoint": "10.0.0.1"}),
                    "ya está configurada",
                    status_code=400,
                )
            if slot == 2:
                MonitorCamera.objects.filter(pk=2).update(active=True)
        self.assertTrue(MonitorCamera.objects.get(pk=2).active)
        self.assertEqual(LiveCamera.objects.get().desired, "running")
        self.assertEqual(self.client.post(url, {"slot": 5, "endpoint": "10.0.0.5"}).status_code, 409)
        self.client.force_login(self.guard)
        self.assertNotContains(self.client.get(url), "Añadir cámara")
        self.assertEqual(self.client.post(url, {"slot": 4, "endpoint": "10.0.0.6"}).status_code, 403)
