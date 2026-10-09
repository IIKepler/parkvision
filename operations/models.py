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
        ANALYSIS_QUEUED = "analysis_queued", "Análisis solicitado"
        ANALYSIS_CANCELLED = "analysis_cancelled", "Análisis cancelado"
        ZONE_SAVED = "zone_saved", "Zona guardada"
        ZONE_EVALUATED = "zone_evaluated", "Evaluación de zona solicitada"
        ALERT_REVIEWED = "alert_reviewed", "Alerta revisada"
        REPORT_EXPORTED = "report_exported", "Reporte PDF exportado"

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


class VideoAnalysis(models.Model):
    class Status(models.TextChoices):
        QUEUED = "queued", "En cola"
        RUNNING = "running", "Analizando"
        COMPLETED = "completed", "Completado"
        FAILED = "failed", "Error de análisis"
        CANCELLED = "cancelled", "Cancelado"

    source = models.ForeignKey(VideoSource, on_delete=models.CASCADE, related_name="analyses")
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.QUEUED)
    created_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True)
    finished_at = models.DateTimeField(null=True)
    progress = models.PositiveSmallIntegerField(default=0)
    samples = models.PositiveIntegerField(default=0)
    processed_ms = models.PositiveBigIntegerField(default=0)
    duration_ms = models.PositiveBigIntegerField(default=0)
    width = models.PositiveIntegerField(default=0)
    height = models.PositiveIntegerField(default=0)
    model_name = models.CharField(max_length=100, default="yolo26s.pt")
    image_size = models.PositiveSmallIntegerField(default=1280)
    model_sha256 = models.CharField(max_length=64, blank=True)
    engine_version = models.CharField(max_length=40, blank=True)
    device = models.CharField(max_length=120, blank=True)
    confidence = models.FloatField(default=0.35)
    sample_fps = models.PositiveSmallIntegerField(default=5)
    error = models.CharField(max_length=300, blank=True)
    result_at = models.DateTimeField(null=True)
    detected_classes = models.JSONField(default=list)

    class Meta:
        ordering = ["-id"]
        constraints = [
            models.UniqueConstraint(
                fields=["source"],
                condition=models.Q(status__in=["queued", "running"]),
                name="one_active_analysis_per_video",
            ),
            models.CheckConstraint(condition=models.Q(progress__lte=100), name="analysis_progress_max"),
        ]
        indexes = [models.Index(fields=["status", "created_at"], name="analysis_queue_idx")]


class DetectionFrame(models.Model):
    analysis = models.ForeignKey(VideoAnalysis, on_delete=models.CASCADE, related_name="frames")
    timestamp_ms = models.PositiveBigIntegerField()
    # Coordenadas normalizadas y puntuaciones; nunca fotogramas ni identidad.
    boxes = models.JSONField(default=list)

    class Meta:
        ordering = ["timestamp_ms"]
        constraints = [
            models.UniqueConstraint(fields=["analysis", "timestamp_ms"], name="analysis_frame_time")
        ]


class VisionWorker(models.Model):
    name = models.CharField(max_length=30, primary_key=True, default="local")
    heartbeat_at = models.DateTimeField()
    is_running = models.BooleanField(default=False)


class ParkingZone(models.Model):
    class Rule(models.TextChoices):
        PRESENCE = "presence", "Presencia prolongada de vehículos"
        VEHICLE = "restricted_vehicle", "Vehículo en zona restringida (30 s)"
        PERSON = "restricted_person", "Persona en zona restringida (5 s)"

    source = models.ForeignKey(VideoSource, on_delete=models.PROTECT, related_name="zones")
    name = models.CharField("nombre", max_length=100)
    x = models.FloatField("izquierda (%)", default=10)
    y = models.FloatField("arriba (%)", default=10)
    width = models.FloatField("ancho (%)", default=30)
    height = models.FloatField("alto (%)", default=30)
    threshold_seconds = models.PositiveIntegerField("umbral de presencia (segundos)", default=10)
    is_enabled = models.BooleanField("zona activa", default=True)
    rule = models.CharField("regla de alerta", max_length=24, choices=Rule.choices, default=Rule.PRESENCE)
    restriction_active = models.BooleanField("restricción activa", default=False)
    revision = models.PositiveIntegerField(default=1, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["source_id", "name", "pk"]
        constraints = [models.UniqueConstraint(fields=["source", "name"], name="zone_source_name")]

    def clean(self):
        import math

        bounds = [self.x, self.y, self.width, self.height]
        if any(value is None or not math.isfinite(value) for value in bounds):
            raise ValidationError("Las coordenadas deben ser números finitos.")
        if self.x < 0 or self.y < 0 or self.width < 1 or self.height < 1:
            raise ValidationError("El área debe medir al menos 1 % y quedar dentro del video.")
        if self.x + self.width > 100.00001 or self.y + self.height > 100.00001:
            raise ValidationError("El área debe quedar dentro del video.")
        if not 1 <= (self.threshold_seconds or 0) <= 86400:
            raise ValidationError("El umbral debe estar entre 1 y 86400 segundos.")

    @property
    def bounds(self):
        return [self.x, self.y, self.width, self.height]


class ZoneEvaluation(models.Model):
    zone = models.ForeignKey(ParkingZone, on_delete=models.PROTECT, related_name="evaluations")
    analysis = models.ForeignKey(VideoAnalysis, on_delete=models.PROTECT, related_name="zone_evaluations")
    revision = models.PositiveIntegerField()
    zone_name = models.CharField(max_length=100)
    bounds = models.JSONField()
    threshold_seconds = models.PositiveIntegerField()
    rule = models.CharField(max_length=24, choices=ParkingZone.Rule.choices, default=ParkingZone.Rule.PRESENCE)
    status = models.CharField(max_length=12, choices=VideoAnalysis.Status.choices, default="queued")
    created_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True)
    samples = models.PositiveIntegerField(default=0)
    positive_samples = models.PositiveIntegerField(default=0)
    longest_ms = models.PositiveBigIntegerField(default=0)
    error = models.CharField(max_length=300, blank=True)

    class Meta:
        ordering = ["-id"]
        constraints = [
            models.UniqueConstraint(fields=["zone", "analysis", "revision"], name="zone_analysis_revision")
        ]


class PresenceAlert(models.Model):
    class State(models.TextChoices):
        PENDING = "pending", "Pendiente"
        CONFIRMED = "confirmed", "Confirmada"
        DISMISSED = "dismissed", "Descartada"

    evaluation = models.ForeignKey(ZoneEvaluation, on_delete=models.PROTECT, related_name="alerts")
    start_ms = models.PositiveBigIntegerField()
    end_ms = models.PositiveBigIntegerField()
    state = models.CharField(max_length=12, choices=State.choices, default=State.PENDING)
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)
    reviewed_at = models.DateTimeField(null=True)
    note = models.CharField(max_length=500, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["evaluation", "start_ms"], name="alert_evaluation_start")
        ]

    @property
    def duration_seconds(self):
        return round((self.end_ms - self.start_ms) / 1000, 1)

    @property
    def start_seconds(self):
        return self.start_ms / 1000

    @property
    def reason(self):
        if self.evaluation.rule == ParkingZone.Rule.PERSON:
            return "Persona detectada en zona con restricción activa. Requiere revisión; no identifica intrusos."
        if self.evaluation.rule == ParkingZone.Rule.VEHICLE:
            return "Vehículo en zona restringida. Autorización no verificable: requiere revisión; no acredita infracción."
        return "Presencia prolongada de vehículos. Requiere revisión."


class ProcessingAlert(models.Model):
    class Kind(models.TextChoices):
        STALLED = "stalled", "Procesamiento sin resultados"
        FAILED = "failed", "Error al analizar video"

    analysis = models.ForeignKey(VideoAnalysis, on_delete=models.PROTECT, related_name="processing_alerts")
    kind = models.CharField(max_length=12, choices=Kind.choices)
    reason = models.CharField(max_length=300)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True)
    acknowledged_at = models.DateTimeField(null=True)
    acknowledged_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        constraints = [models.UniqueConstraint(fields=["analysis", "kind"], name="processing_alert_once")]
