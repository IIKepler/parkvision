# Diccionario de datos de ParkVision

Generado el 20-11-2026 desde los modelos y las migraciones locales hasta operations 0018 y accounts 0001. No se inspeccionó la base operativa ni se afirma que estas migraciones estén aplicadas. Los tipos corresponden al backend PostgreSQL. Los defaults son del ORM salvo IDENTITY; blank no significa NULL SQL.

Diferencias modelo–migraciones detectadas: ninguna en campos locales y restricciones declaradas.

El esquema vivo no identifica al mismo vehículo a través de interrupciones. LiveEvent.zone_key es una referencia escalar histórica, sin FK. LiveSession.zones/states son instantáneas JSON, sin FK por cada clave. AuditEvent.details guarda claves de aviso y decisiones como JSON; no existe una FK de LiveExpiry a AuditEvent. OperationalVisit no tiene FK a cámara, zona, LiveStay ni seguimiento. Su matrícula es declarada manualmente. LiveMapPlacement.zone_id admite NULL y UNIQUE: una zona puede tener cero o una ubicación, y una ubicación independiente puede no tener zona.

Los campos Positive* añaden la comprobación no negativa del backend. Las choices del ORM no crean por sí solas un CHECK SQL. Las FK del esquema se muestran separadas del comportamiento PROTECT del ORM. La migración 0002 incorpora el trigger append-only de auditoría.

## LoginThrottle — autenticación

Tabla: `accounts_loginthrottle`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| key | varchar(64) | No | Sin default ORM | PK | Clave de control de intentos de acceso. |
| failures | integer | No | 0 | — | Intentos fallidos de acceso. |
| blocked_until | timestamp with time zone | Sí | Sin default ORM | — | Fin del bloqueo temporal de acceso. |
| updated_at | timestamp with time zone | No | ORM: fecha de guardado | — | Fecha de última actualización. |

## User — vivo y soporte

Tabla: `accounts_user`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| password | varchar(128) | No | Sin default ORM | — | Hash de contraseña administrado por Django. |
| last_login | timestamp with time zone | Sí | Sin default ORM | — | Fecha del último acceso de la cuenta. |
| is_superuser | boolean | No | False | — | Marca de superusuario de Django. |
| username | varchar(150) | No | Sin default ORM | UNIQUE | Identificador de inicio de sesión. |
| first_name | varchar(150) | No | Sin default ORM | — | Nombre de la cuenta. |
| last_name | varchar(150) | No | Sin default ORM | — | Apellido de la cuenta. |
| email | varchar(254) | No | Sin default ORM | — | Correo de la cuenta. |
| is_staff | boolean | No | False | — | Acceso administrativo de Django. |
| is_active | boolean | No | True | — | Habilitación de la cuenta. |
| date_joined | timestamp with time zone | No | now | — | Fecha de alta de la cuenta. |
| role | varchar(10) | No | 'guard' | Choices ORM [('admin', 'Administrador'), ('guard', 'Guardia')] | Rol operativo de la cuenta. |

Restricción: `<CheckConstraint: condition=(AND: ('role__in', ['admin', 'guard'])) name='user_valid_role'>`.

Restricción: `<UniqueConstraint: expressions=(Lower(F(username)),) name='user_username_case_insensitive'>`.

## User_groups — autenticación

Tabla: `accounts_user_groups`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| user_id | bigint | No | Sin default ORM | FK → accounts_user.id; ORM CASCADE | Cuenta de usuario asociada. |
| group_id | integer | No | Sin default ORM | FK → auth_group.id; ORM CASCADE | Grupo de permisos de Django. |

UNIQUE conjunto: ('user', 'group').

## User_user_permissions — autenticación

Tabla: `accounts_user_user_permissions`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| user_id | bigint | No | Sin default ORM | FK → accounts_user.id; ORM CASCADE | Cuenta de usuario asociada. |
| permission_id | integer | No | Sin default ORM | FK → auth_permission.id; ORM CASCADE | Permiso Django asociado. |

UNIQUE conjunto: ('user', 'permission').

## AuditEvent — vivo y soporte

Tabla: `operations_auditevent`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| created_at | timestamp with time zone | No | ORM: fecha de creación | — | Fecha de creación del registro. |
| action | varchar(30) | No | Sin default ORM | Choices ORM [('login', 'Inicio de sesión'), ('logout', 'Cierre de sesión'), ('login_failed', 'Acceso rechazado'), ('user_created', 'Usuario creado'), ('user_updated', 'Usuario actualizado'), ('password_changed', 'Contraseña cambiada'), ('settings_updated', 'Configuración actualizada'), ('video_created', 'Video agregado'), ('video_updated', 'Video actualizado'), ('video_deleted', 'Video retirado'), ('analysis_queued', 'Análisis solicitado'), ('analysis_cancelled', 'Análisis cancelado'), ('zone_saved', 'Zona guardada'), ('zone_evaluated', 'Evaluación de zona solicitada'), ('zone_deleted', 'Zona eliminada'), ('alert_reviewed', 'Alerta revisada'), ('report_exported', 'Reporte PDF exportado'), ('simulation_changed', 'Simulación actualizada'), ('visit_registered', 'Visita registrada'), ('visit_closed', 'Salida de visita confirmada'), ('live_changed', 'Cámara en vivo actualizada')] | Tipo de acción auditada. |
| details | jsonb | No | dict | — | Detalles admitidos de la acción de auditoría. |
| actor_id | bigint | Sí | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Autor de la acción. |
| subject_id | bigint | Sí | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Usuario afectado por la acción. |

## DetectionFrame — histórico MP4

Tabla: `operations_detectionframe`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| timestamp_ms | bigint | No | Sin default ORM | — | Instante del MP4 en milisegundos. |
| boxes | jsonb | No | list | — | Cajas normalizadas con clase y confianza. |
| analysis_id | bigint | No | Sin default ORM | FK → operations_videoanalysis.id; ORM CASCADE | Análisis MP4 de referencia. |

Restricción: `<UniqueConstraint: fields=('analysis', 'timestamp_ms') name='analysis_frame_time'>`.

## EntryEvent — histórico MP4

Tabla: `operations_entryevent`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| track_id | integer | No | Sin default ORM | — | Identificador local del seguimiento en un análisis. |
| kind | varchar(12) | No | Sin default ORM | Choices ORM [('person', 'Persona'), ('vehicle', 'Vehículo')] | Categoría del objeto, evento o aviso. |
| timestamp_ms | bigint | No | Sin default ORM | — | Instante del MP4 en milisegundos. |
| initial_observation | boolean | No | False | — | El objeto ya estaba dentro al comenzar. |
| box | jsonb | No | Sin default ORM | — | Caja observada en el evento. |
| evaluation_id | bigint | No | Sin default ORM | FK → operations_zoneevaluation.id; ORM PROTECT | Revisión evaluada que originó la evidencia. |

Restricción: `<UniqueConstraint: fields=('evaluation', 'track_id', 'kind', 'timestamp_ms') name='entry_track_time'>`.

## Installation — vivo y soporte

Tabla: `operations_installation`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | smallint | No | 1 | PK | Identificador de la fila. |
| name | varchar(120) | No | 'Mi organización' | — | Nombre asignado a la entidad. |
| parking_name | varchar(120) | No | 'Estacionamiento principal' | — | Nombre del estacionamiento. |
| time_zone | varchar(50) | No | 'America/Santiago' | — | Zona horaria configurada. |
| updated_at | timestamp with time zone | No | ORM: fecha de guardado | — | Fecha de última actualización. |

Restricción: `<CheckConstraint: condition=(AND: ('id', 1)) name='single_installation'>`.

## LiveCamera — vivo y soporte

Tabla: `operations_livecamera`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | smallint | No | 1 | PK | Identificador de la fila. |
| name | varchar(120) | No | 'Cámara del celular' | — | Nombre asignado a la entidad. |
| endpoint | varchar(400) | No | Sin default ORM | — | Dirección configurada del emisor local. |
| is_enabled | boolean | No | True | — | Habilitación operativa de la fuente o zona. |
| desired | varchar(12) | No | 'stopped' | Choices ORM [('stopped', 'Detenida'), ('probe', 'Probar conexión'), ('running', 'Monitorear')] | Orden de operación solicitada al worker. |
| generation | integer | No | 0 | — | Generación de la cámara para descartar datos obsoletos. |
| revision | integer | No | 1 | — | Número de revisión de configuración o zona. |
| status | varchar(30) | No | 'Detenida' | — | Estado de trabajo o salud registrado. |
| reason | varchar(250) | No | Sin default ORM | — | Motivo del evento, estado o aviso. |
| received_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha de recepción de la última imagen. |
| result_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha del último resultado. |
| heartbeat_at | timestamp with time zone | Sí | Sin default ORM | — | Última señal del proceso. |
| image_seq | bigint | No | 0 | — | Secuencia de la imagen recibida. |
| result_seq | bigint | No | 0 | — | Secuencia de la imagen evaluada. |
| requested_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha de la solicitud de captura. |

Restricción: `<CheckConstraint: condition=(AND: ('id', 1)) name='single_live_camera'>`.

## LiveEvent — vivo y soporte

Tabla: `operations_liveevent`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| created_at | timestamp with time zone | No | now | — | Fecha de creación del registro. |
| zone_key | bigint | Sí | Sin default ORM | — | Identificador histórico de zona sin FK. |
| kind | varchar(30) | No | Sin default ORM | — | Categoría del objeto, evento o aviso. |
| reason | varchar(250) | No | Sin default ORM | — | Motivo del evento, estado o aviso. |
| session_id | bigint | No | Sin default ORM | FK → operations_livesession.id; ORM PROTECT | Sesión a la que pertenece el registro. |

## LiveExpiry — vivo y soporte

Tabla: `operations_liveexpiry`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| created_at | timestamp with time zone | No | now | — | Fecha de creación del registro. |
| reason | varchar(250) | No | Sin default ORM | — | Motivo del evento, estado o aviso. |
| acknowledged_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha de reconocimiento del aviso. |
| acknowledged_by_id | bigint | Sí | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Operador que reconoció el aviso. |
| stay_id | bigint | No | Sin default ORM | UNIQUE; FK → operations_livestay.id; ORM PROTECT | Estancia observada que origina como máximo un vencimiento. |

## LiveMapPlacement — vivo y soporte

Tabla: `operations_livemapplacement`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| x | double precision | No | Sin default ORM | — | Geometría esquemática del plano; no se usa como polígono de inferencia. |
| y | double precision | No | Sin default ORM | — | Geometría esquemática del plano; no se usa como polígono de inferencia. |
| width | double precision | No | Sin default ORM | — | Geometría esquemática del plano; no se usa como polígono de inferencia. |
| height | double precision | No | Sin default ORM | — | Geometría esquemática del plano; no se usa como polígono de inferencia. |
| angle | double precision | No | 0 | — | Atributo del modelo LiveMapPlacement. |
| accessible | boolean | No | False | — | Clasificación accesible del plano, distinta de ocupación. |
| revision | integer | No | 1 | — | Número de revisión de configuración o zona. |
| zone_id | bigint | Sí | Sin default ORM | UNIQUE; FK → operations_liveparkingzone.id; ORM PROTECT | Zona de la estancia o evaluación. |
| is_visitor | boolean | No | False | — | Clasificación como plaza para visitas. |
| name | varchar(100) | No | '' | — | Nombre asignado a la entidad. |
| vertices | jsonb | No | list | — | Geometría esquemática del plano; no se usa como polígono de inferencia. |

Restricción: `<CheckConstraint: condition=(AND: ('angle__gte', -180), ('angle__lte', 180), ('height__gte', 2), ('height__lte', 40), ('width__gte', 2), ('width__lte', 30), ('x__gte', 0), ('x__lte', 100), ('y__gte', 0), ('y__lte', 100)) name='live_map_normalized'>`.

Restricción: `<CheckConstraint: condition=(OR: ('accessible', False), ('is_visitor', False)) name='live_map_exclusive_kind'>`.

## LiveParkingZone — vivo y soporte

Tabla: `operations_liveparkingzone`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| name | varchar(100) | No | Sin default ORM | — | Nombre asignado a la entidad. |
| vertices | jsonb | No | list | — | Vértices normalizados del contorno. |
| is_enabled | boolean | No | True | — | Habilitación operativa de la fuente o zona. |
| is_visitor | boolean | No | False | — | Clasificación como plaza para visitas. |
| visitor_limit_seconds | integer | No | 7200 | — | Plazo configurado en segundos en la versión inspeccionada. |
| revision | integer | No | 1 | — | Número de revisión de configuración o zona. |
| camera_id | smallint | No | Sin default ORM | FK → operations_livecamera.id; ORM PROTECT | Cámara de la configuración o sesión. |

## LiveSession — vivo y soporte

Tabla: `operations_livesession`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| generation | integer | No | Sin default ORM | — | Generación de la cámara para descartar datos obsoletos. |
| started_at | timestamp with time zone | No | now | — | Fecha de inicio. |
| ended_at | timestamp with time zone | Sí | Sin default ORM | — | Fin registrado de la sesión o estancia. |
| zones | jsonb | No | list | — | Fotografía de configuración de zonas usada por la sesión. |
| states | jsonb | No | dict | — | Estados de plazas por clave en la sesión. |
| last_observed_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha de última observación válida. |
| gap_open | boolean | No | False | — | Indica un hueco de observación abierto. |
| camera_id | smallint | No | Sin default ORM | FK → operations_livecamera.id; ORM PROTECT | Cámara de la configuración o sesión. |
| created_by_id | bigint | No | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Usuario que creó el registro. |

Restricción: `<UniqueConstraint: fields=('camera', 'generation') name='live_generation_unique'>`.

## LiveStay — vivo y soporte

Tabla: `operations_livestay`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| zone_name | varchar(100) | No | Sin default ORM | — | Nombre de zona conservado en el snapshot. |
| started_at | timestamp with time zone | No | Sin default ORM | — | Fecha de inicio. |
| last_observed_at | timestamp with time zone | No | Sin default ORM | — | Fecha de última observación válida. |
| ended_at | timestamp with time zone | Sí | Sin default ORM | — | Fin registrado de la sesión o estancia. |
| uncertain | boolean | No | False | — | Marca de continuidad pendiente de comprobación. |
| limit_seconds | integer | Sí | Sin default ORM | — | Plazo capturado al iniciar esta estancia. |
| session_id | bigint | No | Sin default ORM | FK → operations_livesession.id; ORM PROTECT | Sesión a la que pertenece el registro. |
| zone_id | bigint | No | Sin default ORM | FK → operations_liveparkingzone.id; ORM PROTECT | Zona de la estancia o evaluación. |

Restricción: `<UniqueConstraint: fields=('session', 'zone') name='one_open_live_stay' condition=(AND: ('ended_at__isnull', True))>`.

## OperationalVisit — vivo y soporte

Tabla: `operations_operationalvisit`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| declared_name | varchar(120) | No | Sin default ORM | — | Nombre declarado por el operador. |
| phone | varchar(32) | No | Sin default ORM | — | Teléfono declarado con acceso restringido. |
| plate | varchar(20) | No | Sin default ORM | — | Matrícula declarada manualmente; no proviene de reconocimiento de imagen. |
| duration_seconds | integer | No | Sin default ORM | — | Plazo administrativo guardado en segundos. |
| started_at | timestamp with time zone | No | now | — | Fecha de inicio. |
| due_at | timestamp with time zone | No | Sin default ORM | — | Vencimiento administrativo calculado al registrar. |
| closed_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha real de confirmación de salida. |
| closed_by_id | bigint | Sí | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Operador que confirmó la salida. |
| registered_by_id | bigint | No | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Operador que registró el ingreso. |

Restricción: `<CheckConstraint: condition=(AND: ('duration_seconds__gte', 60), ('duration_seconds__lte', 604800)) name='operational_visit_duration'>`.

Restricción: `<CheckConstraint: condition=(AND: ('due_at__gt', F(started_at))) name='operational_visit_due'>`.

## OperationalVisitExpiry — vivo y soporte

Tabla: `operations_operationalvisitexpiry`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| created_at | timestamp with time zone | No | now | — | Fecha de creación del registro. |
| acknowledged_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha de reconocimiento del aviso. |
| acknowledged_by_id | bigint | Sí | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Operador que reconoció el aviso. |
| visit_id | bigint | No | Sin default ORM | UNIQUE; FK → operations_operationalvisit.id; ORM PROTECT | Visita que originó el aviso. |

## ParkingExpiry — histórico MP4

Tabla: `operations_parkingexpiry`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| zone_key | bigint | No | Sin default ORM | — | Identificador histórico de zona sin FK. |
| stay | integer | No | Sin default ORM | — | Número de estancia dentro de plaza y reproducción. |
| zone_name | varchar(100) | No | Sin default ORM | — | Nombre de zona conservado en el snapshot. |
| started_ms | bigint | No | Sin default ORM | — | Inicio de la estancia en el reloj MP4. |
| due_ms | bigint | No | Sin default ORM | — | Instante de vencimiento en el reloj del origen. |
| created_at | timestamp with time zone | No | ORM: fecha de creación | — | Fecha de creación del registro. |
| acknowledged_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha de reconocimiento del aviso. |
| acknowledged_by_id | bigint | Sí | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Operador que reconoció el aviso. |
| playback_id | bigint | No | Sin default ORM | FK → operations_parkingplayback.id; ORM CASCADE | Sesión del reproductor de plazas. |

Restricción: `<UniqueConstraint: fields=('playback', 'zone_key', 'stay') name='parking_expiry_stay'>`.

## ParkingPlayback — histórico MP4

Tabla: `operations_parkingplayback`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| created_at | timestamp with time zone | No | ORM: fecha de creación | — | Fecha de creación del registro. |
| mode | varchar(12) | No | Sin default ORM | Choices ORM [('detection', 'Detección MP4'), ('manual', 'Prueba manual')] | Origen de la sesión de reproducción. |
| speed | smallint | No | 1 | — | Factor del reloj de ensayo. |
| cursor_ms | bigint | No | 0 | — | Posición del reproductor en milisegundos. |
| clock_ms | bigint | No | 0 | — | Tiempo lógico acumulado en milisegundos. |
| version | integer | No | 0 | — | Versión para coordinar escrituras concurrentes. |
| zones | jsonb | No | list | — | Fotografía de configuración de zonas usada por la sesión. |
| timeline | jsonb | No | list | — | Cronología de cambios por muestra. |
| states | jsonb | No | dict | — | Estados de plazas por clave en la sesión. |
| analysis_id | bigint | Sí | Sin default ORM | FK → operations_videoanalysis.id; ORM SET_NULL | Análisis MP4 de referencia. |
| created_by_id | bigint | No | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Usuario que creó el registro. |
| source_id | bigint | No | Sin default ORM | FK → operations_videosource.id; ORM CASCADE | Fuente MP4 relacionada. |

## ParkingZone — histórico MP4

Tabla: `operations_parkingzone`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| name | varchar(100) | No | Sin default ORM | — | Nombre asignado a la entidad. |
| x | double precision | No | 10 | — | Desplazamiento horizontal en porcentaje. |
| y | double precision | No | 10 | — | Desplazamiento vertical en porcentaje. |
| width | double precision | No | 30 | — | Ancho del fotograma en píxeles. |
| height | double precision | No | 30 | — | Altura del fotograma en píxeles. |
| threshold_seconds | integer | No | 10 | — | Umbral de presencia en segundos. |
| is_enabled | boolean | No | True | — | Habilitación operativa de la fuente o zona. |
| revision | integer | No | 1 | — | Número de revisión de configuración o zona. |
| updated_at | timestamp with time zone | No | ORM: fecha de guardado | — | Fecha de última actualización. |
| source_id | bigint | No | Sin default ORM | FK → operations_videosource.id; ORM PROTECT | Fuente MP4 relacionada. |
| restriction_active | boolean | No | False | — | Restricción de uso habilitada para la zona. |
| rule | varchar(24) | No | 'presence' | Choices ORM [('presence', 'Presencia prolongada de vehículos'), ('restricted_vehicle', 'Vehículo en zona restringida (30 s)'), ('restricted_person', 'Persona en zona restringida (5 s)')] | Regla de evaluación de presencia o restricción. |
| vertices | jsonb | Sí | None | — | Vértices normalizados del contorno. |
| is_entry | boolean | No | False | — | Clasificación como zona de entrada. |
| is_parking | boolean | No | False | — | Clasificación como plaza de estacionamiento. |
| is_visitor | boolean | No | False | — | Clasificación como plaza para visitas. |
| visitor_limit_seconds | integer | No | 7200 | — | Plazo configurado en segundos en la versión inspeccionada. |

Restricción: `<UniqueConstraint: fields=('source', 'name') name='zone_source_name'>`.

## PresenceAlert — histórico MP4

Tabla: `operations_presencealert`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| start_ms | bigint | No | Sin default ORM | — | Inicio del intervalo observado en el MP4. |
| end_ms | bigint | No | Sin default ORM | — | Fin del intervalo observado en el MP4. |
| state | varchar(12) | No | 'pending' | Choices ORM [('pending', 'Pendiente'), ('confirmed', 'Confirmada'), ('dismissed', 'Descartada')] | Estado operativo o de revisión. |
| created_at | timestamp with time zone | No | ORM: fecha de creación | — | Fecha de creación del registro. |
| reviewed_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha de revisión humana. |
| note | varchar(500) | No | Sin default ORM | — | Motivo aportado en la revisión humana. |
| reviewed_by_id | bigint | Sí | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Usuario que decidió en la revisión. |
| evaluation_id | bigint | No | Sin default ORM | FK → operations_zoneevaluation.id; ORM PROTECT | Revisión evaluada que originó la evidencia. |

Restricción: `<UniqueConstraint: fields=('evaluation', 'start_ms') name='alert_evaluation_start'>`.

## ProcessingAlert — histórico MP4

Tabla: `operations_processingalert`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| kind | varchar(12) | No | Sin default ORM | Choices ORM [('stalled', 'Procesamiento sin resultados'), ('failed', 'Error al analizar video')] | Categoría del objeto, evento o aviso. |
| reason | varchar(300) | No | Sin default ORM | — | Motivo del evento, estado o aviso. |
| created_at | timestamp with time zone | No | ORM: fecha de creación | — | Fecha de creación del registro. |
| resolved_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha de resolución registrada. |
| acknowledged_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha de reconocimiento del aviso. |
| acknowledged_by_id | bigint | Sí | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Operador que reconoció el aviso. |
| analysis_id | bigint | No | Sin default ORM | FK → operations_videoanalysis.id; ORM PROTECT | Análisis MP4 de referencia. |

Restricción: `<UniqueConstraint: fields=('analysis', 'kind') name='processing_alert_once'>`.

## SimulationSession — histórico MP4

Tabla: `operations_simulationsession`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| created_at | timestamp with time zone | No | ORM: fecha de creación | — | Fecha de creación del registro. |
| position_ms | bigint | No | 0 | — | Posición persistida del reloj de visitas. |
| anchor_at | timestamp with time zone | No | now | — | Ancla de tiempo real del reloj de simulación. |
| running | boolean | No | False | — | Reloj de simulación en marcha. |
| archived | boolean | No | False | — | Indica si la sesión fue archivada. |
| version | integer | No | 1 | — | Versión para coordinar escrituras concurrentes. |
| analysis_id | bigint | No | Sin default ORM | FK → operations_videoanalysis.id; ORM PROTECT | Análisis MP4 de referencia. |
| created_by_id | bigint | No | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Usuario que creó el registro. |

Restricción: `<UniqueConstraint: fields=('analysis',) name='one_active_simulation' condition=(AND: ('archived', False))>`.

## SimulationSession_evaluations — histórico MP4

Tabla: `operations_simulationsession_evaluations`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| simulationsession_id | bigint | No | Sin default ORM | FK → operations_simulationsession.id; ORM CASCADE | Sesión de entrada fijada en la tabla intermedia. |
| zoneevaluation_id | bigint | No | Sin default ORM | FK → operations_zoneevaluation.id; ORM CASCADE | Evaluación fijada en la tabla intermedia. |

UNIQUE conjunto: ('simulationsession', 'zoneevaluation').

## VideoAnalysis — histórico MP4

Tabla: `operations_videoanalysis`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| status | varchar(12) | No | 'queued' | Choices ORM [('queued', 'En cola'), ('running', 'Analizando'), ('completed', 'Completado'), ('failed', 'Error de análisis'), ('cancelled', 'Cancelado')] | Estado de trabajo o salud registrado. |
| created_at | timestamp with time zone | No | ORM: fecha de creación | — | Fecha de creación del registro. |
| started_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha de inicio. |
| finished_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha de término de la ejecución. |
| progress | smallint | No | 0 | — | Porcentaje de avance. |
| samples | integer | No | 0 | — | Cantidad de muestras procesadas. |
| processed_ms | bigint | No | 0 | — | Posición hasta la que se procesó el MP4. |
| duration_ms | bigint | No | 0 | — | Duración del archivo en milisegundos. |
| width | integer | No | 0 | — | Ancho del fotograma en píxeles. |
| height | integer | No | 0 | — | Altura del fotograma en píxeles. |
| model_name | varchar(100) | No | 'yolo26s.pt' | — | Nombre de los pesos utilizados. |
| model_sha256 | varchar(64) | No | Sin default ORM | — | Huella de los pesos. |
| engine_version | varchar(40) | No | Sin default ORM | — | Versión del motor de análisis. |
| device | varchar(120) | No | Sin default ORM | — | Dispositivo utilizado para inferencia. |
| confidence | double precision | No | 0.35 | — | Umbral de confianza configurado. |
| sample_fps | smallint | No | 5 | — | Frecuencia de muestreo configurada por segundo. |
| error | varchar(300) | No | Sin default ORM | — | Motivo de fallo disponible. |
| requested_by_id | bigint | Sí | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Usuario que solicitó el análisis. |
| source_id | bigint | No | Sin default ORM | FK → operations_videosource.id; ORM CASCADE | Fuente MP4 relacionada. |
| image_size | smallint | No | 1280 | — | Tamaño de entrada de inferencia. |
| detected_classes | jsonb | No | list | — | Clases que evaluó el modelo. |
| result_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha del último resultado. |
| tracking_enabled | boolean | No | False | — | Seguimiento utilizado en el análisis. |

Restricción: `<UniqueConstraint: fields=('source',) name='one_active_analysis_per_video' condition=(AND: ('status__in', ['queued', 'running']))>`.

Restricción: `<CheckConstraint: condition=(AND: ('progress__lte', 100)) name='analysis_progress_max'>`.

## VideoSource — histórico MP4

Tabla: `operations_videosource`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| name | varchar(120) | No | Sin default ORM | — | Nombre asignado a la entidad. |
| location | varchar(160) | No | Sin default ORM | — | Ubicación declarada de la fuente. |
| video | varchar(100) | No | Sin default ORM | — | Ruta privada del MP4. |
| size | bigint | No | Sin default ORM | — | Tamaño del archivo en bytes. |
| is_enabled | boolean | No | True | — | Habilitación operativa de la fuente o zona. |
| created_at | timestamp with time zone | No | ORM: fecha de creación | — | Fecha de creación del registro. |
| created_by_id | bigint | No | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Usuario que creó el registro. |

## VisionWorker — histórico MP4

Tabla: `operations_visionworker`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| name | varchar(30) | No | 'local' | PK | Nombre asignado a la entidad. |
| heartbeat_at | timestamp with time zone | No | Sin default ORM | — | Última señal del proceso. |
| is_running | boolean | No | False | — | Indicador de procesador activo. |

## Visit — histórico MP4

Tabla: `operations_visit`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| duration_seconds | integer | No | Sin default ORM | — | Plazo administrativo guardado en segundos. |
| due_ms | bigint | No | Sin default ORM | — | Instante de vencimiento en el reloj del origen. |
| created_at | timestamp with time zone | No | ORM: fecha de creación | — | Fecha de creación del registro. |
| closed_ms | bigint | Sí | Sin default ORM | — | Posición del MP4 de la salida confirmada. |
| closed_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha real de confirmación de salida. |
| closed_by_id | bigint | Sí | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Operador que confirmó la salida. |
| entry_id | bigint | No | Sin default ORM | FK → operations_entryevent.id; ORM PROTECT | Evento de ingreso seleccionado. |
| registered_by_id | bigint | No | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Operador que registró el ingreso. |
| session_id | bigint | No | Sin default ORM | FK → operations_simulationsession.id; ORM PROTECT | Sesión a la que pertenece el registro. |

Restricción: `<UniqueConstraint: fields=('session', 'entry') name='visit_session_entry'>`.

Restricción: `<CheckConstraint: condition=(AND: ('duration_seconds__gt', 0)) name='visit_positive_duration'>`.

## VisitAlert — histórico MP4

Tabla: `operations_visitalert`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| observed_ms | bigint | No | Sin default ORM | — | Posición MP4 cuando se registró el aviso. |
| created_at | timestamp with time zone | No | ORM: fecha de creación | — | Fecha de creación del registro. |
| acknowledged_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha de reconocimiento del aviso. |
| acknowledged_by_id | bigint | Sí | Sin default ORM | FK → accounts_user.id; ORM PROTECT | Operador que reconoció el aviso. |
| visit_id | bigint | No | Sin default ORM | UNIQUE; FK → operations_visit.id; ORM PROTECT | Visita que originó el aviso. |

## ZoneEvaluation — histórico MP4

Tabla: `operations_zoneevaluation`.

| Campo | PostgreSQL / tamaño | NULL | Default ORM | Clave / regla | Significado |
|---|---|---|---|---|---|
| id | bigint | No | IDENTITY PostgreSQL | PK | Identificador de la fila. |
| revision | integer | No | Sin default ORM | — | Número de revisión de configuración o zona. |
| zone_name | varchar(100) | No | Sin default ORM | — | Nombre de zona conservado en el snapshot. |
| bounds | jsonb | No | Sin default ORM | — | Envolvente normalizada de la geometría evaluada. |
| threshold_seconds | integer | No | Sin default ORM | — | Umbral de presencia en segundos. |
| status | varchar(12) | No | 'queued' | Choices ORM [('queued', 'En cola'), ('running', 'Analizando'), ('completed', 'Completado'), ('failed', 'Error de análisis'), ('cancelled', 'Cancelado')] | Estado de trabajo o salud registrado. |
| created_at | timestamp with time zone | No | ORM: fecha de creación | — | Fecha de creación del registro. |
| finished_at | timestamp with time zone | Sí | Sin default ORM | — | Fecha de término de la ejecución. |
| samples | integer | No | 0 | — | Cantidad de muestras procesadas. |
| positive_samples | integer | No | 0 | — | Muestras con presencia en la zona. |
| longest_ms | bigint | No | 0 | — | Mayor intervalo de presencia observado. |
| error | varchar(300) | No | Sin default ORM | — | Motivo de fallo disponible. |
| analysis_id | bigint | No | Sin default ORM | FK → operations_videoanalysis.id; ORM PROTECT | Análisis MP4 de referencia. |
| zone_id | bigint | No | Sin default ORM | FK → operations_parkingzone.id; ORM PROTECT | Zona de la estancia o evaluación. |
| rule | varchar(24) | No | 'presence' | Choices ORM [('presence', 'Presencia prolongada de vehículos'), ('restricted_vehicle', 'Vehículo en zona restringida (30 s)'), ('restricted_person', 'Persona en zona restringida (5 s)')] | Regla de evaluación de presencia o restricción. |
| vertices | jsonb | Sí | None | — | Vértices normalizados del contorno. |
| alerts_enabled | boolean | No | True | — | Habilitación de avisos en esta revisión. |
| is_entry | boolean | No | False | — | Clasificación como zona de entrada. |

Restricción: `<UniqueConstraint: fields=('zone', 'analysis', 'revision') name='zone_analysis_revision'>`.
