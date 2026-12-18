import json
import tempfile
import time
from pathlib import Path

from django.test import TransactionTestCase, override_settings
from django.urls import reverse

from accounts.models import User
from operations.models import Installation, LiveCamera, MonitorCamera
from operations.monitor_channels import publish_frame


def unpack(chunk):
    line, payload = chunk.split(b"\n", 1)
    _, status, headers, length = json.loads(line)
    assert length == len(payload)
    return status, headers, payload


@override_settings(SECURE_SSL_REDIRECT=False)
class StreamTests(TransactionTestCase):
    def setUp(self):
        Installation.objects.get_or_create(pk=1)
        self.guard = User.objects.create_user("stream.guard", role="guard")
        self.url = reverse("live_state") + "?with_frame=1&stream=1"
        self.channel = reverse("monitor_channel_frame", args=[2]) + "?analysis=1&stream=1"

    def test_permissions(self):
        for url in (self.url, self.channel):
            self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.guard)
        self.assertEqual(self.client.post(self.url).status_code, 405)

    async def test_asgi_private_stream_filters_disabled_camera(self):
        await LiveCamera.objects.acreate(is_enabled=False, endpoint="http://192.168.1.20:8080/video")
        await self.async_client.aforce_login(self.guard)
        response = await self.async_client.get(self.url)
        self.assertTrue(response.is_async)
        self.assertIn("no-store", response["Cache-Control"])
        chunks = response.streaming_content
        status, _, data = unpack(await anext(chunks))
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(data), {"camera": None, "frame": None})
        await chunks.aclose()

    def test_latest_capture_advances_and_results_can_update_without_a_jpeg(self):
        self.client.force_login(self.guard)
        camera = MonitorCamera.objects.create(slot=2, active=True, revision=1)
        url = self.channel + "&latest=1"
        with tempfile.TemporaryDirectory() as directory, override_settings(LIVE_CACHE_ROOT=Path(directory)):
            now = time.time()
            publish_frame(camera, (1, now - 0.2, b"analyzed"), boxes=[])
            publish_frame(camera, (2, now - 0.1, b"latest"))
            response = self.client.get(url)
            chunks = iter(response.streaming_content)
            self.addCleanup(response.close)
            status, headers, data = unpack(next(chunks))
            size = int(headers["X-Observation-Bytes"])
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(data[:size])["captured"], now - 0.2)
            self.assertEqual(data[size:], b"latest")
            publish_frame(camera, (2, now - 0.1, b"latest"), boxes=[])
            _, headers, data = unpack(next(chunks))
            self.assertEqual(headers["X-Video-Unchanged"], "1")
            self.assertEqual(json.loads(data)["captured"], now - 0.1)
            publish_frame(camera, (3, now, b"newest"))
            _, headers, data = unpack(next(chunks))
            self.assertNotIn("X-Video-Unchanged", headers)
            self.assertEqual(data[int(headers["X-Observation-Bytes"]) :], b"newest")
            response.close()

    def test_binary_payload_metadata_and_stop(self):
        self.client.force_login(self.guard)
        camera = MonitorCamera.objects.create(slot=2, active=True, revision=1)
        with tempfile.TemporaryDirectory() as directory, override_settings(LIVE_CACHE_ROOT=Path(directory)):
            publish_frame(camera, (1, time.time(), b"jpeg\n\x00"), boxes=[])
            single = self.client.get(self.channel.replace("stream=1", "stream=once"))
            self.assertEqual(unpack(single.content)[2], b"[]jpeg\n\x00")
            response = self.client.get(self.channel)
            chunks = iter(response.streaming_content)
            self.addCleanup(response.close)
            status, headers, data = unpack(next(chunks))
            self.assertEqual(status, 200)
            self.assertEqual(headers["X-Detection-Bytes"], "2")
            self.assertEqual(data, b"[]jpeg\n\x00")
            camera.active = False
            camera.revision += 1
            camera.save()
            status, headers, data = unpack(next(chunks))
            self.assertEqual(status, 204)
            self.assertEqual(headers["X-Camera-State"], "stopped")
            self.assertEqual(data, b"")
