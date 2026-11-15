import tempfile
from pathlib import Path
from unittest.mock import patch

from asgiref.sync import async_to_sync
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse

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

MP4_HEADER = b"\x00\x00\x00\x18ftypisom\x00\x00\x00\x00isommp42"
PAYLOAD = MP4_HEADER + b"fixture-container-only" * 10


async def body(response):
    return b"".join([chunk async for chunk in response.streaming_content])


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class VideoTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("video.admin", role=User.Role.ADMIN)
        cls.guard = User.objects.create_user("video.guard", role=User.Role.GUARD)

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.media = override_settings(MEDIA_ROOT=self.directory.name)
        self.media.enable()
        self.addCleanup(self.media.disable)
        self.client.force_login(self.admin)

    def upload(self, filename="entrada.mp4", content=PAYLOAD):
        return self.client.post(
            reverse("camera_create"),
            {
                "name": "Acceso norte",
                "location": "Entrada",
                "is_enabled": "on",
                "video": SimpleUploadedFile(filename, content, content_type="video/mp4"),
            },
        )

    def source(self):
        self.assertEqual(self.upload().status_code, 302)
        return VideoSource.objects.get()

    def test_multiple_uploads_persist_files_and_audit(self):
        for _ in range(2):
            self.assertRedirects(self.upload(), reverse("camera_list"))
        sources = list(VideoSource.objects.all())
        self.assertEqual(len(sources), 2)
        self.assertNotEqual(sources[0].video.name, sources[1].video.name)
        for source in sources:
            self.assertEqual(Path(source.video.path).read_bytes(), PAYLOAD)
            self.assertEqual(source.size, len(PAYLOAD))
        self.assertEqual(AuditEvent.objects.filter(action="video_created").count(), 2)
        self.assertContains(self.client.get(reverse("audit_history")), "Acceso norte")
        monitoring = self.client.get(reverse("monitoring"))
        self.assertContains(monitoring, "<video", count=2)
        for source in VideoSource.objects.all():
            self.assertContains(monitoring, f'data-source-id="{source.pk}"')

    def test_invalid_extension_header_empty_and_size_are_rejected(self):
        for filename, data in [("video.exe", PAYLOAD), ("video.mp4", b"not-mp4"), ("video.mp4", b"")]:
            self.assertEqual(self.upload(filename, data).status_code, 200)
        with override_settings(VIDEO_MAX_UPLOAD_BYTES=12):
            self.assertContains(self.upload(), "supera el límite")
        self.assertEqual(VideoSource.objects.count(), 0)
        self.assertFalse(list(Path(self.directory.name).rglob("*.mp4")))

    def test_upload_failure_removes_orphan_file(self):
        with patch("operations.video.AuditEvent.objects.create", side_effect=RuntimeError("test rollback")):
            with self.assertRaises(RuntimeError):
                self.upload()
        self.assertEqual(VideoSource.objects.count(), 0)
        self.assertFalse(list(Path(self.directory.name).rglob("*.mp4")))

    def test_guard_reads_but_cannot_mutate_and_anonymous_cannot_stream(self):
        source = self.source()
        self.client.force_login(self.guard)
        for route, args in [
            ("camera_create", []),
            ("camera_edit", [source.pk]),
            ("camera_delete", [source.pk]),
        ]:
            for method in ["get", "post"]:
                self.assertEqual(getattr(self.client, method)(reverse(route, args=args)).status_code, 403)
        self.assertEqual(self.client.get(reverse("camera_list")).status_code, 200)
        url = reverse("camera_stream", args=[source.pk])
        self.assertEqual(self.client.head(url).status_code, 200)
        source.is_enabled = False
        source.save()
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.logout()
        for route in [url, reverse("monitoring"), reverse("camera_list"), reverse("camera_create")]:
            self.assertEqual(self.client.get(route).status_code, 302)

    def test_stream_ranges_full_head_and_invalid_requests(self):
        source = self.source()
        url = reverse("camera_stream", args=[source.pk])
        for header, start, end in [
            ("bytes=0-11", 0, 11),
            ("bytes=24-", 24, len(PAYLOAD) - 1),
            ("bytes=-10", len(PAYLOAD) - 10, len(PAYLOAD) - 1),
            ("bytes=2-9999", 2, len(PAYLOAD) - 1),
        ]:
            response = self.client.get(url, HTTP_RANGE=header)
            self.assertEqual(response.status_code, 206)
            self.assertEqual(response["Content-Range"], f"bytes {start}-{end}/{len(PAYLOAD)}")
            self.assertEqual(async_to_sync(body)(response), PAYLOAD[start : end + 1])
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(async_to_sync(body)(response), PAYLOAD)
        self.assertIn("no-store", response["Cache-Control"])
        self.assertEqual(response["Content-Type"], "video/mp4")
        response = self.client.head(url)
        self.assertEqual(response.content, b"")
        self.assertEqual(int(response["Content-Length"]), len(PAYLOAD))
        for header in ["bytes=9999-", "bytes=5-2", "bytes=-0", "bytes=-", "bytes=0-1,5-8", "bad"]:
            response = self.client.get(url, HTTP_RANGE=header)
            self.assertEqual(response.status_code, 416)
            self.assertEqual(response["Content-Range"], f"bytes */{len(PAYLOAD)}")
        response = self.client.get(url, HTTP_RANGE="bytes=0-1", HTTP_IF_RANGE='"old"')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(async_to_sync(body)(response), PAYLOAD)
        self.assertEqual(self.client.post(url).status_code, 405)
        Path(source.video.path).unlink()
        self.assertEqual(self.client.get(url).status_code, 404)

    def test_edit_disable_delete_and_csrf(self):
        source = self.source()
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.admin)
        for route, args in [
            ("camera_create", []),
            ("camera_edit", [source.pk]),
            ("camera_delete", [source.pk]),
        ]:
            self.assertEqual(csrf.post(reverse(route, args=args)).status_code, 403)
        response = self.client.post(
            reverse("camera_edit", args=[source.pk]),
            {
                "name": "Acceso sur",
                "location": "Salida",
            },
        )
        self.assertRedirects(response, reverse("camera_list"))
        source.refresh_from_db()
        self.assertFalse(source.is_enabled)
        self.assertEqual(source.name, "Acceso sur")
        response = self.client.get(reverse("monitoring"), follow=True)
        self.assertRedirects(response, reverse("live_monitor"))
        self.assertNotContains(response, "<video")
        self.assertTrue(AuditEvent.objects.filter(action="video_updated").exists())
        url = reverse("camera_delete", args=[source.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertTrue(VideoSource.objects.filter(pk=source.pk).exists())
        with self.captureOnCommitCallbacks(execute=True):
            self.assertRedirects(self.client.post(url, {"confirm_delete": "yes"}), reverse("camera_list"))
        self.assertFalse(Path(source.video.path).exists())
        self.assertFalse(VideoSource.objects.exists())
        self.assertTrue(AuditEvent.objects.filter(action="video_deleted").exists())

    def test_delete_requires_confirmation_and_cancel_preserves_data(self):
        source = self.source()
        url = reverse("camera_delete", args=[source.pk])
        response = self.client.get(url)
        self.assertContains(response, "¿De verdad quieres eliminar")
        self.assertContains(response, "Esta acción es permanente")
        self.assertContains(response, 'name="confirm_delete"')
        self.assertContains(response, reverse("camera_list"))
        for data in [{}, {"confirm_delete": "no"}]:
            self.assertContains(self.client.post(url, data), "Debes confirmar")
        self.assertTrue(VideoSource.objects.filter(pk=source.pk).exists())
        self.assertTrue(Path(source.video.path).exists())
        self.assertFalse(AuditEvent.objects.filter(action="video_deleted").exists())

    def test_confirmed_delete_removes_related_data_and_preserves_other_camera(self):
        source = self.source()
        self.upload()
        other = VideoSource.objects.exclude(pk=source.pk).get()
        zone = ParkingZone.objects.create(source=source, name="Zona A")
        analysis = VideoAnalysis.objects.create(source=source, status="running")
        DetectionFrame.objects.create(analysis=analysis, timestamp_ms=0, boxes=[])
        evaluation = ZoneEvaluation.objects.create(
            zone=zone,
            analysis=analysis,
            revision=1,
            zone_name=zone.name,
            bounds=zone.bounds,
            threshold_seconds=10,
            status="running",
        )
        PresenceAlert.objects.create(
            evaluation=evaluation,
            start_ms=0,
            end_ms=11000,
            state="confirmed",
            reviewed_by=self.admin,
            note="Revisada",
        )
        ProcessingAlert.objects.create(analysis=analysis, kind="stalled", reason="Sin resultados")
        with self.captureOnCommitCallbacks(execute=True):
            self.assertRedirects(
                self.client.post(reverse("camera_delete", args=[source.pk]), {"confirm_delete": "yes"}),
                reverse("camera_list"),
            )
        for model in [
            ParkingZone,
            VideoAnalysis,
            DetectionFrame,
            ZoneEvaluation,
            PresenceAlert,
            ProcessingAlert,
        ]:
            self.assertFalse(model.objects.exists())
        self.assertFalse(Path(source.video.path).exists())
        self.assertTrue(VideoSource.objects.filter(pk=other.pk).exists())
        self.assertTrue(Path(other.video.path).exists())
        self.assertTrue(
            AuditEvent.objects.filter(action="video_created", details__video_id=source.pk).exists()
        )
        self.assertTrue(
            AuditEvent.objects.filter(action="video_deleted", details__video_id=source.pk).exists()
        )
        self.assertEqual(self.client.get(reverse("camera_stream", args=[source.pk])).status_code, 404)

    def test_delete_failure_rolls_back_related_data_and_keeps_file(self):
        source = self.source()
        zone = ParkingZone.objects.create(source=source, name="Zona A")
        with patch("operations.video.AuditEvent.objects.create", side_effect=RuntimeError("rollback")):
            with self.assertRaises(RuntimeError):
                self.client.post(reverse("camera_delete", args=[source.pk]), {"confirm_delete": "yes"})
        self.assertTrue(VideoSource.objects.filter(pk=source.pk).exists())
        self.assertTrue(ParkingZone.objects.filter(pk=zone.pk).exists())
        self.assertTrue(Path(source.video.path).exists())
