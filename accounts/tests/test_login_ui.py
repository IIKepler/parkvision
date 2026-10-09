from django.test import SimpleTestCase, override_settings
from django.urls import reverse


@override_settings(
    SECURE_SSL_REDIRECT=False,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class LoginInterfaceTests(SimpleTestCase):
    def test_accessible_login_preserves_form_contract(self):
        response = self.client.get(reverse("login") + "?next=/zonas/")
        for text in [
            'autocomplete="username"',
            'autocomplete="current-password"',
            'name="csrfmiddlewaretoken"',
            'name="next" value="/zonas/"',
            "data-theme-toggle",
            "data-password-toggle",
            'id="main"',
            'spellcheck="false"',
            "data-caps-warning",
            "accessibility.css",
        ]:
            self.assertContains(response, text)
        self.assertNotContains(response, "autofocus")
        self.assertNotContains(response, "data-notifications")
