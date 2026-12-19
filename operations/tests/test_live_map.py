import json
from datetime import timedelta

from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from operations.live_map import placements, validate_position
from operations.live_state import zone_snapshot
from operations.models import (
    Installation,
    LiveCamera,
    LiveMapPlacement,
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
class LiveMapTests(TestCase):
    def setUp(self):
        Installation.objects.get_or_create(pk=1, defaults={"name": "Prueba", "parking_name": "Prueba"})
        self.admin = User.objects.create_user("map.admin", role="admin")
        self.guard = User.objects.create_user("map.guard", role="guard")
        self.camera = LiveCamera.objects.create(
            endpoint="http://192.168.1.20:8080/video",
            desired="running",
            received_at=timezone.now(),
            result_at=timezone.now(),
            image_seq=1,
            result_seq=1,
        )
        self.zones = [
            LiveParkingZone.objects.create(
                camera=self.camera,
                name=f"A{i + 1:02}",
                vertices=[[10, 10], [20, 10], [20, 30], [10, 30]],
                is_visitor=(i == 1),
            )
            for i in range(3)
        ]
        self.session = LiveSession.objects.create(
            camera=self.camera,
            generation=0,
            created_by=self.admin,
            zones=zone_snapshot(self.camera),
            states={
                str(z.pk): {"state": s}
                for z, s in zip(self.zones, ["free", "occupied", "unknown"], strict=True)
            },
        )
        self.client.force_login(self.admin)
        self.data = dict(
            id=self.zones[0].pk,
            name="A01",
            visitor=False,
            revision=0,
            x=10,
            y=10,
            width=10,
            height=20,
            angle=0,
            accessible=False,
        )

    def save(self, **changes):
        return self.client.post(
            reverse("live_map_save"), json.dumps(dict(self.data, **changes)), content_type="application/json"
        )

    def test_map_uses_live_evidence_and_get_never_creates_positions(self):
        self.client.force_login(self.guard)
        data = self.client.get(reverse("live_map_state")).json()
        self.assertEqual([s["state"] for s in data["slots"]], ["free", "occupied", "unknown"])
        self.assertGreater(data["remaining_ms"], 0)
        self.assertFalse(LiveMapPlacement.objects.exists())
        self.camera.result_at = timezone.now() - timedelta(seconds=4)
        self.camera.save()
        data = self.client.get(reverse("live_map_state")).json()
        self.assertTrue(all(s["state"] == "unknown" for s in data["slots"]))
        self.assertFalse(data["observed"])

    @override_settings(MAQUETA_MAP=True)
    def test_maqueta_matches_unique_names_and_preserves_editable_layout(self):
        url = reverse("live_map_state")
        names = [f"A{i:02d}" for i in range(1, 8)] + [f"B{i:02d}" for i in range(1, 6)]
        slots = self.client.get(url).json()["slots"]
        self.assertEqual([slot["name"] for slot in slots], names)
        self.assertEqual([slot["state"] for slot in slots[:3]], ["free", "occupied", "unknown"])
        self.assertTrue(all(slot["state"] == "unknown" for slot in slots[3:]))
        self.assertEqual([slot["name"] for slot in slots if slot["visitor"]], ["A01"])
        self.assertEqual([slot["name"] for slot in slots if slot["accessible"]], ["A07", "B01"])
        self.assertEqual(
            self.client.get(reverse("monitor_metrics")).json()["live"]["occupancy"]["unknown"], 10
        )
        self.assertEqual(len(self.client.get(url, {"layout": "editable"}).json()["slots"]), 3)
        self.assertFalse(LiveMapPlacement.objects.exists())
        self.session.zones = [*self.session.zones, dict(self.session.zones[0], id=99)]
        self.session.save(update_fields=["zones"])
        self.assertEqual(self.client.get(url).json()["slots"][0]["state"], "unknown")
        self.camera.result_at = timezone.now() - timedelta(seconds=4)
        self.camera.save()
        self.client.force_login(self.guard)
        self.assertTrue(all(slot["state"] == "unknown" for slot in self.client.get(url).json()["slots"]))

    def test_adjustment_keeps_active_geometry_session_and_stay(self):
        now = timezone.now()
        stay = LiveStay.objects.create(
            session=self.session,
            zone=self.zones[0],
            zone_name="A01",
            started_at=now,
            last_observed_at=now,
            limit_seconds=7200,
        )
        before = list(LiveParkingZone.objects.values())
        self.assertEqual(self.save(accessible=True).status_code, 200)
        self.assertEqual(list(LiveParkingZone.objects.values()), before)
        stay.refresh_from_db()
        self.session.refresh_from_db()
        self.assertEqual(stay.started_at, now)
        self.assertEqual(stay.limit_seconds, 7200)
        self.assertIsNone(self.session.ended_at)
        self.assertTrue(LiveMapPlacement.objects.get(zone=self.zones[0]).accessible)
        self.assertEqual(self.save(x=20).status_code, 409)
        self.assertEqual(self.save(x=20, revision=1).status_code, 200)
        self.assertEqual(LiveMapPlacement.objects.get(zone=self.zones[0]).x, 20)
        self.assertEqual(self.client.get(reverse("live_map_state")).json()["slots"][0]["x"], 20)

    def test_guard_csrf_and_anonymous_permissions(self):
        self.client.force_login(self.guard)
        self.assertEqual(self.save().status_code, 403)
        self.client.logout()
        self.assertEqual(self.client.get(reverse("live_map_state")).status_code, 302)
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(
            client.post(
                reverse("live_map_save"), json.dumps(self.data), content_type="application/json"
            ).status_code,
            403,
        )

    def test_invalid_rotation_bounds_and_nonfinite_values_rejected(self):
        for changes in [
            dict(x=99),
            dict(angle=90, x=0),
            dict(width=0),
            dict(x=float("nan")),
            dict(y=True),
            dict(accessible="true"),
            dict(revision=True),
        ]:
            self.assertEqual(self.save(**changes).status_code, 400)
        self.assertFalse(LiveMapPlacement.objects.exists())
        self.assertEqual(self.save(visitor=True, accessible=True).status_code, 400)
        self.assertEqual(self.save(id=99999).status_code, 404)

    def test_default_layout_is_valid_for_multiple_sizes(self):
        base = zone_snapshot(self.camera)[0]
        for count in [1, 2, 10, 20, 30, 100]:
            slots = placements(self.camera, [dict(base, id=1000 + i) for i in range(count)])
            for slot in slots:
                validate_position(slot)
        self.assertFalse(LiveMapPlacement.objects.exists())

    def test_disabled_camera_and_zone_routes(self):
        self.assertRedirects(
            self.client.get(reverse("zone_create")),
            reverse("live_plazas"),
            fetch_redirect_response=False,
        )
        self.camera.is_enabled = False
        self.camera.save()
        self.client.force_login(self.guard)
        self.assertEqual(self.client.get(reverse("live_map_state")).json()["slots"], [])

    def test_monitor_embeds_map_and_only_admin_editor(self):
        for user in (self.admin, self.guard):
            self.client.force_login(user)
            response = self.client.get(reverse("live_monitor"))
            self.assertNotContains(response, "data-live-map")
            self.assertContains(self.client.get(reverse("dashboard")), "data-live-map")
            self.assertNotContains(response, 'href="/zonas/"')
            self.assertNotContains(response, 'aria-current="page">Cámaras')
            self.assertNotContains(response, "data-live-zone")
            self.assertEqual(
                self.client.get(reverse("live_plazas")).status_code, 200 if user.is_administrator else 403
            )

    def test_independent_space_can_be_created_and_edited_without_any_camera(self):
        self.session.delete()
        self.zones[0].camera.zones.all().delete()
        self.camera.delete()
        response = self.save(id=None, name="Visita norte", visitor=True)
        self.assertEqual(response.status_code, 200)
        identity = response.json()["id"]
        placement = LiveMapPlacement.objects.get()
        self.assertIsNone(placement.zone_id)
        self.assertTrue(placement.is_visitor)
        self.assertFalse(LiveCamera.objects.exists())
        data = self.client.get(reverse("live_map_state")).json()
        self.assertEqual([s["id"] for s in data["slots"]], [identity])
        self.assertEqual(data["slots"][0]["state"], "unknown")
        self.assertFalse(data["observed"])
        self.assertEqual(
            self.save(id=identity, revision=1, name="Accesible", accessible=True).status_code, 200
        )
        placement.refresh_from_db()
        self.assertEqual(placement.name, "Accesible")
        self.assertTrue(placement.accessible)
        self.assertEqual(placement.revision, 2)
        self.assertEqual(self.save(id=identity, revision=1, name="Obsoleto").status_code, 409)
        placement.refresh_from_db()
        self.assertEqual(placement.name, "Accesible")
        page = self.client.get(reverse("live_plazas"))
        self.assertContains(page, "data-map-form")
        self.assertNotContains(page, "data-live-monitor")
        self.assertNotContains(page, "Conectar cámara")

    def test_independent_space_never_inherits_camera_occupancy_and_get_never_writes(self):
        self.assertEqual(self.save(id=None, name="Independiente").status_code, 200)
        before = list(LiveMapPlacement.objects.values())
        data = self.client.get(reverse("live_map_state")).json()
        independent = next(s for s in data["slots"] if s["name"] == "Independiente")
        self.assertEqual(independent["state"], "unknown")
        self.assertEqual(list(LiveMapPlacement.objects.values()), before)
        self.camera.desired = "stopped"
        self.camera.save()
        data = self.client.get(reverse("live_map_state")).json()
        self.assertEqual(len(data["slots"]), 4)
        self.assertTrue(all(s["state"] == "unknown" for s in data["slots"]))

    def test_invalid_metadata_or_identifiers_do_not_create_or_change_space(self):
        for changes in [
            dict(name=" "),
            dict(name="x" * 101),
            dict(name=42),
            dict(visitor="false"),
            dict(id=True),
            dict(id="map-abc"),
            dict(revision=-1),
        ]:
            self.assertEqual(self.save(**changes).status_code, 400)
        self.assertEqual(self.save(id="map-999999").status_code, 404)
        self.assertFalse(LiveMapPlacement.objects.exists())

    def test_vertices_persist_without_camera_geometry_changes_and_old_requests_preserve_shape(self):
        vertices = [[0.15, 0], [1, 0.1], [0.85, 1], [0, 0.9]]
        before = list(LiveParkingZone.objects.values())
        self.assertEqual(self.save(vertices=vertices).status_code, 200)
        saved = LiveMapPlacement.objects.get()
        self.assertEqual(saved.vertices, vertices)
        self.assertEqual(self.client.get(reverse("live_map_state")).json()["slots"][0]["vertices"], vertices)
        self.assertEqual(self.save(revision=1, name="Otro nombre").status_code, 200)
        saved.refresh_from_db()
        self.assertEqual(saved.vertices, vertices)
        self.assertEqual(list(LiveParkingZone.objects.values()), before)
        self.assertEqual(self.save(revision=2, vertices=[]).status_code, 200)
        saved.refresh_from_db()
        self.assertEqual(saved.vertices, [])

    def test_invalid_crossed_concave_or_degenerate_vertices_never_write(self):
        for vertices in [
            None,
            {},
            [[0, 0]] * 4,
            [[0, 0], [1, 1], [1, 0], [0, 1]],
            [[0, 0], [1, 0], [0.1, 0.1], [0, 1]],
            [[0, 0], [1, 0], [1, 1]],
            [[False, 0], [1, 0], [1, 1], [0, 1]],
            [[-0.1, 0], [1, 0], [1, 1], [0, 1]],
            [[float("nan"), 0], [1, 0], [1, 1], [0, 1]],
        ]:
            with self.subTest(vertices=vertices):
                self.assertEqual(self.save(vertices=vertices).status_code, 400)
                self.assertFalse(LiveMapPlacement.objects.exists())
        self.client.force_login(self.guard)
        self.assertEqual(self.save(id=None, name="Prohibida").status_code, 403)
        self.assertFalse(LiveMapPlacement.objects.exists())
