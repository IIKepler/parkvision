"""Pruebas de lógica y HTTP con cuentas ficticias. No evalúan visión artificial."""

import secrets
from datetime import timedelta

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, connection, transaction
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from accounts import services
from accounts.forms import UserCreateForm
from accounts.models import LoginThrottle, User
from operations.models import AuditEvent, Installation


@override_settings(
    SECURE_SSL_REDIRECT=False,
    SESSION_COOKIE_SECURE=False,
    CSRF_COOKIE_SECURE=False,
    STORAGES={"staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"}},
)
class AccessTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.password = secrets.token_urlsafe(24)
        cls.admin = User.objects.create_user("admin.prueba", password=cls.password, role=User.Role.ADMIN)
        cls.guard = User.objects.create_user("guardia.prueba", password=cls.password)

    def test_anonymous_is_redirected_on_all_private_routes(self):
        for name in [
            "dashboard",
            "monitoring",
            "user_list",
            "user_create",
            "configuration",
            "audit_history",
            "health",
            "own_password",
        ]:
            with self.subTest(route=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.url.startswith(reverse("login")))

    def test_login_redirects_by_role_and_audits(self):
        for user in [self.admin, self.guard]:
            with self.subTest(role=user.role):
                response = self.client.post(
                    reverse("login"), {"username": user.username, "password": self.password}, follow=True
                )
                self.assertEqual(response.status_code, 200)
                self.assertContains(
                    response, "CENTRO DE ADMINISTRACIÓN" if user == self.admin else "CENTRO DE SUPERVISIÓN"
                )
                self.assertTrue(AuditEvent.objects.filter(actor=user, action="login").exists())
                self.client.post(reverse("logout"))

    def test_login_rejects_wrong_or_disabled_without_revealing_account(self):
        self.guard.is_active = False
        self.guard.save()
        for username in [self.guard.username, "inexistente.prueba"]:
            response = self.client.post(reverse("login"), {"username": username, "password": self.password})
            self.assertContains(response, "Usuario o contraseña incorrectos")
        self.assertEqual(AuditEvent.objects.filter(action="login_failed").count(), 2)
        self.assertNotIn(self.password, str(list(AuditEvent.objects.values())))

    def test_login_throttles_and_recovers(self):
        for _ in range(5):
            self.client.post(reverse("login"), {"username": self.guard.username, "password": "incorrecta"})
        blocked = self.client.post(
            reverse("login"), {"username": self.guard.username, "password": self.password}
        )
        self.assertEqual(blocked.status_code, 429)
        self.assertIn("Retry-After", blocked)
        LoginThrottle.objects.update(blocked_until=timezone.now() - timedelta(seconds=1))
        self.assertEqual(
            self.client.post(
                reverse("login"), {"username": self.guard.username, "password": self.password}
            ).status_code,
            302,
        )

    def test_login_does_not_redirect_to_external_next(self):
        response = self.client.post(
            reverse("login") + "?next=https://example.org/",
            {"username": self.guard.username, "password": self.password},
        )
        self.assertRedirects(response, reverse("dashboard"))

    def test_logout_requires_post_and_records(self):
        self.client.force_login(self.guard)
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)
        self.assertRedirects(self.client.post(reverse("logout")), reverse("login"))
        self.assertTrue(AuditEvent.objects.filter(actor=self.guard, action="logout").exists())
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)

    def test_csrf_is_required_for_login_logout_and_mutations(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(
            client.post(
                reverse("login"), {"username": self.admin.username, "password": self.password}
            ).status_code,
            403,
        )
        client.force_login(self.admin)
        for route in [
            reverse("user_create"),
            reverse("user_edit", args=[self.guard.pk]),
            reverse("configuration"),
            reverse("logout"),
        ]:
            self.assertEqual(client.post(route, {}).status_code, 403)

    def test_guard_cannot_read_or_mutate_administration_even_with_superuser_flags(self):
        # El rol del producto determina acceso; parámetros/flags técnicos no lo eluden.
        self.guard.is_staff = True
        self.guard.is_superuser = True
        self.guard.save()
        self.client.force_login(self.guard)
        routes = [
            reverse("user_list"),
            reverse("user_create"),
            reverse("user_edit", args=[self.admin.pk]),
            reverse("user_password", args=[self.admin.pk]),
            reverse("configuration"),
            reverse("health"),
        ]
        for route in routes:
            for method in [self.client.get, self.client.post]:
                with self.subTest(route=route, method=method.__name__):
                    self.assertEqual(method(route).status_code, 403)
        self.assertNotContains(self.client.get(reverse("dashboard")), 'href="/usuarios/"')

    def test_admin_creates_guard_with_hashed_password_and_audit(self):
        self.client.force_login(self.admin)
        new_password = secrets.token_urlsafe(24)
        response = self.client.post(
            reverse("user_create"),
            {
                "username": "nueva.guardia",
                "first_name": "Persona",
                "last_name": "Ficticia",
                "role": "guard",
                "password1": new_password,
                "password2": new_password,
                "is_superuser": "on",
                "is_staff": "on",
            },
        )
        self.assertRedirects(response, reverse("user_list"))
        created = User.objects.get(username="nueva.guardia")
        self.assertTrue(created.check_password(new_password))
        self.assertNotEqual(created.password, new_password)
        self.assertFalse(created.is_superuser)
        self.assertFalse(created.is_staff)
        self.assertTrue(
            AuditEvent.objects.filter(subject=created, actor=self.admin, action="user_created").exists()
        )

    def test_password_policy_and_case_insensitive_username(self):
        self.client.force_login(self.admin)
        weak = self.client.post(
            reverse("user_create"),
            {"username": "otra", "role": "guard", "password1": "123", "password2": "123"},
        )
        self.assertEqual(weak.status_code, 200)
        self.assertFalse(User.objects.filter(username="otra").exists())
        form = UserCreateForm(
            {
                "username": self.admin.username.upper(),
                "role": "guard",
                "password1": self.password,
                "password2": self.password,
            }
        )
        self.assertFalse(form.is_valid())
        self.assertIn("username", form.errors)
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create(username=self.admin.username.upper())

    def test_unknown_roles_are_rejected_in_database_and_form(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create(username="invalid", role="owner")
        self.client.force_login(self.admin)
        self.client.post(
            reverse("user_edit", args=[self.guard.pk]),
            {"username": self.guard.username, "role": "owner", "is_active": "on"},
        )
        self.guard.refresh_from_db()
        self.assertEqual(self.guard.role, User.Role.GUARD)

    def test_role_changes_apply_to_existing_session(self):
        self.client.force_login(self.guard)
        values = {field: getattr(self.guard, field) for field in services.EDIT_FIELDS}
        values["role"] = "admin"
        services.edit_user(self.admin, self.guard.pk, values)
        self.assertEqual(self.client.get(reverse("user_list")).status_code, 200)
        values["role"] = "guard"
        services.edit_user(self.admin, self.guard.pk, values)
        self.assertEqual(self.client.get(reverse("user_list")).status_code, 403)

    def test_deactivation_revokes_open_session_and_preserves_history(self):
        self.client.force_login(self.guard)
        values = {field: getattr(self.guard, field) for field in services.EDIT_FIELDS}
        values["is_active"] = False
        services.edit_user(self.admin, self.guard.pk, values)
        self.assertEqual(self.client.get(reverse("dashboard")).status_code, 302)
        self.assertTrue(AuditEvent.objects.filter(actor=self.guard, action="login").exists())
        event = AuditEvent.objects.get(subject=self.guard, action="user_updated")
        self.assertEqual(event.details["cambios"]["is_active"], {"antes": True, "despues": False})

    def test_admin_cannot_deactivate_or_demote_self(self):
        values = {field: getattr(self.admin, field) for field in services.EDIT_FIELDS}
        for changes in [{"is_active": False}, {"role": "guard"}]:
            with self.assertRaises(ValidationError):
                services.edit_user(self.admin, self.admin.pk, values | changes)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_administrator)

    def test_service_rechecks_stale_actor_permissions(self):
        values = {field: getattr(self.guard, field) for field in services.EDIT_FIELDS}
        User.objects.filter(pk=self.admin.pk).update(role="guard")
        with self.assertRaises(PermissionDenied):
            services.edit_user(self.admin, self.guard.pk, values)

    def test_admin_reset_password_invalidates_old_sessions(self):
        guard_client = Client()
        guard_client.force_login(self.guard)
        self.client.force_login(self.admin)
        new_password = secrets.token_urlsafe(24)
        response = self.client.post(
            reverse("user_password", args=[self.guard.pk]),
            {"new_password1": new_password, "new_password2": new_password},
        )
        self.assertRedirects(response, reverse("user_list"))
        self.assertEqual(guard_client.get(reverse("dashboard")).status_code, 302)
        self.guard.refresh_from_db()
        self.assertTrue(self.guard.check_password(new_password))
        self.assertNotIn(
            new_password, str(AuditEvent.objects.filter(action="password_changed").first().details)
        )

    def test_guard_changes_own_password_and_keeps_current_session(self):
        self.client.force_login(self.guard)
        new_password = secrets.token_urlsafe(24)
        response = self.client.post(
            reverse("own_password"),
            {"old_password": self.password, "new_password1": new_password, "new_password2": new_password},
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(AuditEvent.objects.filter(actor=self.guard, action="password_changed").exists())

    def test_audit_records_original_and_denies_update_delete_in_orm_and_sql(self):
        event = AuditEvent.objects.create(actor=self.admin, action="login")
        event.action = "logout"
        with self.assertRaises(ValidationError):
            event.save()
        with self.assertRaises(ValidationError):
            AuditEvent.objects.filter(pk=event.pk).update(action="logout")
        with self.assertRaises(ValidationError):
            event.delete()
        with self.assertRaises(ValidationError):
            AuditEvent.objects.all().delete()
        from django.db import DatabaseError

        for sql in [
            "UPDATE operations_auditevent SET action='logout' WHERE id=%s",
            "DELETE FROM operations_auditevent WHERE id=%s",
        ]:
            with self.assertRaises(DatabaseError), transaction.atomic(), connection.cursor() as cursor:
                cursor.execute(sql, [event.pk])
        event.refresh_from_db()
        self.assertEqual(event.action, "login")

    def test_guard_history_is_scoped_and_has_date_action_filters(self):
        AuditEvent.objects.create(actor=self.admin, action="settings_updated")
        self.client.force_login(self.guard)
        response = self.client.get(
            reverse("audit_history"),
            {
                "action": "login",
                "start": timezone.localdate().isoformat(),
                "end": timezone.localdate().isoformat(),
            },
        )
        self.assertEqual(response.context["page_obj"].paginator.count, 1)
        self.assertNotContains(response, self.admin.username)
        self.assertEqual(
            self.client.get(reverse("audit_history"), {"start": "incorrecta"})
            .context["page_obj"]
            .paginator.count,
            0,
        )
        invalid = self.client.get(reverse("audit_history"), {"start": "2026-09-15", "end": "2026-09-14"})
        self.assertContains(invalid, "La fecha final debe ser igual")

    def test_user_search_filter_pagination_and_invalid_page(self):
        User.objects.bulk_create(
            [User(username=f"ficticio{i:02}", role="guard", is_active=i % 2 == 0) for i in range(27)]
        )
        self.client.force_login(self.admin)
        response = self.client.get(
            reverse("user_list"), {"q": "ficticio", "role": "guard", "status": "active", "page": "2"}
        )
        self.assertEqual(response.context["page_obj"].paginator.count, 14)
        self.assertEqual(len(response.context["page_obj"]), 2)
        self.assertContains(response, "q=ficticio")
        self.assertEqual(self.client.get(reverse("user_list"), {"page": "invalid"}).status_code, 200)

    def test_installation_changes_are_persistent_audited_and_timezone_active(self):
        self.client.force_login(self.admin)
        self.assertRedirects(
            self.client.post(
                reverse("configuration"),
                {
                    "name": "Recinto ficticio",
                    "parking_name": "Sector de prueba",
                    "time_zone": "Pacific/Easter",
                },
            ),
            reverse("configuration"),
        )
        self.assertEqual(Installation.objects.get().name, "Recinto ficticio")
        self.assertEqual(Installation.objects.get().time_zone, "Pacific/Easter")
        self.assertTrue(AuditEvent.objects.filter(action="settings_updated").exists())
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Pacific/Easter")
        self.assertContains(response, "Recinto ficticio")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Installation.objects.create(id=2)

    def test_dashboard_uses_database_counts_and_honest_empty_states(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response.context["active_users"], 2)
        self.assertEqual(response.context["active_guards"], 1)
        self.assertContains(response, "Sin zonas configuradas")
        self.assertContains(response, "No representa ocupación en vivo")
        self.assertEqual(response.context["zone_count"], 0)
        self.assertEqual(response.context["pending_alerts"], 0)
        self.assertNotContains(response, "90 %")

    def test_security_headers_and_authenticated_health(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dashboard"))
        self.assertEqual(response["X-Frame-Options"], "DENY")
        self.assertIn("no-store", response["Cache-Control"])
        self.assertIn("script-src 'self'", response["Content-Security-Policy"])
        self.assertEqual(self.client.get(reverse("health")).json()["database"], "postgresql")
        self.assertEqual(self.client.get("/media/no-publico.jpg").status_code, 404)
        self.assertEqual(self.client.get("/admin/").status_code, 404)
