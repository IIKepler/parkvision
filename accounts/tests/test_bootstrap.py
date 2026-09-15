import secrets
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase

from accounts.models import User
from operations.models import AuditEvent


class InitialAdministratorTests(TestCase):
    def test_bootstrap_creates_administrator_with_interactive_random_password(self):
        password = secrets.token_urlsafe(24)
        with (
            patch("builtins.input", side_effect=["inicial.ficticio", "Persona ficticia"]),
            patch("accounts.management.commands.initial_admin.getpass", side_effect=[password, password]),
        ):
            call_command("initial_admin", stdout=StringIO())
        user = User.objects.get()
        self.assertTrue(user.is_administrator)
        self.assertTrue(user.check_password(password))
        self.assertEqual(AuditEvent.objects.get().subject, user)
        with self.assertRaises(CommandError):
            call_command("initial_admin")

    def test_bootstrap_rejects_weak_or_different_passwords(self):
        for values in [["123", "123"], [secrets.token_urlsafe(24), secrets.token_urlsafe(24)]]:
            with (
                patch("builtins.input", side_effect=["inicial.ficticio", "Persona ficticia"]),
                patch("accounts.management.commands.initial_admin.getpass", side_effect=values),
                self.assertRaises(CommandError),
            ):
                call_command("initial_admin", stdout=StringIO())
        self.assertFalse(User.objects.exists())
        self.assertFalse(AuditEvent.objects.exists())
