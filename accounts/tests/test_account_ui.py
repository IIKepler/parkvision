from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User


@override_settings(
    SECURE_SSL_REDIRECT=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class AccountInterfaceTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user("account.admin", role="admin")
        cls.guard = User.objects.create_user("account.guard", role="guard")

    def test_account_panel_preserves_common_actions_and_post_logout(self):
        for actor in (self.admin, self.guard):
            with self.subTest(role=actor.role):
                self.client.force_login(actor)
                response = self.client.get(reverse("dashboard"))
                for markup in (
                    'popovertarget="account-panel"',
                    'id="account-panel" popover="auto"',
                    'aria-controls="account-panel" aria-expanded="false"',
                    "data-account-close",
                    "data-theme-toggle",
                    f'href="{reverse("own_password")}"',
                    f'method="post" action="{reverse("logout")}"',
                    'name="csrfmiddlewaretoken"',
                    "Cerrar sesión",
                    '<span>Perfil</span>',
                    '<h2 id="account-title">Perfil</h2>',
                    'aria-label="Cerrar perfil"',
                    'aria-label="Opciones de perfil"',
                    "workspace.css",
                ):
                    self.assertContains(response, markup)
                self.assertNotContains(response, f'href="{reverse("logout")}"')
                self.assertNotContains(response, "Mi espacio")
                self.assertNotContains(response, "mi espacio")
                self.assertContains(response, "data-theme-toggle", count=1)
                self.assertContains(response, '<button class="theme-toggle secondary icon-button"', count=1)
                self.assertEqual(self.client.get(reverse("logout")).status_code, 405)

    def test_administration_links_follow_effective_role(self):
        self.client.force_login(self.admin)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "data-account-manage", count=1)
        self.assertContains(response, "data-account-settings", count=1)
        for route in ("user_list", "configuration"):
            self.assertEqual(self.client.get(reverse(route)).status_code, 200)
        self.guard.is_staff = self.guard.is_superuser = True
        self.guard.save()
        self.client.force_login(self.guard)
        response = self.client.get(reverse("dashboard"))
        self.assertNotContains(response, "data-account-manage")
        self.assertNotContains(response, "data-account-settings")
        for route in ("user_list", "configuration"):
            self.assertEqual(self.client.get(reverse(route)).status_code, 403)
            self.assertEqual(self.client.post(reverse(route), {}).status_code, 403)

    def test_anonymous_login_has_no_account_panel(self):
        response = self.client.get(reverse("login"))
        self.assertContains(response, "data-theme-toggle")
        self.assertNotContains(response, "data-account-panel")
        self.assertNotContains(response, "data-account-manage")
        self.assertNotContains(response, "data-notifications")
