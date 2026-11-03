import json
from io import BytesIO

from django.core.exceptions import ValidationError
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import Client, SimpleTestCase, TransactionTestCase
from django.urls import reverse
from pypdf import PdfReader

from operations.models import ParkingZone, PresenceAlert, ZoneEvaluation
from operations.tests import test_zones
from operations.zone_geometry import polygon_from_vertices
from operations.zones_engine import contains_vehicle, enqueue_zone

TRIANGLE = [[10, 10], [90, 10], [10, 90]]
CONCAVE = [[10, 10], [90, 10], [90, 40], [40, 40], [40, 90], [10, 90]]
BOX = test_zones.BOX


class PolygonGeometryTests(SimpleTestCase):
    def test_valid_shapes_and_orientation(self):
        for points in (TRIANGLE, CONCAVE, list(reversed(CONCAVE))):
            self.assertGreater(polygon_from_vertices(points).area, 0)

    def test_rejects_bad_coordinates_and_topology(self):
        for vertices in (
            None,
            [],
            {},
            "[]",
            [[0, 0], [10, 10]],
            TRIANGLE * 7,
            [[0, 0], [10, 10], [20, 20]],
            [[0, 0], [80, 80], [0, 80], [80, 0]],
            [[0, 0], [10, 0], [10, 10], [0, 0]],
            [[0, 0], [101, 0], [10, 10]],
            [[-1, 0], [10, 0], [10, 10]],
            [[True, 0], [10, 0], [10, 10]],
            [["1", 0], [10, 0], [10, 10]],
            [[float("nan"), 0], [10, 0], [10, 10]],
            [[float("inf"), 0], [10, 0], [10, 10]],
            [[10**500, 0], [10, 0], [10, 10]],
            [[0, 0, 0], [10, 0], [10, 10]],
        ):
            with self.subTest(vertices=vertices), self.assertRaises(ValidationError):
                polygon_from_vertices(vertices)

    def test_polygon_not_envelope_and_edge_included(self):
        bounds = [10, 10, 80, 80]
        for x, y, expected in ((20, 20, True), (70, 70, False), (50, 50, True), (10, 10, True)):
            box = {**BOX, "xyxy": [x / 100, y / 100, x / 100, y / 100]}
            self.assertTrue(contains_vehicle(bounds, [box]))
            self.assertEqual(contains_vehicle(bounds, [box], vertices=TRIANGLE), expected)
        outside_notch = {**BOX, "xyxy": [0.65, 0.65, 0.75, 0.75]}
        self.assertFalse(contains_vehicle(bounds, [outside_notch], vertices=CONCAVE))
        person = {**BOX, "kind": "person"}
        self.assertFalse(contains_vehicle(bounds, [person], vertices=TRIANGLE))
        self.assertTrue(contains_vehicle(bounds, [person], ParkingZone.Rule.PERSON, TRIANGLE))


class PolygonZoneTests(test_zones.ZoneTests):
    # Run the existing zone regression contract against the additive schema too.
    def polygon_data(self, vertices=TRIANGLE, **values):
        values.setdefault("rule", "presence")
        return self.data(shape="polygon", vertices=json.dumps(vertices), **values)

    def test_polygon_create_roundtrip_and_server_envelope(self):
        data = self.polygon_data(x=0, y=0, width=1, height=1)
        response = self.client.post(reverse("zone_create"), data)
        self.assertEqual(response.status_code, 302)
        zone = ParkingZone.objects.get(name="Zona nueva")
        self.assertEqual(zone.vertices, TRIANGLE)
        self.assertEqual(zone.bounds, [10, 10, 80, 80])
        self.assertEqual(zone.evaluations.get().vertices, TRIANGLE)
        response = self.client.get(reverse("zone_edit", args=[zone.pk]))
        self.assertEqual(response.context["form"]["shape"].value(), "polygon")
        self.assertEqual(json.loads(response.context["form"]["vertices"].value()), TRIANGLE)
        self.client.post(
            reverse("zone_edit", args=[zone.pk]),
            self.polygon_data(name=zone.name, x=10, y=10, width=80, height=80),
        )
        zone.refresh_from_db()
        self.assertEqual(zone.revision, 1)

    def test_invalid_polygon_post_does_not_save_or_queue(self):
        before = ZoneEvaluation.objects.count()
        for vertices in ([], [[0, 0], [90, 90], [0, 90], [90, 0]], [[-10, 0], [20, 0], [20, 20]]):
            response = self.client.post(reverse("zone_create"), self.polygon_data(vertices))
            self.assertEqual(response.status_code, 200)
            self.assertIn("vertices", response.context["form"].errors)
            self.assertFalse(ParkingZone.objects.filter(name="Zona nueva").exists())
            self.assertEqual(ZoneEvaluation.objects.count(), before)
        for raw in ('{"a":1}', "not json", "[" + " " * 5000 + "]"):
            response = self.client.post(reverse("zone_create"), self.data(shape="polygon", vertices=raw))
            self.assertEqual(response.status_code, 200)
            self.assertIn("vertices", response.context["form"].errors)

    def test_edit_preserves_polygon_snapshot_and_review(self):
        self.zone.vertices = TRIANGLE
        self.zone.full_clean()
        self.zone.save()
        self.frames()
        previous = self.evaluate()
        alert = previous.alerts.get()
        self.client.post(
            reverse("alert_detail", args=[alert.pk]), {"state": "confirmed", "note": "Figura original"}
        )
        url = reverse("zone_edit", args=[self.zone.pk])
        changed = [[60, 60], [90, 60], [90, 90], [60, 90]]
        self.assertEqual(
            self.client.post(url, self.polygon_data(changed, name=self.zone.name)).status_code, 302
        )
        self.zone.refresh_from_db()
        self.assertEqual(self.zone.revision, 2)
        previous.refresh_from_db()
        self.assertEqual(previous.vertices, TRIANGLE)
        self.assertEqual(previous.bounds, [10, 10, 80, 80])
        self.assertEqual(self.zone.evaluations.get(revision=2).vertices, changed)
        alert.refresh_from_db()
        self.assertEqual((alert.state, alert.note), ("confirmed", "Figura original"))
        response = self.client.get(reverse("alert_detail", args=[alert.pk]))
        self.assertEqual(response.context["vertices"], TRIANGLE)
        self.assertContains(response, 'id="zone-vertices"')
        # Returning to a rectangle requires an explicit choice, never an old missing field.
        response = self.client.post(url, self.data(name=self.zone.name))
        self.assertEqual(response.status_code, 200)
        self.assertIn("shape", response.context["form"].errors)
        self.client.post(url, self.data(shape="rectangle", name=self.zone.name))
        self.zone.refresh_from_db()
        self.assertIsNone(self.zone.vertices)
        self.assertEqual(self.zone.revision, 3)
        self.assertIsNone(self.zone.evaluations.get(revision=3).vertices)

    def test_polygon_evaluation_uses_center_and_keeps_time_gaps(self):
        self.zone.vertices = TRIANGLE
        self.zone.full_clean()
        self.zone.save()
        self.frames()
        self.analysis.frames.filter(timestamp_ms=600).update(boxes=[{**BOX, "xyxy": [0.7, 0.7, 0.8, 0.8]}])
        item = self.evaluate()
        self.assertEqual(item.positive_samples, 10)
        self.assertEqual(item.longest_ms, 1200)
        self.assertEqual(item.alerts.get().start_ms, 800)
        enqueue_zone(self.zone, self.analysis)
        self.assertEqual(item.alerts.count(), 1)

    def test_polygon_permissions_csrf_and_pdf(self):
        self.client.post(reverse("zone_edit", args=[self.zone.pk]), self.polygon_data(name=self.zone.name))
        self.zone.refresh_from_db()
        self.frames()
        item = self.evaluate()
        self.assertEqual(item.status, "completed")
        response = self.client.post(reverse("report_pdf", args=[self.analysis.pk]))
        text = "\n".join(page.extract_text() for page in PdfReader(BytesIO(response.content)).pages)
        self.assertIn("Polígono (3 puntos)", text)
        self.assertIn("incluido su borde", text)
        self.client.force_login(self.guard)
        self.assertEqual(self.client.post(reverse("zone_create"), self.polygon_data()).status_code, 403)
        self.assertEqual(
            self.client.post(reverse("zone_edit", args=[self.zone.pk]), self.polygon_data()).status_code, 403
        )
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.admin)
        self.assertEqual(csrf.post(reverse("zone_create"), self.polygon_data()).status_code, 403)
        self.assertEqual(PresenceAlert.objects.count(), 1)


class PolygonMigrationTests(TransactionTestCase):
    def test_additive_migration_preserves_rectangles_and_history(self):
        before = ("operations", "0008_accessible_alerts")
        after = ("operations", "0009_zone_vertices")
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        self.addCleanup(lambda: MigrationExecutor(connection).migrate(latest))
        executor.migrate([before])
        try:
            apps = executor.loader.project_state([before]).apps
            user = apps.get_model("accounts", "User").objects.create(username="migration.admin", role="admin")
            source = apps.get_model("operations", "VideoSource").objects.create(
                name="Legacy", size=1, video="legacy.mp4", created_by_id=user.pk
            )
            zone = apps.get_model("operations", "ParkingZone").objects.create(
                source_id=source.pk, name="Legacy rectangle", x=3, y=4, width=20, height=30
            )
            analysis = apps.get_model("operations", "VideoAnalysis").objects.create(
                source_id=source.pk, status="completed"
            )
            evaluation = apps.get_model("operations", "ZoneEvaluation").objects.create(
                zone_id=zone.pk,
                analysis_id=analysis.pk,
                revision=1,
                zone_name=zone.name,
                bounds=[3, 4, 20, 30],
                threshold_seconds=10,
            )
            alert = apps.get_model("operations", "PresenceAlert").objects.create(
                evaluation_id=evaluation.pk, start_ms=0, end_ms=11000, state="confirmed", note="Preservar"
            )
        finally:
            MigrationExecutor(connection).migrate([after])
        migrated = MigrationExecutor(connection).loader.project_state([after]).apps
        current = migrated.get_model("operations", "ParkingZone").objects.get(pk=zone.pk)
        self.assertEqual([current.x, current.y, current.width, current.height], [3, 4, 20, 30])
        self.assertIsNone(current.vertices)
        current_evaluation = migrated.get_model("operations", "ZoneEvaluation").objects.get(pk=evaluation.pk)
        self.assertIsNone(current_evaluation.vertices)
        self.assertEqual(current_evaluation.bounds, [3, 4, 20, 30])
        self.assertEqual(
            migrated.get_model("operations", "PresenceAlert").objects.get(pk=alert.pk).note, "Preservar"
        )
