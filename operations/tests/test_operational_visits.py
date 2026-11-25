from datetime import timedelta
from unittest.mock import patch

from django.db import IntegrityError, transaction
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from operations.models import AuditEvent, OperationalVisit, OperationalVisitExpiry
from operations.operational_visits import RegistrationForm, observe, register, serialize


@override_settings(
    SECURE_SSL_REDIRECT=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class OperationalVisitTests(TestCase):
    def setUp(self):
        self.guard = User.objects.create_user("visit.guard", password="Test-only-pass-2847", role="guard")
        self.admin = User.objects.create_user("visit.admin", password="Test-only-pass-2847", role="admin")
        self.client.force_login(self.guard)
        self.data = dict(
            declared_name="Contacto FICTICIO",
            phone="+56 (9) 1234-5678",
            plate="TEST-01",
            duration="2",
            unit="hours",
            confirm_entry="on",
        )

    def create(self):
        form = RegistrationForm(self.data)
        self.assertTrue(form.is_valid(), form.errors)
        return register(self.guard, form.cleaned_data)

    def test_manual_entry_without_camera_uses_server_clock_and_normalized_phone(self):
        now = timezone.now()
        self.data.update(
            started_at="2000-01-01", due_at="2099-01-01", registered_by=str(self.admin.pk), seconds="1"
        )
        with patch("operations.operational_visits.timezone.now", return_value=now):
            response = self.client.post(reverse("visit_list"), self.data)
        self.assertRedirects(response, reverse("visit_list"))
        visit = OperationalVisit.objects.get()
        self.assertEqual(visit.started_at, now)
        self.assertEqual(visit.due_at, now + timedelta(seconds=7200))
        self.assertEqual(visit.registered_by, self.guard)
        self.assertEqual(visit.phone, "+56912345678")
        record = AuditEvent.objects.get(action="visit_registered")
        self.assertEqual(record.details, {"operational_visit_id": visit.pk})

    def test_expiry_boundaries_and_administrator_history(self):
        visit = self.create()
        for seconds, visible in [(7199, True), (7200, False), (7201, False)]:
            now = visit.started_at + timedelta(seconds=seconds)
            with self.subTest(seconds=seconds):
                self.assertEqual("contact" in serialize(visit, self.guard, now), visible)
                self.assertIn("contact", serialize(visit, self.admin, now))
                observe(now)
                self.assertEqual(OperationalVisitExpiry.objects.exists(), not visible)
        self.assertEqual(OperationalVisitExpiry.objects.count(), 1)
        visit.refresh_from_db()
        self.assertIsNone(visit.closed_at)

    def test_expired_api_never_returns_personal_data_and_guard_cannot_query_history(self):
        visit = self.create()
        with patch("operations.operational_visit_views.timezone.now", return_value=visit.due_at):
            response = self.client.get(reverse("operational_visit_state"))
            self.assertNotIn("contact", response.json()["items"][0])
            for value in (visit.declared_name, visit.phone, visit.plate):
                self.assertNotContains(response, value)
            self.assertEqual(
                self.client.get(reverse("operational_visit_state") + "?history=1").status_code, 403
            )
            self.client.force_login(self.admin)
            response = self.client.get(reverse("operational_visit_state") + "?history=1")
            self.assertEqual(response.json()["items"][0]["contact"]["plate"], "TEST-01")
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_initial_html_contains_no_contacts_or_mp4_workspace(self):
        visit = self.create()
        response = self.client.get(reverse("visit_list"))
        self.assertContains(response, "Nombre declarado")
        self.assertNotContains(response, visit.declared_name)
        self.assertNotContains(response, "Reloj MP4")
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_closed_contact_hidden_for_guard_even_before_due(self):
        visit = self.create()
        url = reverse("operational_visit_departure", args=[visit.pk])
        self.assertEqual(self.client.post(url).status_code, 400)
        self.assertEqual(self.client.post(url, {"confirm": "yes"}).status_code, 200)
        self.assertEqual(self.client.post(url, {"confirm": "yes"}).status_code, 200)
        visit.refresh_from_db()
        self.assertNotIn("contact", serialize(visit, self.guard, timezone.now()))
        self.assertIn("contact", serialize(visit, self.admin, timezone.now()))
        self.assertEqual(AuditEvent.objects.filter(action="visit_closed").count(), 1)
        self.assertEqual(self.client.get(reverse("operational_visit_state")).json()["items"], [])
        observe(visit.due_at)
        self.assertFalse(OperationalVisitExpiry.objects.exists())

    def test_notification_review_and_correction_do_not_confirm_exit(self):
        visit = self.create()
        with patch("operations.operational_visits.timezone.now", return_value=visit.due_at):
            payload = self.client.post(reverse("notification_feed")).json()
        item = next(i for i in payload["items"] if i["id"].startswith("operational-"))
        self.assertNotIn(visit.declared_name, str(payload))
        response = self.client.post(
            item["review_url"], {"decision": "dismissed", "note": "Prueba ficticia", "version": "0"}
        )
        self.assertEqual(response.status_code, 200)
        version = response.json()["version"]
        response = self.client.post(
            item["review_url"], {"decision": "confirmed", "note": "Corrección de prueba", "version": version}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get(item["history_url"]).status_code, 200)
        visit.refresh_from_db()
        self.assertIsNone(visit.closed_at)
        self.assertEqual(AuditEvent.objects.filter(action="alert_reviewed").count(), 2)

    def test_duration_is_chosen_and_bounded_not_fixed(self):
        for value, unit, seconds in [
            ("5", "minutes", 300),
            ("1.5", "hours", 5400),
            ("10080", "minutes", 604800),
        ]:
            form = RegistrationForm(dict(self.data, duration=value, unit=unit))
            self.assertTrue(form.is_valid(), form.errors)
            self.assertEqual(form.cleaned_data["seconds"], seconds)
        for value, unit in [
            ("", "minutes"),
            ("0.5", "minutes"),
            ("10081", "minutes"),
            ("2", "days"),
            ("1.01", "minutes"),
        ]:
            self.assertFalse(RegistrationForm(dict(self.data, duration=value, unit=unit)).is_valid())

    def test_invalid_contact_or_missing_confirmation_does_not_create_visit(self):
        for changes in [
            {"phone": "+12ab345678"},
            {"phone": "123"},
            {"plate": "<script>"},
            {"declared_name": " "},
            {"confirm_entry": ""},
        ]:
            response = self.client.post(reverse("visit_list"), dict(self.data, **changes))
            self.assertEqual(response.status_code, 200)
        self.assertFalse(OperationalVisit.objects.exists())

    def test_login_and_csrf_enforced(self):
        anonymous = Client()
        self.assertEqual(anonymous.get(reverse("operational_visit_state")).status_code, 302)
        secure = Client(enforce_csrf_checks=True)
        secure.force_login(self.guard)
        self.assertEqual(secure.post(reverse("visit_list"), self.data).status_code, 403)
        visit = self.create()
        self.assertEqual(
            secure.post(
                reverse("operational_visit_departure", args=[visit.pk]), {"confirm": "yes"}
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(reverse("operational_visit_departure", args=[visit.pk])).status_code, 405
        )

    def test_inactive_operator_cannot_register(self):
        self.guard.is_active = False
        self.guard.save(update_fields=["is_active"])
        from django.core.exceptions import PermissionDenied

        with self.assertRaises(PermissionDenied):
            self.create()

    def test_database_rejects_invalid_duration(self):
        visit = self.create()
        with self.assertRaises(IntegrityError), transaction.atomic():
            OperationalVisit.objects.filter(pk=visit.pk).update(duration_seconds=0)

    def test_dashboard_counts_expired_visits_until_confirmed_departure_without_contact(self):
        visit = self.create()
        OperationalVisit.objects.filter(pk=visit.pk).update(
            due_at=timezone.now() - timedelta(seconds=1), started_at=timezone.now() - timedelta(hours=2)
        )
        for user in (self.guard, self.admin):
            self.client.force_login(user)
            response = self.client.get(reverse("monitor_metrics"))
            self.assertEqual(response.json()["visits_open"], 1)
            self.assertNotContains(response, visit.declared_name)
            self.assertNotContains(response, visit.phone)
            self.assertNotContains(response, visit.plate)
        self.client.post(reverse("operational_visit_departure", args=[visit.pk]), {"confirm": "yes"})
        self.assertEqual(self.client.get(reverse("monitor_metrics")).json()["visits_open"], 0)
