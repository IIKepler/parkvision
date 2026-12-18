import base64
import os
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from operations.live_transport import MAX_JPEG
from operations.live_worker import publish, publish_preview
from operations.models import LiveCamera, LiveSession


@override_settings(SECURE_SSL_REDIRECT=False)
class LiveUpdateTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("update.admin", role="admin")
        self.guard = User.objects.create_user("update.guard", role="guard")
        self.camera = LiveCamera.objects.create(endpoint="http://192.168.1.20:8080/video", desired="running")
        LiveSession.objects.create(camera=self.camera, generation=0, created_by=self.admin, zones=[])
        self.client.force_login(self.admin)
        self.url = reverse("live_state")

    def test_bundle_matches_analysis_and_omits_already_displayed_jpeg(self):
        with TemporaryDirectory() as directory, override_settings(LIVE_CACHE_ROOT=Path(directory)):
            boxes = [dict(kind="person", label="Persona", xyxy=[0.1, 0.1, 0.3, 0.8])]
            self.assertTrue(publish(self.camera, (4, timezone.now().timestamp(), b"synthetic"), boxes))
            self.assertTrue(publish_preview(self.camera, (7, timezone.now().timestamp(), b"newer-transport")))
            response = self.client.get(self.url, {"with_frame": "1"})
            data = response.json()
            self.assertEqual(data["frame"]["key"], "analysis:0/4")
            self.assertEqual(data["camera"]["boxes"], boxes)
            self.assertEqual(base64.b64decode(data["frame"]["jpeg"]), b"synthetic")
            latest = self.client.get(self.url, {"with_frame": "1", "latest": "1"}).json()
            self.assertEqual(latest["frame"]["key"], "preview:0/7")
            self.assertEqual(base64.b64decode(latest["frame"]["jpeg"]), b"newer-transport")
            self.assertEqual(latest["camera"]["boxes"], boxes)
            self.assertIn("no-store", response["Cache-Control"])
            self.assertIsNone(
                self.client.get(self.url, {"with_frame": "1", "after": "analysis:0/4"}).json()["frame"]
            )
            self.assertNotIn("frame", self.client.get(self.url).json())

    def test_preview_during_preparation_and_zero_analysis_remains_observed(self):
        with TemporaryDirectory() as directory, override_settings(LIVE_CACHE_ROOT=Path(directory)):
            self.assertTrue(publish_preview(self.camera, (3, timezone.now().timestamp(), b"preview")))
            data = self.client.get(self.url, {"with_frame": "1"}).json()
            self.assertEqual(data["frame"]["key"], "preview:0/3")
            self.assertFalse(data["camera"]["observed"])
            self.assertTrue(publish(self.camera, (4, timezone.now().timestamp(), b"empty-analysis"), []))
            data = self.client.get(self.url, {"with_frame": "1"}).json()
            self.assertEqual(data["frame"]["key"], "analysis:0/4")
            self.assertTrue(data["camera"]["observed"])
            self.assertEqual(data["camera"]["boxes"], [])

    def test_missing_expired_or_oversized_frame_is_not_included(self):
        with TemporaryDirectory() as directory, override_settings(LIVE_CACHE_ROOT=Path(directory)):
            self.assertTrue(publish(self.camera, (1, timezone.now().timestamp(), b"frame"), []))
            path = Path(directory) / "frame-0-1.jpg"
            old = (timezone.now() - timedelta(seconds=4)).timestamp()
            os.utime(path, (old, old))
            self.assertIsNone(self.client.get(self.url, {"with_frame": "1"}).json()["frame"])
            path.write_bytes(b"x" * (MAX_JPEG + 1))
            self.assertIsNone(self.client.get(self.url, {"with_frame": "1"}).json()["frame"])
            path.write_bytes(b"")
            self.assertIsNone(self.client.get(self.url, {"with_frame": "1"}).json()["frame"])
            path.unlink()
            self.assertIsNone(self.client.get(self.url, {"with_frame": "1"}).json()["frame"])

    def test_private_frame_visibility_methods_and_disabled_camera(self):
        with TemporaryDirectory() as directory, override_settings(LIVE_CACHE_ROOT=Path(directory)):
            self.assertTrue(publish(self.camera, (1, timezone.now().timestamp(), b"private-frame"), []))
            self.client.force_login(self.guard)
            self.assertIsNotNone(self.client.get(self.url, {"with_frame": "1"}).json()["frame"])
            self.camera.is_enabled = False
            self.camera.save()
            self.assertEqual(
                self.client.get(self.url, {"with_frame": "1"}).json(), {"camera": None, "frame": None}
            )
            self.assertEqual(self.client.post(self.url, {"with_frame": "1"}).status_code, 405)
            self.client.logout()
            self.assertEqual(self.client.get(self.url, {"with_frame": "1"}).status_code, 302)
