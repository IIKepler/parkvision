# Diccionario de datos declarados

Fuente: modelos propios de la instantánea. No es introspección de PostgreSQL; no acredita migraciones aplicadas. AbstractUser incorpora campos heredados que aquí no se expanden.

## User

Fuente: `accounts/models.py:12`

```python
role = models.CharField('rol', max_length=10, choices=Role.choices, default=Role.GUARD)
class Meta(AbstractUser.Meta):
    constraints = [models.CheckConstraint(condition=models.Q(role__in=['admin', 'guard']), name='user_valid_role'), models.UniqueConstraint(Lower('username'), name='user_username_case_insensitive')]
```

## LoginThrottle

Fuente: `accounts/models.py:34`

```python
key = models.CharField(max_length=64, primary_key=True)
failures = models.PositiveIntegerField(default=0)
blocked_until = models.DateTimeField(null=True, blank=True)
updated_at = models.DateTimeField(auto_now=True)
```

## Installation

Fuente: `operations/models.py:9`

```python
id = models.PositiveSmallIntegerField(primary_key=True, default=1, editable=False)
name = models.CharField('nombre de la organización', max_length=120, default='Mi organización')
parking_name = models.CharField('nombre del estacionamiento', max_length=120, default='Estacionamiento principal')
time_zone = models.CharField('zona horaria', max_length=50, default='America/Santiago')
updated_at = models.DateTimeField(auto_now=True)
class Meta:
    constraints = [models.CheckConstraint(condition=models.Q(id=1), name='single_installation')]
```

## AuditEvent

Fuente: `operations/models.py:32`

```python
created_at = models.DateTimeField(auto_now_add=True, db_index=True)
actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='audit_actions')
action = models.CharField(max_length=30, choices=Action.choices)
subject = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.PROTECT, related_name='audit_subjects')
details = models.JSONField(default=dict)
class Meta:
    ordering = ['-created_at', '-id']
    indexes = [models.Index(fields=['action', 'created_at'], name='audit_action_time_idx')]
```

## VideoSource

Fuente: `operations/models.py:92`

```python
name = models.CharField('nombre de la cámara', max_length=120)
location = models.CharField('ubicación', max_length=160, blank=True)
video = models.FileField('archivo MP4', upload_to=video_upload_path, max_length=100)
size = models.PositiveBigIntegerField(editable=False)
is_enabled = models.BooleanField('Visible en Monitoreo', default=True)
created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
created_at = models.DateTimeField(auto_now_add=True)
class Meta:
    ordering = ['-created_at', '-pk']
```

## VideoAnalysis

Fuente: `operations/models.py:108`

```python
source = models.ForeignKey(VideoSource, on_delete=models.CASCADE, related_name='analyses')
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
model_name = models.CharField(max_length=100, default='yolo26s.pt')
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
    ordering = ['-id']
    constraints = [models.UniqueConstraint(fields=['source'], condition=models.Q(status__in=['queued', 'running']), name='one_active_analysis_per_video'), models.CheckConstraint(condition=models.Q(progress__lte=100), name='analysis_progress_max')]
    indexes = [models.Index(fields=['status', 'created_at'], name='analysis_queue_idx')]
```

## DetectionFrame

Fuente: `operations/models.py:153`

```python
analysis = models.ForeignKey(VideoAnalysis, on_delete=models.CASCADE, related_name='frames')
timestamp_ms = models.PositiveBigIntegerField()
boxes = models.JSONField(default=list)
class Meta:
    ordering = ['timestamp_ms']
    constraints = [models.UniqueConstraint(fields=['analysis', 'timestamp_ms'], name='analysis_frame_time')]
```

## VisionWorker

Fuente: `operations/models.py:166`

```python
name = models.CharField(max_length=30, primary_key=True, default='local')
heartbeat_at = models.DateTimeField()
is_running = models.BooleanField(default=False)
```

## ParkingZone

Fuente: `operations/models.py:172`

```python
source = models.ForeignKey(VideoSource, on_delete=models.PROTECT, related_name='zones')
name = models.CharField('nombre', max_length=100)
x = models.FloatField('izquierda (%)', default=10)
y = models.FloatField('arriba (%)', default=10)
width = models.FloatField('ancho (%)', default=30)
height = models.FloatField('alto (%)', default=30)
vertices = models.JSONField('puntos del polígono', null=True, blank=True, default=None)
threshold_seconds = models.PositiveIntegerField('umbral de presencia (segundos)', default=10)
is_enabled = models.BooleanField('zona activa', default=True)
is_entry = models.BooleanField('zona de entrada', default=False)
is_parking = models.BooleanField('espacio de estacionamiento', default=False)
is_visitor = models.BooleanField('uso de visitas', default=False)
visitor_limit_seconds = models.PositiveIntegerField('límite de visitas (segundos)', default=7200)
rule = models.CharField('regla de alerta', max_length=24, choices=Rule.choices, default=Rule.PRESENCE)
restriction_active = models.BooleanField('restricción activa', default=False)
revision = models.PositiveIntegerField(default=1, editable=False)
updated_at = models.DateTimeField(auto_now=True)
class Meta:
    ordering = ['source_id', 'name', 'pk']
    constraints = [models.UniqueConstraint(fields=['source', 'name'], name='zone_source_name')]
```

## ZoneEvaluation

Fuente: `operations/models.py:231`

```python
zone = models.ForeignKey(ParkingZone, on_delete=models.PROTECT, related_name='evaluations')
analysis = models.ForeignKey(VideoAnalysis, on_delete=models.PROTECT, related_name='zone_evaluations')
revision = models.PositiveIntegerField()
zone_name = models.CharField(max_length=100)
bounds = models.JSONField()
vertices = models.JSONField(null=True, blank=True, default=None)
is_entry = models.BooleanField(default=False)
alerts_enabled = models.BooleanField(default=True)
threshold_seconds = models.PositiveIntegerField()
rule = models.CharField(max_length=24, choices=ParkingZone.Rule.choices, default=ParkingZone.Rule.PRESENCE)
status = models.CharField(max_length=12, choices=VideoAnalysis.Status.choices, default='queued')
created_at = models.DateTimeField(auto_now_add=True)
finished_at = models.DateTimeField(null=True)
samples = models.PositiveIntegerField(default=0)
positive_samples = models.PositiveIntegerField(default=0)
longest_ms = models.PositiveBigIntegerField(default=0)
error = models.CharField(max_length=300, blank=True)
class Meta:
    ordering = ['-id']
    constraints = [models.UniqueConstraint(fields=['zone', 'analysis', 'revision'], name='zone_analysis_revision')]
```

## PresenceAlert

Fuente: `operations/models.py:259`

```python
evaluation = models.ForeignKey(ZoneEvaluation, on_delete=models.PROTECT, related_name='alerts')
start_ms = models.PositiveBigIntegerField()
end_ms = models.PositiveBigIntegerField()
state = models.CharField(max_length=12, choices=State.choices, default=State.PENDING)
created_at = models.DateTimeField(auto_now_add=True)
reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)
reviewed_at = models.DateTimeField(null=True)
note = models.CharField(max_length=500, blank=True)
class Meta:
    ordering = ['-created_at', '-id']
    constraints = [models.UniqueConstraint(fields=['evaluation', 'start_ms'], name='alert_evaluation_start')]
```

## ProcessingAlert

Fuente: `operations/models.py:299`

```python
analysis = models.ForeignKey(VideoAnalysis, on_delete=models.PROTECT, related_name='processing_alerts')
kind = models.CharField(max_length=12, choices=Kind.choices)
reason = models.CharField(max_length=300)
created_at = models.DateTimeField(auto_now_add=True)
resolved_at = models.DateTimeField(null=True)
acknowledged_at = models.DateTimeField(null=True)
acknowledged_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)
class Meta:
    ordering = ['-created_at', '-pk']
    constraints = [models.UniqueConstraint(fields=['analysis', 'kind'], name='processing_alert_once')]
```

## EntryEvent

Fuente: `operations/models.py:317`

```python
evaluation = models.ForeignKey(ZoneEvaluation, on_delete=models.PROTECT, related_name='entries')
track_id = models.PositiveIntegerField()
kind = models.CharField(max_length=12, choices=Kind.choices)
timestamp_ms = models.PositiveBigIntegerField()
initial_observation = models.BooleanField(default=False)
box = models.JSONField()
class Meta:
    ordering = ['timestamp_ms', 'pk']
    constraints = [models.UniqueConstraint(fields=['evaluation', 'track_id', 'kind', 'timestamp_ms'], name='entry_track_time')]
```

## SimulationSession

Fuente: `operations/models.py:344`

```python
analysis = models.ForeignKey(VideoAnalysis, on_delete=models.PROTECT, related_name='simulations')
evaluations = models.ManyToManyField(ZoneEvaluation, related_name='simulations')
created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
created_at = models.DateTimeField(auto_now_add=True)
position_ms = models.PositiveBigIntegerField(default=0)
anchor_at = models.DateTimeField(default=timezone_now)
running = models.BooleanField(default=False)
archived = models.BooleanField(default=False)
version = models.PositiveIntegerField(default=1)
class Meta:
    ordering = ['-pk']
    constraints = [models.UniqueConstraint(fields=['analysis'], condition=models.Q(archived=False), name='one_active_simulation')]
```

## Visit

Fuente: `operations/models.py:369`

```python
session = models.ForeignKey(SimulationSession, on_delete=models.PROTECT, related_name='visits')
entry = models.ForeignKey(EntryEvent, on_delete=models.PROTECT, related_name='visits')
duration_seconds = models.PositiveIntegerField()
due_ms = models.PositiveBigIntegerField()
registered_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='registered_visits')
created_at = models.DateTimeField(auto_now_add=True)
closed_ms = models.PositiveBigIntegerField(null=True)
closed_at = models.DateTimeField(null=True)
closed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, related_name='closed_visits')
class Meta:
    ordering = ['-pk']
    constraints = [models.UniqueConstraint(fields=['session', 'entry'], name='visit_session_entry'), models.CheckConstraint(condition=models.Q(duration_seconds__gt=0), name='visit_positive_duration')]
```

## VisitAlert

Fuente: `operations/models.py:406`

```python
visit = models.OneToOneField(Visit, on_delete=models.PROTECT, related_name='expiry_alert')
observed_ms = models.PositiveBigIntegerField()
created_at = models.DateTimeField(auto_now_add=True)
acknowledged_at = models.DateTimeField(null=True)
acknowledged_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True)
class Meta:
    ordering = ['-created_at', '-pk']
```

## ParkingPlayback

Fuente: `operations/models.py:421`

```python
source = models.ForeignKey(VideoSource, on_delete=models.CASCADE, related_name='parking_playbacks')
analysis = models.ForeignKey(VideoAnalysis, null=True, on_delete=models.SET_NULL)
created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
created_at = models.DateTimeField(auto_now_add=True)
mode = models.CharField(max_length=12, choices=[('detection', 'Detección MP4'), ('manual', 'Prueba manual')])
speed = models.PositiveSmallIntegerField(default=1)
cursor_ms = models.PositiveBigIntegerField(default=0)
clock_ms = models.PositiveBigIntegerField(default=0)
version = models.PositiveIntegerField(default=0)
zones = models.JSONField(default=list)
timeline = models.JSONField(default=list)
states = models.JSONField(default=dict)
class Meta:
    ordering = ['-pk']
```

## ParkingExpiry

Fuente: `operations/models.py:439`

```python
playback = models.ForeignKey(ParkingPlayback, on_delete=models.CASCADE, related_name='expiries')
zone_key = models.PositiveBigIntegerField()
stay = models.PositiveIntegerField()
zone_name = models.CharField(max_length=100)
started_ms = models.PositiveBigIntegerField()
due_ms = models.PositiveBigIntegerField()
created_at = models.DateTimeField(auto_now_add=True)
acknowledged_at = models.DateTimeField(null=True)
acknowledged_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.PROTECT)
class Meta:
    constraints = [models.UniqueConstraint(fields=['playback', 'zone_key', 'stay'], name='parking_expiry_stay')]
```
