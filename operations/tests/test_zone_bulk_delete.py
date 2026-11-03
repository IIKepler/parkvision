from unittest.mock import patch

from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.models import User
from operations.models import AuditEvent, ParkingExpiry, ParkingPlayback, ParkingZone, PresenceAlert
from operations.parking import initial_states, snapshot
from operations.tests.test_visits import SETTINGS
from operations.tests.test_zone_delete import ZoneDeleteTests


@override_settings(**SETTINGS)
class ZoneBulkDeleteTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        ZoneDeleteTests.setUpTestData.__func__(cls)
        cls.keeper = ParkingZone.objects.create(source=cls.source, name="No seleccionada")

    def setUp(self):
        self.client.force_login(self.admin)
        self.url = reverse("zone_bulk_delete")

    def preview(self, ids=None):
        return self.client.post(self.url, {"zone_ids": ids or [self.zone.pk, self.other.pk]})

    def test_preview_cancel_unconfirmed_and_raw_confirmation_never_delete(self):
        response = self.preview()
        self.assertContains(response, "Eliminar 2 zonas seleccionadas")
        self.assertContains(response, self.zone.name)
        self.assertContains(response, self.other.name)
        self.assertNotContains(response, self.keeper.name)
        self.assertContains(response, "Esta acción es permanente")
        token = response.context["selection_token"]
        self.client.get(reverse("zone_list"))
        self.client.post(self.url, {"selection_token": token})
        self.client.post(self.url, {"zone_ids": [self.zone.pk], "confirm_delete": "yes"})
        self.assertEqual(ParkingZone.objects.count(), 3)
        self.assertEqual(PresenceAlert.objects.count(), 2)

    def test_confirmed_batch_preserves_unselected_video_and_session(self):
        geometry = snapshot([self.zone, self.other, self.keeper])
        run = ParkingPlayback.objects.create(
            source=self.source,
            analysis=self.analysis,
            created_by=self.admin,
            mode="manual",
            zones=geometry,
            states=initial_states(geometry),
        )
        for zone in [self.zone, self.keeper]:
            ParkingExpiry.objects.create(
                playback=run, zone_key=zone.pk, zone_name=zone.name, stay=1, started_ms=0, due_ms=60000
            )
        token = self.preview().context["selection_token"]
        response = self.client.post(self.url, {"selection_token": token, "confirm_delete": "yes"})
        self.assertRedirects(response, reverse("zone_list"))
        self.assertEqual(list(ParkingZone.objects.values_list("pk", flat=True)), [self.keeper.pk])
        self.source.refresh_from_db()
        self.analysis.refresh_from_db()
        self.frame.refresh_from_db()
        self.technical.refresh_from_db()
        run.refresh_from_db()
        self.assertEqual([z["id"] for z in run.zones], [self.keeper.pk])
        self.assertEqual(list(run.expiries.values_list("zone_key", flat=True)), [self.keeper.pk])
        self.assertEqual(AuditEvent.objects.filter(action="zone_deleted").count(), 2)
        self.assertEqual(PresenceAlert.objects.count(), 0)

    def test_invalid_or_changed_selection_is_all_or_nothing(self):
        token = self.preview().context["selection_token"]
        self.zone.revision += 1
        self.zone.save()
        response = self.client.post(self.url, {"selection_token": token, "confirm_delete": "yes"})
        self.assertEqual(response.status_code, 409)
        self.assertEqual(ParkingZone.objects.count(), 3)
        self.assertEqual(self.preview([self.zone.pk, 999999]).status_code, 409)
        self.assertEqual(
            self.client.post(self.url, {"selection_token": token + "X", "confirm_delete": "yes"}).status_code,
            400,
        )
        self.assertEqual(self.client.post(self.url, {}).status_code, 302)
        self.assertEqual(ParkingZone.objects.count(), 3)

    def test_confirmation_uses_exact_reviewed_selection(self):
        token = self.preview([self.zone.pk]).context["selection_token"]
        self.client.post(
            self.url, {"selection_token": token, "zone_ids": [self.other.pk], "confirm_delete": "yes"}
        )
        self.assertFalse(ParkingZone.objects.filter(pk=self.zone.pk).exists())
        self.assertTrue(ParkingZone.objects.filter(pk=self.other.pk).exists())

    def test_rollback_after_first_zone_restores_entire_batch(self):
        token = self.preview().context["selection_token"]
        original = AuditEvent.objects.create
        calls = 0

        def failing_audit(*args, **kwargs):
            nonlocal calls
            calls += 1
            if calls == 2:
                raise RuntimeError("second zone failure")
            return original(*args, **kwargs)

        with patch("operations.zone_views.AuditEvent.objects.create", side_effect=failing_audit):
            with self.assertRaises(RuntimeError):
                self.client.post(self.url, {"selection_token": token, "confirm_delete": "yes"})
        self.assertEqual(ParkingZone.objects.count(), 3)
        self.assertEqual(PresenceAlert.objects.count(), 2)
        self.assertEqual(AuditEvent.objects.filter(action="zone_deleted").count(), 0)

    def test_permissions_csrf_methods_and_actor_binding(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.admin)
        self.assertEqual(csrf.post(self.url, {"zone_ids": [self.zone.pk]}).status_code, 403)
        token = self.preview().context["selection_token"]
        other_admin = User.objects.create_user("bulk.admin", role="admin")
        self.client.force_login(other_admin)
        self.assertEqual(
            self.client.post(self.url, {"selection_token": token, "confirm_delete": "yes"}).status_code, 400
        )
        self.client.force_login(self.guard)
        self.assertNotContains(self.client.get(reverse("zone_list")), "zone-bulk-form")
        self.assertEqual(self.preview().status_code, 403)
        self.client.logout()
        self.assertEqual(self.preview().status_code, 302)
