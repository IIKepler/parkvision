from decimal import Decimal

from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from operations.models import ParkingZone, VideoSource
from operations.tests.test_visits import SETTINGS
from operations.zone_forms import ZoneForm


@override_settings(**SETTINGS)
class ZoneDurationTests(TestCase):
    def setUp(self):
        self.admin = User.objects.create_user("duration.admin", role="admin")
        self.source = VideoSource.objects.create(name="QA", video="qa.mp4", size=1, created_by=self.admin)
        self.zone = ParkingZone.objects.create(
            source=self.source, name="A1", is_parking=True, is_visitor=True
        )
        self.data = dict(
            source=self.source.pk,
            name="A1",
            shape="rectangle",
            x=10,
            y=10,
            width=30,
            height=30,
            threshold_seconds=10,
            is_parking="on",
            is_visitor="on",
            is_enabled="on",
            visitor_duration="2",
            visitor_unit="hours",
        )

    def test_conversion_and_roundtrip_preserves_existing_values(self):
        for value, unit, seconds in [
            ("2", "hours", 7200),
            ("90", "minutes", 5400),
            ("1.5", "hours", 5400),
            ("1", "minutes", 60),
        ]:
            form = ZoneForm(
                {**self.data, "visitor_duration": value, "visitor_unit": unit}, instance=self.zone
            )
            self.assertTrue(form.is_valid(), form.errors)
            self.assertEqual(form.save().visitor_limit_seconds, seconds)
        self.zone.visitor_limit_seconds = 61
        self.zone.save()
        initial = ZoneForm(instance=self.zone)
        form = ZoneForm(
            {
                **self.data,
                "visitor_duration": str(initial.initial["visitor_duration"]),
                "visitor_unit": initial.initial["visitor_unit"],
            },
            instance=self.zone,
        )
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.save().visitor_limit_seconds, 61)
        self.assertEqual(ZoneForm().initial["visitor_duration"], Decimal("2"))

    def test_invalid_limits_and_units_rejected(self):
        for value, unit in [
            ("0", "minutes"),
            ("0.5", "minutes"),
            ("169", "hours"),
            ("2", "seconds"),
            ("", "hours"),
            ("2", ""),
        ]:
            form = ZoneForm(
                {**self.data, "visitor_duration": value, "visitor_unit": unit}, instance=self.zone
            )
            self.assertFalse(form.is_valid(), (value, unit))

    def test_interface_and_existing_configuration_permissions(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("zone_edit", args=[self.zone.pk]))
        self.assertContains(response, "Tiempo permitido para visitas")
        self.assertContains(response, "Minutos")
        self.assertContains(response, "Horas")
        self.assertNotContains(response, 'name="visitor_limit_seconds"')
        guard = User.objects.create_user("duration.guard", role="guard")
        self.client.force_login(guard)
        self.assertEqual(
            self.client.post(reverse("zone_edit", args=[self.zone.pk]), self.data).status_code, 403
        )

    def test_guard_can_change_only_limit_and_audit_records_it(self):
        guard = User.objects.create_user("duration.operator", role="guard")
        self.client.force_login(guard)
        url = reverse("zone_visitor_limit", args=[self.zone.pk])
        self.assertContains(self.client.get(url), "Unidad de tiempo")
        response = self.client.post(
            url,
            {
                "visitor_duration": "90",
                "visitor_unit": "minutes",
                "name": "tampered",
                "x": 99,
                "is_enabled": False,
            },
        )
        self.assertEqual(response.status_code, 302)
        self.zone.refresh_from_db()
        self.assertEqual(self.zone.visitor_limit_seconds, 5400)
        self.assertEqual(self.zone.name, "A1")
        self.assertEqual(self.zone.x, 10)
        self.assertTrue(self.zone.is_enabled)
        self.assertEqual(self.zone.revision, 2)
        event = self.zone.source  # Other configuration remains untouched.
        self.assertEqual(event.pk, self.source.pk)
        from operations.models import AuditEvent

        self.assertTrue(
            AuditEvent.objects.filter(actor=guard, details__visitor_limit_after_seconds=5400).exists()
        )
        self.client.post(url, {"visitor_duration": "1.5", "visitor_unit": "hours"})
        self.zone.refresh_from_db()
        self.assertEqual(self.zone.revision, 2)

    def test_limit_access_csrf_hidden_and_non_visit_zones(self):
        from django.test import Client

        guard = User.objects.create_user("duration.restricted", role="guard")
        url = reverse("zone_visitor_limit", args=[self.zone.pk])
        self.assertEqual(self.client.get(url).status_code, 302)
        client = Client(enforce_csrf_checks=True)
        client.force_login(guard)
        self.assertEqual(
            client.post(url, {"visitor_duration": "2", "visitor_unit": "hours"}).status_code, 403
        )
        self.client.force_login(guard)
        for changes in [{"is_visitor": False}, {"is_enabled": False}]:
            for key, value in changes.items():
                setattr(self.zone, key, value)
            self.zone.save()
            self.assertEqual(self.client.get(url).status_code, 404)
            self.zone.is_visitor = self.zone.is_enabled = True
        self.source.is_enabled = False
        self.source.save()
        self.assertEqual(
            self.client.post(url, {"visitor_duration": "2", "visitor_unit": "hours"}).status_code, 404
        )
