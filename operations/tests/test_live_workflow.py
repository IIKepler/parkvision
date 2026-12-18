import json
from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from operations.live_state import payload, zone_snapshot
from operations.live_worker import publish
from operations.models import (
    AuditEvent,
    LiveCamera,
    LiveEvent,
    LiveExpiry,
    LiveParkingZone,
    LiveSession,
    LiveStay,
)


@override_settings(
    SECURE_SSL_REDIRECT=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class LiveWorkflowTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("workflow.admin", role="admin")
        self.guard = User.objects.create_user("workflow.guard", role="guard")
        self.camera = LiveCamera.objects.create(endpoint="http://192.168.1.3:8080/video")
        self.client.force_login(self.admin)

    def control(self, **data):
        self.camera.refresh_from_db()
        return self.client.post(
            reverse("live_control"),
            json.dumps(dict(revision=self.camera.revision, generation=self.camera.generation, **data)),
            content_type="application/json",
        )

    def test_vertical_requires_admin_stopped_camera_and_recalibration(self):
        fields = dict(action="configure", name="Entrada", endpoint=self.camera.endpoint, enabled=True)
        self.client.force_login(self.guard)
        self.assertEqual(self.control(**fields, vertical=True).status_code, 403)
        self.client.force_login(self.admin)
        self.assertEqual(self.control(**fields, vertical="false").status_code, 400)
        self.assertEqual(self.control(**fields, vertical=True).status_code, 200)
        self.camera.refresh_from_db()
        self.assertTrue(self.camera.vertical)
        LiveParkingZone.objects.create(camera=self.camera, name="A", vertices=[[0, 0], [0, 30], [30, 30]])
        self.assertEqual(self.control(**fields, vertical=False).status_code, 400)
        self.camera.refresh_from_db()
        self.assertTrue(self.camera.vertical)

    def test_start_without_zones_and_ephemeral_person_vehicle_zero_and_stale(self):
        self.client.force_login(self.guard)
        self.assertEqual(self.control(action="start").status_code, 200)
        self.camera.refresh_from_db()
        with TemporaryDirectory() as directory, override_settings(LIVE_CACHE_ROOT=Path(directory)):
            now = timezone.now()
            boxes = [
                dict(kind="person", label="Persona", xyxy=[0.1, 0.1, 0.4, 0.9], confidence=0.9),
                dict(kind="car", label="Auto", xyxy=[0.5, 0.5, 0.9, 0.9], confidence=0.9),
            ]
            self.assertTrue(publish(self.camera, (1, now.timestamp(), b"synthetic"), boxes))
            self.camera.refresh_from_db()
            self.assertEqual(payload(self.camera)["boxes"], boxes)
            self.assertEqual(payload(self.camera, now + timedelta(seconds=4))["boxes"], None)
            self.assertTrue(publish(self.camera, (2, timezone.now().timestamp(), b"synthetic"), []))
            self.camera.refresh_from_db()
            self.assertEqual(payload(self.camera)["boxes"], [])
            self.assertFalse(LiveExpiry.objects.exists())
            self.assertFalse(LiveEvent.objects.filter(zone_key__isnull=False).exists())

    def test_delete_requires_confirmation_and_preserves_other_zone_history(self):
        zones = [
            LiveParkingZone.objects.create(camera=self.camera, name=n, vertices=[[1, 1], [10, 1], [10, 10]])
            for n in ("A", "B")
        ]
        session = LiveSession.objects.create(
            camera=self.camera,
            generation=0,
            created_by=self.admin,
            zones=zone_snapshot(self.camera),
            states={str(z.pk): {"state": "occupied"} for z in zones},
        )
        for zone in zones:
            stay = LiveStay.objects.create(
                session=session,
                zone=zone,
                zone_name=zone.name,
                started_at=timezone.now(),
                last_observed_at=timezone.now(),
            )
            LiveExpiry.objects.create(stay=stay, reason="Prueba")
            LiveEvent.objects.create(session=session, zone_key=zone.pk, kind="occupied", reason="Prueba")
        self.assertEqual(self.control(action="delete_zone", zone=zones[0].pk).status_code, 400)
        self.client.force_login(self.guard)
        self.assertEqual(
            self.control(action="delete_zone", zone=zones[0].pk, confirmed=True).status_code, 403
        )
        self.client.force_login(self.admin)
        self.camera.desired = "running"
        self.camera.save()
        self.assertEqual(
            self.control(action="delete_zone", zone=zones[0].pk, confirmed=True).status_code, 400
        )
        self.camera.desired = "stopped"
        self.camera.save()
        self.assertEqual(
            self.control(action="delete_zone", zone=zones[0].pk, confirmed=True).status_code, 200
        )
        self.assertFalse(LiveParkingZone.objects.filter(pk=zones[0].pk).exists())
        self.assertEqual(LiveStay.objects.count(), 1)
        self.assertEqual(LiveExpiry.objects.count(), 1)
        self.assertEqual(LiveEvent.objects.count(), 1)
        session.refresh_from_db()
        self.assertEqual([z["id"] for z in session.zones], [zones[1].pk])
        self.assertEqual(list(session.states), [str(zones[1].pk)])
        self.assertTrue(AuditEvent.objects.filter(action="zone_deleted").exists())
        self.assertEqual(LiveCamera.objects.get().endpoint, "http://192.168.1.3:8080/video")
