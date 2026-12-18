import json
from pathlib import Path
from tempfile import TemporaryDirectory
from time import time

from django.test import TestCase, override_settings

from accounts.models import User
from operations.browser_inference import BrowserQueue
from operations.models import MonitorCamera
from operations.monitor_channels import publish_frame


@override_settings(
    LIVE_INFERENCE="browser",
    SECURE_SSL_REDIRECT=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class BrowserQueueTests(TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        cache = override_settings(LIVE_CACHE_ROOT=Path(directory.name))
        cache.enable()
        self.addCleanup(cache.disable)
        self.queue = BrowserQueue()
        self.user = User.objects.create_user("browser.guard", role="guard")

    def send(self, tab="a", **kwargs):
        return self.client.post(
            "/motor/turno/", dict(tab=tab * 32, ready=True, **kwargs), content_type="application/json"
        )

    def test_private_resources(self):
        self.assertEqual(self.send().status_code, 302)
        self.assertEqual(self.client.get("/motor/yolo26s.onnx").status_code, 302)
        self.client.force_login(self.user)
        self.assertEqual(self.client.get("/motor/settings.py").status_code, 404)
        with override_settings(LIVE_INFERENCE="remote"):
            self.assertEqual(self.send().status_code, 404)
            self.assertEqual(self.client.get("/motor/detector.mjs").status_code, 404)

    def test_only_engine_tab_reuses_exact_jpeg(self):
        self.client.force_login(self.user)
        channel = MonitorCamera.objects.create(slot=2, active=True, revision=1)
        packet = (1, time(), b"jpeg" * 14500)
        self.queue.submit(packet)
        delivery = self.send(mosaic=True)
        publish_frame(channel, packet, [])

        def read(tab):
            result = self.client.get(
                "/monitoreo/vivo/canal/2/imagen/?analysis=1&stream=once", HTTP_X_MOSAIC_TAB=tab
            )
            line, body = result.content.split(b"\n", 1)
            _, status, headers, size = json.loads(line)
            self.assertEqual(status, 200)
            self.assertEqual(size, len(body))
            return headers, body

        headers, body = read("a" * 32)
        self.assertEqual(headers["X-Mosaic-Frame"], delivery["X-Mosaic-Frame"])
        self.assertEqual(body, b"[]")
        for other in ("", "b" * 32):
            self.assertEqual(read(other)[1], b"[]" + packet[2])
        publish_frame(channel, (2, time(), b"different"), [])
        self.assertEqual(read("a" * 32)[1], b"[]different")
        self.send(release=True)
        publish_frame(channel, packet, [])
        self.assertEqual(read("a" * 32)[1], b"[]" + packet[2])

    def test_single_owner_and_relay(self):
        self.client.force_login(self.user)
        self.assertEqual(self.send().status_code, 204)
        self.queue.submit((1, time(), b"jpeg"))
        res = self.send()
        self.assertEqual(res.content, b"jpeg")
        self.assertEqual(self.send("b").status_code, 409)
        self.send(sequence=1, boxes=[], ticket="invalid")
        self.assertEqual(self.queue.poll(), (False, None))
        self.assertEqual(self.send(sequence=1, boxes=[{}], ticket=self.queue.token).status_code, 400)
        self.send(sequence=1, boxes=[], ticket=res["X-Frame-Ticket"])
        self.assertEqual(self.queue.poll(), (True, []))
        self.send(release=True)
        self.queue.submit((2, time(), b"new"))
        self.assertEqual(self.send("b").content, b"new")
        self.queue.captured = time() - 5
        self.assertEqual(self.queue.poll(), (True, None))
