from django.contrib.auth.models import AbstractUser, UserManager
from django.db import models
from django.db.models.functions import Lower


class ParkVisionUserManager(UserManager):
    def create_superuser(self, username, email=None, password=None, **extra_fields):
        extra_fields["role"] = "admin"
        return super().create_superuser(username, email, password, **extra_fields)


class User(AbstractUser):
    class Role(models.TextChoices):
        ADMIN = "admin", "Administrador"
        GUARD = "guard", "Guardia"

    role = models.CharField("rol", max_length=10, choices=Role.choices, default=Role.GUARD)
    objects = ParkVisionUserManager()

    class Meta(AbstractUser.Meta):
        constraints = [
            models.CheckConstraint(condition=models.Q(role__in=["admin", "guard"]), name="user_valid_role"),
            models.UniqueConstraint(Lower("username"), name="user_username_case_insensitive"),
        ]

    @property
    def is_administrator(self):
        return self.is_authenticated and self.is_active and self.role == self.Role.ADMIN

    def get_full_name(self):
        return super().get_full_name() or self.username


class LoginThrottle(models.Model):
    key = models.CharField(max_length=64, primary_key=True)
    failures = models.PositiveIntegerField(default=0)
    blocked_until = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)
