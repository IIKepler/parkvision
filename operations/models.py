import uuid

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils.timezone import now as timezone_now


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
        ZONE_DELETED = "zone_deleted", "Zona eliminada"
        ALERT_REVIEWED = "alert_reviewed", "Alerta revisada"
        REPORT_EXPORTED = "report_exported", "Reporte PDF exportado"
        SIMULATION_CHANGED = "simulation_changed", "Simulación actualizada"
        VISIT_REGISTERED = "visit_registered", "Visita registrada"
        VISIT_CLOSED = "visit_closed", "Salida de visita confirmada"
        LIVE_CHANGED = "live_changed", "Cámara en vivo actualizada"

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
    tracking_enabled = models.BooleanField(default=False)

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
    vertices = models.JSONField("puntos del polígono", null=True, blank=True, default=None)
    threshold_seconds = models.PositiveIntegerField("umbral de presencia (segundos)", default=10)
    is_enabled = models.BooleanField("zona activa", default=True)
    is_entry = models.BooleanField("zona de entrada", default=False)
    is_parking = models.BooleanField("espacio de estacionamiento", default=False)
    is_visitor = models.BooleanField("uso de visitas", default=False)
    visitor_limit_seconds = models.PositiveIntegerField("límite de visitas (segundos)", default=7200)
    rule = models.CharField("regla de alerta", max_length=24, choices=Rule.choices, default=Rule.PRESENCE)
    restriction_active = models.BooleanField("restricción activa", default=False)
    revision = models.PositiveIntegerField(default=1, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["source_id", "name", "pk"]
        constraints = [models.UniqueConstraint(fields=["source", "name"], name="zone_source_name")]

    def clean(self):
        import math

        if self.vertices is not None:
            from .zone_geometry import polygon_from_vertices

            try:
                polygon = polygon_from_vertices(self.vertices)
            except ValidationError as exc:
                raise ValidationError({"vertices": exc.messages}) from exc
            left, top, right, bottom = polygon.bounds
            self.x, self.y, self.width, self.height = left, top, right - left, bottom - top
        bounds = [self.x, self.y, self.width, self.height]
        if any(value is None or not math.isfinite(value) for value in bounds):
            raise ValidationError("Las coordenadas deben ser números finitos.")
        if self.vertices is None and (self.x < 0 or self.y < 0 or self.width < 1 or self.height < 1):
            raise ValidationError("El área debe medir al menos 1 % y quedar dentro del video.")
        if self.x + self.width > 100.00001 or self.y + self.height > 100.00001:
            raise ValidationError("El área debe quedar dentro del video.")
        if not 1 <= (self.threshold_seconds or 0) <= 86400:
            raise ValidationError("El umbral debe estar entre 1 y 86400 segundos.")
        if not 60 <= (self.visitor_limit_seconds or 0) <= 604800:
            raise ValidationError("El límite de visitas debe estar entre un minuto y siete días.")
        if self.is_visitor and (not self.is_parking or self.is_entry):
            raise ValidationError("Una zona de visitas debe ser un estacionamiento y no una entrada.")

    @property
    def bounds(self):
        return [self.x, self.y, self.width, self.height]


class ZoneEvaluation(models.Model):
    zone = models.ForeignKey(ParkingZone, on_delete=models.PROTECT, related_name="evaluations")
    analysis = models.ForeignKey(VideoAnalysis, on_delete=models.PROTECT, related_name="zone_evaluations")
    revision = models.PositiveIntegerField()
    zone_name = models.CharField(max_length=100)
    bounds = models.JSONField()
    vertices = models.JSONField(null=True, blank=True, default=None)
    is_entry = models.BooleanField(default=False)
    alerts_enabled = models.BooleanField(default=True)
    threshold_seconds = models.PositiveIntegerField()
    rule = models.CharField(
        max_length=24, choices=ParkingZone.Rule.choices, default=ParkingZone.Rule.PRESENCE
    )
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
            return (
                "Persona detectada en zona con restricción activa. Requiere revisión; no identifica intrusos."
            )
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


class EntryEvent(models.Model):
    class Kind(models.TextChoices):
        PERSON = "person", "Persona"
        VEHICLE = "vehicle", "Vehículo"

    evaluation = models.ForeignKey(ZoneEvaluation, on_delete=models.PROTECT, related_name="entries")
    track_id = models.PositiveIntegerField()
    kind = models.CharField(max_length=12, choices=Kind.choices)
    timestamp_ms = models.PositiveBigIntegerField()
    initial_observation = models.BooleanField(default=False)
    box = models.JSONField()

    class Meta:
        ordering = ["timestamp_ms", "pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["evaluation", "track_id", "kind", "timestamp_ms"], name="entry_track_time"
            )
        ]

    @property
    def timecode(self):
        from .reports import timecode

        return timecode(self.timestamp_ms)


class SimulationSession(models.Model):
    analysis = models.ForeignKey(VideoAnalysis, on_delete=models.PROTECT, related_name="simulations")
    evaluations = models.ManyToManyField(ZoneEvaluation, related_name="simulations")
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    position_ms = models.PositiveBigIntegerField(default=0)
    anchor_at = models.DateTimeField(default=timezone_now)
    running = models.BooleanField(default=False)
    archived = models.BooleanField(default=False)
    version = models.PositiveIntegerField(default=1)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.UniqueConstraint(
                fields=["analysis"], condition=models.Q(archived=False), name="one_active_simulation"
            )
        ]

    def clock_ms(self, now=None):
        now = now or timezone_now()
        elapsed = max(0, int((now - self.anchor_at).total_seconds() * 1000)) if self.running else 0
        return min(self.analysis.duration_ms, self.position_ms + elapsed)


class Visit(models.Model):
    session = models.ForeignKey(SimulationSession, on_delete=models.PROTECT, related_name="visits")
    entry = models.ForeignKey(EntryEvent, on_delete=models.PROTECT, related_name="visits")
    duration_seconds = models.PositiveIntegerField()
    due_ms = models.PositiveBigIntegerField()
    registered_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="registered_visits"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    closed_ms = models.PositiveBigIntegerField(null=True)
    closed_at = models.DateTimeField(null=True)
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name="closed_visits"
    )

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.UniqueConstraint(fields=["session", "entry"], name="visit_session_entry"),
            models.CheckConstraint(
                condition=models.Q(duration_seconds__gt=0), name="visit_positive_duration"
            ),
        ]

    @property
    def due_timecode(self):
        from .reports import timecode

        return timecode(self.due_ms)

    @property
    def closed_timecode(self):
        from .reports import timecode

        return timecode(self.closed_ms) if self.closed_ms is not None else "Sin salida registrada"


class VisitAlert(models.Model):
    visit = models.OneToOneField(Visit, on_delete=models.PROTECT, related_name="expiry_alert")
    observed_ms = models.PositiveBigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    acknowledged_at = models.DateTimeField(null=True)
    acknowledged_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)

    class Meta:
        ordering = ["-created_at", "-pk"]

    @property
    def reason(self):
        return "Tiempo autorizado excedido; sin salida registrada al emitir el aviso. Requiere revisión."


class ParkingPlayback(models.Model):
    source = models.ForeignKey(VideoSource, on_delete=models.CASCADE, related_name="parking_playbacks")
    analysis = models.ForeignKey(VideoAnalysis, null=True, on_delete=models.SET_NULL)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)
    mode = models.CharField(
        max_length=12, choices=[("detection", "Detección MP4"), ("manual", "Prueba manual")]
    )
    speed = models.PositiveSmallIntegerField(default=1)
    cursor_ms = models.PositiveBigIntegerField(default=0)
    clock_ms = models.PositiveBigIntegerField(default=0)
    version = models.PositiveIntegerField(default=0)
    zones = models.JSONField(default=list)
    timeline = models.JSONField(default=list)
    states = models.JSONField(default=dict)

    class Meta:
        ordering = ["-pk"]


class ParkingExpiry(models.Model):
    playback = models.ForeignKey(ParkingPlayback, on_delete=models.CASCADE, related_name="expiries")
    zone_key = models.PositiveBigIntegerField()
    stay = models.PositiveIntegerField()
    zone_name = models.CharField(max_length=100)
    started_ms = models.PositiveBigIntegerField()
    due_ms = models.PositiveBigIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    acknowledged_at = models.DateTimeField(null=True)
    acknowledged_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["playback", "zone_key", "stay"], name="parking_expiry_stay")
        ]


class LiveCamera(models.Model):
    """One private LAN source per installation; endpoint never exposed to guards."""

    id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
    name = models.CharField(max_length=120, default="Cámara del celular")
    endpoint = models.CharField(max_length=400)
    vertical = models.BooleanField(default=False)
    is_enabled = models.BooleanField(default=True)
    desired = models.CharField(
        max_length=12,
        default="stopped",
        choices=[("stopped", "Detenida"), ("probe", "Probar conexión"), ("running", "Monitorear")],
    )
    generation = models.PositiveIntegerField(default=0)
    revision = models.PositiveIntegerField(default=1)
    status = models.CharField(max_length=30, default="Detenida")
    reason = models.CharField(max_length=250, blank=True)
    received_at = models.DateTimeField(null=True)
    result_at = models.DateTimeField(null=True)
    heartbeat_at = models.DateTimeField(null=True)
    image_seq = models.PositiveBigIntegerField(default=0)
    requested_at = models.DateTimeField(null=True)
    result_seq = models.PositiveBigIntegerField(default=0)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(id=1), name="single_live_camera")]


class MonitorCamera(models.Model):
    """Additional live cameras with independent capture and detection results."""

    SLOTS = (2, 3, 4)
    slot = models.PositiveSmallIntegerField(primary_key=True)
    endpoint = models.CharField(max_length=400)
    vertical = models.BooleanField(default=False)
    active = models.BooleanField(default=False)
    revision = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(slot__in=(2, 3, 4)), name="monitor_camera_slots")]


class LiveParkingZone(models.Model):
    camera = models.ForeignKey(LiveCamera, on_delete=models.PROTECT, related_name="zones")
    name = models.CharField(max_length=100)
    vertices = models.JSONField(default=list)
    is_enabled = models.BooleanField(default=True)
    is_visitor = models.BooleanField(default=False)
    visitor_limit_seconds = models.PositiveIntegerField(default=7200)
    revision = models.PositiveIntegerField(default=1)


class LiveSession(models.Model):
    camera = models.ForeignKey(LiveCamera, on_delete=models.PROTECT, related_name="sessions")
    generation = models.PositiveIntegerField()
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    started_at = models.DateTimeField(default=timezone_now)
    ended_at = models.DateTimeField(null=True)
    zones = models.JSONField(default=list)
    states = models.JSONField(default=dict)
    last_observed_at = models.DateTimeField(null=True)
    gap_open = models.BooleanField(default=False)

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.UniqueConstraint(fields=["camera", "generation"], name="live_generation_unique")
        ]


class LiveStay(models.Model):
    session = models.ForeignKey(LiveSession, on_delete=models.PROTECT, related_name="stays")
    zone = models.ForeignKey(LiveParkingZone, on_delete=models.PROTECT)
    zone_name = models.CharField(max_length=100)
    started_at = models.DateTimeField()
    last_observed_at = models.DateTimeField()
    ended_at = models.DateTimeField(null=True)
    uncertain = models.BooleanField(default=False)
    limit_seconds = models.PositiveIntegerField(null=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["session", "zone"],
                condition=models.Q(ended_at__isnull=True),
                name="one_open_live_stay",
            )
        ]


class LiveEvent(models.Model):
    session = models.ForeignKey(LiveSession, on_delete=models.PROTECT, related_name="events")
    created_at = models.DateTimeField(default=timezone_now)
    zone_key = models.PositiveBigIntegerField(null=True)
    kind = models.CharField(max_length=30)
    reason = models.CharField(max_length=250)

    class Meta:
        ordering = ["-created_at", "-pk"]


class LiveExpiry(models.Model):
    stay = models.OneToOneField(LiveStay, on_delete=models.PROTECT, related_name="expiry")
    created_at = models.DateTimeField(default=timezone_now)
    reason = models.CharField(max_length=250)
    acknowledged_at = models.DateTimeField(null=True)
    acknowledged_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT)


class OperationalVisit(models.Model):
    """Manual server-clock entry. Private contact never belongs to a zone or track."""

    declared_name = models.CharField(max_length=120)
    phone = models.CharField(max_length=32)
    plate = models.CharField(max_length=20)
    duration_seconds = models.PositiveIntegerField()
    started_at = models.DateTimeField(default=timezone_now, editable=False)
    due_at = models.DateTimeField(editable=False, db_index=True)
    registered_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    closed_at = models.DateTimeField(null=True, editable=False)
    closed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT, related_name="operational_exits"
    )

    class Meta:
        ordering = ["-pk"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(duration_seconds__gte=60, duration_seconds__lte=604800),
                name="operational_visit_duration",
            ),
            models.CheckConstraint(
                condition=models.Q(due_at__gt=models.F("started_at")), name="operational_visit_due"
            ),
        ]


class OperationalVisitExpiry(models.Model):
    visit = models.OneToOneField(OperationalVisit, on_delete=models.PROTECT, related_name="expiry")
    created_at = models.DateTimeField(default=timezone_now)
    acknowledged_at = models.DateTimeField(null=True)
    acknowledged_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT)


class LiveMapPlacement(models.Model):
    """Schematic placement only; never used for inference or historical evidence."""

    zone = models.OneToOneField(
        LiveParkingZone, on_delete=models.PROTECT, related_name="map_placement", null=True, blank=True
    )
    name = models.CharField(max_length=100, blank=True, default="")
    is_visitor = models.BooleanField(default=False)
    vertices = models.JSONField(default=list, blank=True)
    x = models.FloatField()
    y = models.FloatField()
    width = models.FloatField()
    height = models.FloatField()
    angle = models.FloatField(default=0)
    accessible = models.BooleanField(default=False)
    revision = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(
                    x__gte=0,
                    x__lte=100,
                    y__gte=0,
                    y__lte=100,
                    width__gte=2,
                    width__lte=30,
                    height__gte=2,
                    height__lte=40,
                    angle__gte=-180,
                    angle__lte=180,
                ),
                name="live_map_normalized",
            ),
            models.CheckConstraint(
                condition=models.Q(accessible=False) | models.Q(is_visitor=False),
                name="live_map_exclusive_kind",
            ),
        ]
