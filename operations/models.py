import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class Installation(models.Model):
    """Un único recinto; esta fila también serializa cambios administrativos."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    name = models.CharField("nombre de la organización", max_length=120, default="Mi organización")
    parking_name = models.CharField(
        "nombre del estacionamiento", max_length=120, default="Estacionamiento principal"
    )
    time_zone = models.CharField("zona horaria", max_length=50, default="America/Santiago")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(id=1), name="single_installation")]


class AppendOnlyQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValidationError("La auditoría es de solo anexado.")

    def delete(self):
        raise ValidationError("La auditoría no se elimina desde la aplicación.")


class AuditEvent(models.Model):
    class Action(models.TextChoices):
        LOGIN = "login", "Inicio de sesión"
        LOGOUT = "logout", "Cierre de sesión"
        LOGIN_FAILED = "login_failed", "Acceso rechazado"
        USER_CREATED = "user_created", "Usuario creado"
        USER_UPDATED = "user_updated", "Usuario actualizado"
        PASSWORD_CHANGED = "password_changed", "Contraseña cambiada"
        SETTINGS_UPDATED = "settings_updated", "Configuración actualizada"
        VIDEO_CREATED = "video_created", "Video agregado"
        VIDEO_UPDATED = "video_updated", "Video actualizado"
        VIDEO_DELETED = "video_deleted", "Video retirado"

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="audit_actions",
    )
    action = models.CharField(max_length=30, choices=Action.choices)
    subject = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="audit_subjects",
    )
    # Solo identificadores y cambios permitidos; nunca passwords, cookies ni POST completo.
    details = models.JSONField(default=dict)
    objects = AppendOnlyQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at", "-id"]
        indexes = [models.Index(fields=["action", "created_at"], name="audit_action_time_idx")]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValidationError("El evento original de auditoría no puede modificarse.")
        return super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("La auditoría no se elimina desde la aplicación.")


def video_upload_path(instance, filename):
    return f"videos/{uuid.uuid4().hex}.mp4"


class VideoSource(models.Model):
    name = models.CharField("nombre de la cámara", max_length=120)
    location = models.CharField("ubicación", max_length=160, blank=True)
    video = models.FileField("archivo MP4", upload_to=video_upload_path, max_length=100)
    size = models.PositiveBigIntegerField(editable=False)
    is_enabled = models.BooleanField("Visible en Monitoreo", default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    def __str__(self):
        return self.name
