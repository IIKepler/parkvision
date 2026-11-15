# Diccionario de datos de ParkVision

La primera parte describe tablas de dominio y acceso de las apps accounts y operations, incluidas sus tablas intermedias. Se obtuvo del estado de migraciones Django hasta accounts 0001 y operations 0014 con el backend PostgreSQL. Las tablas internas del framework quedan fuera del modelo de negocio. Los defaults indicados son de creación en el ORM, salvo identidad generada por PostgreSQL. «—» significa sin default declarado. Un campo opcional de formulario puede seguir siendo NOT NULL en SQL.

## accounts_loginthrottle · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| key | Clave de control de intentos de acceso. | varchar(64) | no | — | PK |
| failures | Intentos fallidos de acceso. | integer | no | 0 | CHECK ≥ 0 |
| blocked_until | Fin del bloqueo temporal de acceso. | timestamp with time zone | sí | — | — |
| updated_at | Fecha de última actualización. | timestamp with time zone | no | ORM al guardar | — |

## accounts_user · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| password | Hash de contraseña administrado por Django. | varchar(128) | no | — | — |
| last_login | Fecha del último acceso de la cuenta. | timestamp with time zone | sí | — | — |
| is_superuser | Marca de superusuario de Django. | boolean | no | False | — |
| username | Identificador de inicio de sesión. | varchar(150) | no | — | UNIQUE |
| first_name | Nombre de la cuenta. | varchar(150) | no | — | — |
| last_name | Apellido de la cuenta. | varchar(150) | no | — | — |
| email | Correo de la cuenta. | varchar(254) | no | — | — |
| is_staff | Acceso administrativo de Django. | boolean | no | False | — |
| is_active | Habilitación de la cuenta. | boolean | no | True | — |
| date_joined | Fecha de alta de la cuenta. | timestamp with time zone | no | now | — |
| role | Rol operativo de la cuenta. | varchar(10) | no | 'guard' | Opciones ORM: admin, guard |

Restricción de tabla: <CheckConstraint: condition=(AND: ('role__in', ['admin', 'guard'])) name='user_valid_role'>.

Restricción de tabla: <UniqueConstraint: expressions=(Lower(F(username)),) name='user_username_case_insensitive'>.

## accounts_user_groups · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| user_id | Cuenta de usuario asociada. | bigint | no | — | FK → accounts_user.id |
| group_id | Grupo de permisos de Django. | integer | no | — | FK → auth_group.id |

Unicidad conjunta: user, group.

## accounts_user_user_permissions · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| user_id | Cuenta de usuario asociada. | bigint | no | — | FK → accounts_user.id |
| permission_id | Permiso Django asociado. | integer | no | — | FK → auth_permission.id |

Unicidad conjunta: user, permission.

## operations_auditevent · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| created_at | Fecha de creación del registro. | timestamp with time zone | no | ORM al crear | — |
| action | Tipo de acción auditada. | varchar(30) | no | — | Opciones ORM: login, logout, login_failed, user_created, user_updated, password_changed, settings_updated, video_created, video_updated, video_deleted, analysis_queued, analysis_cancelled, zone_saved, zone_evaluated, zone_deleted, alert_reviewed, report_exported, simulation_changed, visit_registered, visit_closed, live_changed |
| details | Detalles admitidos de la acción de auditoría. | jsonb | no | dict | — |
| actor_id | Autor de la acción. | bigint | sí | — | FK → accounts_user.id |
| subject_id | Usuario afectado por la acción. | bigint | sí | — | FK → accounts_user.id |

La migración 0002 añade un trigger que rechaza UPDATE y DELETE.

## operations_detectionframe · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| timestamp_ms | Instante del MP4 en milisegundos. | bigint | no | — | CHECK ≥ 0 |
| boxes | Cajas normalizadas con clase y confianza. | jsonb | no | list | — |
| analysis_id | Análisis MP4 de referencia. | bigint | no | — | FK → operations_videoanalysis.id |

Restricción de tabla: <UniqueConstraint: fields=('analysis', 'timestamp_ms') name='analysis_frame_time'>.

## operations_entryevent · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| track_id | Identificador local del seguimiento en un análisis. | integer | no | — | CHECK ≥ 0 |
| kind | Categoría del objeto, evento o aviso. | varchar(12) | no | — | Opciones ORM: person, vehicle |
| timestamp_ms | Instante del MP4 en milisegundos. | bigint | no | — | CHECK ≥ 0 |
| initial_observation | El objeto ya estaba dentro al comenzar. | boolean | no | False | — |
| box | Caja observada en el evento. | jsonb | no | — | — |
| evaluation_id | Revisión evaluada que originó la evidencia. | bigint | no | — | FK → operations_zoneevaluation.id |

Restricción de tabla: <UniqueConstraint: fields=('evaluation', 'track_id', 'kind', 'timestamp_ms') name='entry_track_time'>.

## operations_installation · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | smallint | no | 1 | PK, CHECK ≥ 0 |
| name | Nombre asignado a la entidad. | varchar(120) | no | 'Mi organización' | — |
| parking_name | Nombre del estacionamiento. | varchar(120) | no | 'Estacionamiento principal' | — |
| time_zone | Zona horaria configurada. | varchar(50) | no | 'America/Santiago' | — |
| updated_at | Fecha de última actualización. | timestamp with time zone | no | ORM al guardar | — |

Restricción de tabla: <CheckConstraint: condition=(AND: ('id', 1)) name='single_installation'>.

## operations_livecamera · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | smallint | no | 1 | PK, CHECK ≥ 0 |
| name | Nombre asignado a la entidad. | varchar(120) | no | 'Cámara del celular' | — |
| endpoint | Dirección configurada del emisor local. | varchar(400) | no | — | — |
| is_enabled | Habilitación operativa de la fuente o zona. | boolean | no | True | — |
| desired | Orden de operación solicitada al worker. | varchar(12) | no | 'stopped' | Opciones ORM: stopped, probe, running |
| generation | Generación de la cámara para descartar datos obsoletos. | integer | no | 0 | CHECK ≥ 0 |
| revision | Número de revisión de configuración o zona. | integer | no | 1 | CHECK ≥ 0 |
| status | Estado de trabajo o salud registrado. | varchar(30) | no | 'Detenida' | — |
| reason | Motivo del evento, estado o aviso. | varchar(250) | no | — | — |
| received_at | Fecha de recepción de la última imagen. | timestamp with time zone | sí | — | — |
| result_at | Fecha del último resultado. | timestamp with time zone | sí | — | — |
| heartbeat_at | Última señal del proceso. | timestamp with time zone | sí | — | — |
| image_seq | Secuencia de la imagen recibida. | bigint | no | 0 | CHECK ≥ 0 |
| result_seq | Secuencia de la imagen evaluada. | bigint | no | 0 | CHECK ≥ 0 |
| requested_at | Fecha de la solicitud de captura. | timestamp with time zone | sí | — | — |

Restricción de tabla: <CheckConstraint: condition=(AND: ('id', 1)) name='single_live_camera'>.

## operations_liveevent · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| created_at | Fecha de creación del registro. | timestamp with time zone | no | now | — |
| zone_key | Identificador histórico de zona sin FK. | bigint | sí | — | CHECK ≥ 0 |
| kind | Categoría del objeto, evento o aviso. | varchar(30) | no | — | — |
| reason | Motivo del evento, estado o aviso. | varchar(250) | no | — | — |
| session_id | Sesión a la que pertenece el registro. | bigint | no | — | FK → operations_livesession.id |

## operations_liveexpiry · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| created_at | Fecha de creación del registro. | timestamp with time zone | no | now | — |
| reason | Motivo del evento, estado o aviso. | varchar(250) | no | — | — |
| acknowledged_at | Fecha de reconocimiento del aviso. | timestamp with time zone | sí | — | — |
| acknowledged_by_id | Operador que reconoció el aviso. | bigint | sí | — | FK → accounts_user.id |
| stay_id | Estancia en vivo que originó el vencimiento. | bigint | no | — | UNIQUE, FK → operations_livestay.id |

## operations_liveparkingzone · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| name | Nombre asignado a la entidad. | varchar(100) | no | — | — |
| vertices | Vértices normalizados del contorno. | jsonb | no | list | — |
| is_enabled | Habilitación operativa de la fuente o zona. | boolean | no | True | — |
| is_visitor | Clasificación como plaza para visitas. | boolean | no | False | — |
| visitor_limit_seconds | Plazo configurado en segundos en la versión inspeccionada. | integer | no | 7200 | CHECK ≥ 0 |
| revision | Número de revisión de configuración o zona. | integer | no | 1 | CHECK ≥ 0 |
| camera_id | Cámara de la configuración o sesión. | smallint | no | — | FK → operations_livecamera.id |

## operations_livesession · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| generation | Generación de la cámara para descartar datos obsoletos. | integer | no | — | CHECK ≥ 0 |
| started_at | Fecha de inicio. | timestamp with time zone | no | now | — |
| ended_at | Fin registrado de la sesión o estancia. | timestamp with time zone | sí | — | — |
| zones | Fotografía de configuración de zonas usada por la sesión. | jsonb | no | list | — |
| states | Estados de plazas por clave en la sesión. | jsonb | no | dict | — |
| last_observed_at | Fecha de última observación válida. | timestamp with time zone | sí | — | — |
| gap_open | Indica un hueco de observación abierto. | boolean | no | False | — |
| camera_id | Cámara de la configuración o sesión. | smallint | no | — | FK → operations_livecamera.id |
| created_by_id | Usuario que creó el registro. | bigint | no | — | FK → accounts_user.id |

Restricción de tabla: <UniqueConstraint: fields=('camera', 'generation') name='live_generation_unique'>.

## operations_livestay · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| zone_name | Nombre de zona conservado en el snapshot. | varchar(100) | no | — | — |
| started_at | Fecha de inicio. | timestamp with time zone | no | — | — |
| last_observed_at | Fecha de última observación válida. | timestamp with time zone | no | — | — |
| ended_at | Fin registrado de la sesión o estancia. | timestamp with time zone | sí | — | — |
| uncertain | Marca de continuidad pendiente de comprobación. | boolean | no | False | — |
| limit_seconds | Plazo capturado al iniciar esta estancia. | integer | sí | — | CHECK ≥ 0 |
| session_id | Sesión a la que pertenece el registro. | bigint | no | — | FK → operations_livesession.id |
| zone_id | Zona de la estancia o evaluación. | bigint | no | — | FK → operations_liveparkingzone.id |

Restricción de tabla: <UniqueConstraint: fields=('session', 'zone') name='one_open_live_stay' condition=(AND: ('ended_at__isnull', True))>.

## operations_parkingexpiry · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| zone_key | Identificador histórico de zona sin FK. | bigint | no | — | CHECK ≥ 0 |
| stay | Número de estancia dentro de plaza y reproducción. | integer | no | — | CHECK ≥ 0 |
| zone_name | Nombre de zona conservado en el snapshot. | varchar(100) | no | — | — |
| started_ms | Inicio de la estancia en el reloj MP4. | bigint | no | — | CHECK ≥ 0 |
| due_ms | Instante de vencimiento en el reloj del origen. | bigint | no | — | CHECK ≥ 0 |
| created_at | Fecha de creación del registro. | timestamp with time zone | no | ORM al crear | — |
| acknowledged_at | Fecha de reconocimiento del aviso. | timestamp with time zone | sí | — | — |
| acknowledged_by_id | Operador que reconoció el aviso. | bigint | sí | — | FK → accounts_user.id |
| playback_id | Sesión del reproductor de plazas. | bigint | no | — | FK → operations_parkingplayback.id |

Restricción de tabla: <UniqueConstraint: fields=('playback', 'zone_key', 'stay') name='parking_expiry_stay'>.

## operations_parkingplayback · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| created_at | Fecha de creación del registro. | timestamp with time zone | no | ORM al crear | — |
| mode | Origen de la sesión de reproducción. | varchar(12) | no | — | Opciones ORM: detection, manual |
| speed | Factor del reloj de ensayo. | smallint | no | 1 | CHECK ≥ 0 |
| cursor_ms | Posición del reproductor en milisegundos. | bigint | no | 0 | CHECK ≥ 0 |
| clock_ms | Tiempo lógico acumulado en milisegundos. | bigint | no | 0 | CHECK ≥ 0 |
| version | Versión para coordinar escrituras concurrentes. | integer | no | 0 | CHECK ≥ 0 |
| zones | Fotografía de configuración de zonas usada por la sesión. | jsonb | no | list | — |
| timeline | Cronología de cambios por muestra. | jsonb | no | list | — |
| states | Estados de plazas por clave en la sesión. | jsonb | no | dict | — |
| analysis_id | Análisis MP4 de referencia. | bigint | sí | — | FK → operations_videoanalysis.id |
| created_by_id | Usuario que creó el registro. | bigint | no | — | FK → accounts_user.id |
| source_id | Fuente MP4 relacionada. | bigint | no | — | FK → operations_videosource.id |

## operations_parkingzone · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| name | Nombre asignado a la entidad. | varchar(100) | no | — | — |
| x | Desplazamiento horizontal en porcentaje. | double precision | no | 10 | — |
| y | Desplazamiento vertical en porcentaje. | double precision | no | 10 | — |
| width | Ancho normalizado de la zona (%). | double precision | no | 30 | — |
| height | Alto normalizado de la zona (%). | double precision | no | 30 | — |
| threshold_seconds | Umbral de presencia en segundos. | integer | no | 10 | CHECK ≥ 0 |
| is_enabled | Habilitación operativa de la fuente o zona. | boolean | no | True | — |
| revision | Número de revisión de configuración o zona. | integer | no | 1 | CHECK ≥ 0 |
| updated_at | Fecha de última actualización. | timestamp with time zone | no | ORM al guardar | — |
| source_id | Fuente MP4 relacionada. | bigint | no | — | FK → operations_videosource.id |
| restriction_active | Restricción de uso habilitada para la zona. | boolean | no | False | — |
| rule | Regla de evaluación de presencia o restricción. | varchar(24) | no | 'presence' | Opciones ORM: presence, restricted_vehicle, restricted_person |
| vertices | Vértices normalizados del contorno. | jsonb | sí | None | — |
| is_entry | Clasificación como zona de entrada. | boolean | no | False | — |
| is_parking | Clasificación como plaza de estacionamiento. | boolean | no | False | — |
| is_visitor | Clasificación como plaza para visitas. | boolean | no | False | — |
| visitor_limit_seconds | Plazo configurado en segundos en la versión inspeccionada. | integer | no | 7200 | CHECK ≥ 0 |

Restricción de tabla: <UniqueConstraint: fields=('source', 'name') name='zone_source_name'>.

## operations_presencealert · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| start_ms | Inicio del intervalo observado en el MP4. | bigint | no | — | CHECK ≥ 0 |
| end_ms | Fin del intervalo observado en el MP4. | bigint | no | — | CHECK ≥ 0 |
| state | Estado operativo o de revisión. | varchar(12) | no | 'pending' | Opciones ORM: pending, confirmed, dismissed |
| created_at | Fecha de creación del registro. | timestamp with time zone | no | ORM al crear | — |
| reviewed_at | Fecha de revisión humana. | timestamp with time zone | sí | — | — |
| note | Motivo aportado en la revisión humana. | varchar(500) | no | — | — |
| reviewed_by_id | Usuario que decidió en la revisión. | bigint | sí | — | FK → accounts_user.id |
| evaluation_id | Revisión evaluada que originó la evidencia. | bigint | no | — | FK → operations_zoneevaluation.id |

Restricción de tabla: <UniqueConstraint: fields=('evaluation', 'start_ms') name='alert_evaluation_start'>.

## operations_processingalert · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| kind | Categoría del objeto, evento o aviso. | varchar(12) | no | — | Opciones ORM: stalled, failed |
| reason | Motivo del evento, estado o aviso. | varchar(300) | no | — | — |
| created_at | Fecha de creación del registro. | timestamp with time zone | no | ORM al crear | — |
| resolved_at | Fecha de resolución registrada. | timestamp with time zone | sí | — | — |
| acknowledged_at | Fecha de reconocimiento del aviso. | timestamp with time zone | sí | — | — |
| acknowledged_by_id | Operador que reconoció el aviso. | bigint | sí | — | FK → accounts_user.id |
| analysis_id | Análisis MP4 de referencia. | bigint | no | — | FK → operations_videoanalysis.id |

Restricción de tabla: <UniqueConstraint: fields=('analysis', 'kind') name='processing_alert_once'>.

## operations_simulationsession · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| created_at | Fecha de creación del registro. | timestamp with time zone | no | ORM al crear | — |
| position_ms | Posición persistida del reloj de visitas. | bigint | no | 0 | CHECK ≥ 0 |
| anchor_at | Ancla de tiempo real del reloj de simulación. | timestamp with time zone | no | now | — |
| running | Reloj de simulación en marcha. | boolean | no | False | — |
| archived | Indica si la sesión fue archivada. | boolean | no | False | — |
| version | Versión para coordinar escrituras concurrentes. | integer | no | 1 | CHECK ≥ 0 |
| analysis_id | Análisis MP4 de referencia. | bigint | no | — | FK → operations_videoanalysis.id |
| created_by_id | Usuario que creó el registro. | bigint | no | — | FK → accounts_user.id |

Restricción de tabla: <UniqueConstraint: fields=('analysis',) name='one_active_simulation' condition=(AND: ('archived', False))>.

## operations_simulationsession_evaluations · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| simulationsession_id | Sesión de entrada fijada en la tabla intermedia. | bigint | no | — | FK → operations_simulationsession.id |
| zoneevaluation_id | Evaluación fijada en la tabla intermedia. | bigint | no | — | FK → operations_zoneevaluation.id |

Unicidad conjunta: simulationsession, zoneevaluation.

## operations_videoanalysis · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| status | Estado de trabajo o salud registrado. | varchar(12) | no | 'queued' | Opciones ORM: queued, running, completed, failed, cancelled |
| created_at | Fecha de creación del registro. | timestamp with time zone | no | ORM al crear | — |
| started_at | Fecha de inicio. | timestamp with time zone | sí | — | — |
| finished_at | Fecha de término de la ejecución. | timestamp with time zone | sí | — | — |
| progress | Porcentaje de avance. | smallint | no | 0 | CHECK ≥ 0 |
| samples | Cantidad de muestras procesadas. | integer | no | 0 | CHECK ≥ 0 |
| processed_ms | Posición hasta la que se procesó el MP4. | bigint | no | 0 | CHECK ≥ 0 |
| duration_ms | Duración del archivo en milisegundos. | bigint | no | 0 | CHECK ≥ 0 |
| width | Ancho del fotograma en píxeles. | integer | no | 0 | CHECK ≥ 0 |
| height | Altura del fotograma en píxeles. | integer | no | 0 | CHECK ≥ 0 |
| model_name | Nombre de los pesos utilizados. | varchar(100) | no | 'yolo26s.pt' | — |
| model_sha256 | Huella de los pesos. | varchar(64) | no | — | — |
| engine_version | Versión del motor de análisis. | varchar(40) | no | — | — |
| device | Dispositivo utilizado para inferencia. | varchar(120) | no | — | — |
| confidence | Umbral de confianza configurado. | double precision | no | 0.35 | — |
| sample_fps | Frecuencia de muestreo configurada por segundo. | smallint | no | 5 | CHECK ≥ 0 |
| error | Motivo de fallo disponible. | varchar(300) | no | — | — |
| requested_by_id | Usuario que solicitó el análisis. | bigint | sí | — | FK → accounts_user.id |
| source_id | Fuente MP4 relacionada. | bigint | no | — | FK → operations_videosource.id |
| image_size | Tamaño de entrada de inferencia. | smallint | no | 1280 | CHECK ≥ 0 |
| detected_classes | Clases que evaluó el modelo. | jsonb | no | list | — |
| result_at | Fecha del último resultado. | timestamp with time zone | sí | — | — |
| tracking_enabled | Seguimiento utilizado en el análisis. | boolean | no | False | — |

Restricción de tabla: <UniqueConstraint: fields=('source',) name='one_active_analysis_per_video' condition=(AND: ('status__in', ['queued', 'running']))>.

Restricción de tabla: <CheckConstraint: condition=(AND: ('progress__lte', 100)) name='analysis_progress_max'>.

## operations_videosource · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| name | Nombre asignado a la entidad. | varchar(120) | no | — | — |
| location | Ubicación declarada de la fuente. | varchar(160) | no | — | — |
| video | Ruta privada del MP4. | varchar(100) | no | — | — |
| size | Tamaño del archivo en bytes. | bigint | no | — | CHECK ≥ 0 |
| is_enabled | Habilitación operativa de la fuente o zona. | boolean | no | True | — |
| created_at | Fecha de creación del registro. | timestamp with time zone | no | ORM al crear | — |
| created_by_id | Usuario que creó el registro. | bigint | no | — | FK → accounts_user.id |

## operations_visionworker · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| name | Nombre asignado a la entidad. | varchar(30) | no | 'local' | PK |
| heartbeat_at | Última señal del proceso. | timestamp with time zone | no | — | — |
| is_running | Indicador de procesador activo. | boolean | no | False | — |

## operations_visit · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| duration_seconds | Plazo administrativo guardado en segundos. | integer | no | — | CHECK ≥ 0 |
| due_ms | Instante de vencimiento en el reloj del origen. | bigint | no | — | CHECK ≥ 0 |
| created_at | Fecha de creación del registro. | timestamp with time zone | no | ORM al crear | — |
| closed_ms | Posición del MP4 de la salida confirmada. | bigint | sí | — | CHECK ≥ 0 |
| closed_at | Fecha real de confirmación de salida. | timestamp with time zone | sí | — | — |
| closed_by_id | Operador que confirmó la salida. | bigint | sí | — | FK → accounts_user.id |
| entry_id | Evento de ingreso seleccionado. | bigint | no | — | FK → operations_entryevent.id |
| registered_by_id | Operador que registró el ingreso. | bigint | no | — | FK → accounts_user.id |
| session_id | Sesión a la que pertenece el registro. | bigint | no | — | FK → operations_simulationsession.id |

Restricción de tabla: <UniqueConstraint: fields=('session', 'entry') name='visit_session_entry'>.

Restricción de tabla: <CheckConstraint: condition=(AND: ('duration_seconds__gt', 0)) name='visit_positive_duration'>.

## operations_visitalert · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| observed_ms | Posición MP4 cuando se registró el aviso. | bigint | no | — | CHECK ≥ 0 |
| created_at | Fecha de creación del registro. | timestamp with time zone | no | ORM al crear | — |
| acknowledged_at | Fecha de reconocimiento del aviso. | timestamp with time zone | sí | — | — |
| acknowledged_by_id | Operador que reconoció el aviso. | bigint | sí | — | FK → accounts_user.id |
| visit_id | Visita que originó el aviso. | bigint | no | — | UNIQUE, FK → operations_visit.id |

## operations_zoneevaluation · existente

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de la fila. | bigint | no | IDENTITY | PK |
| revision | Número de revisión de configuración o zona. | integer | no | — | CHECK ≥ 0 |
| zone_name | Nombre de zona conservado en el snapshot. | varchar(100) | no | — | — |
| bounds | Envolvente normalizada de la geometría evaluada. | jsonb | no | — | — |
| threshold_seconds | Umbral de presencia en segundos. | integer | no | — | CHECK ≥ 0 |
| status | Estado de trabajo o salud registrado. | varchar(12) | no | 'queued' | Opciones ORM: queued, running, completed, failed, cancelled |
| created_at | Fecha de creación del registro. | timestamp with time zone | no | ORM al crear | — |
| finished_at | Fecha de término de la ejecución. | timestamp with time zone | sí | — | — |
| samples | Cantidad de muestras procesadas. | integer | no | 0 | CHECK ≥ 0 |
| positive_samples | Muestras con presencia en la zona. | integer | no | 0 | CHECK ≥ 0 |
| longest_ms | Mayor intervalo de presencia observado. | bigint | no | 0 | CHECK ≥ 0 |
| error | Motivo de fallo disponible. | varchar(300) | no | — | — |
| analysis_id | Análisis MP4 de referencia. | bigint | no | — | FK → operations_videoanalysis.id |
| zone_id | Zona de la estancia o evaluación. | bigint | no | — | FK → operations_parkingzone.id |
| rule | Regla de evaluación de presencia o restricción. | varchar(24) | no | 'presence' | Opciones ORM: presence, restricted_vehicle, restricted_person |
| vertices | Vértices normalizados del contorno. | jsonb | sí | None | — |
| alerts_enabled | Habilitación de avisos en esta revisión. | boolean | no | True | — |
| is_entry | Clasificación como zona de entrada. | boolean | no | False | — |

Restricción de tabla: <UniqueConstraint: fields=('zone', 'analysis', 'revision') name='zone_analysis_revision'>.

# Extensión de producción propuesta

Diseño de 3.4 con una fila de ingreso por estancia de visita, un ordinal por objeto y referencia al contacto de cada ingreso. Todas las claves y restricciones de esta parte son propuestas. Los timestamps son de servidor con zona horaria. La revisión humana determina la asociación entre canales.

## Canal · propuesto

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador del canal | bigint | no | IDENTITY | PK |
| nombre | Nombre operativo | varchar(80) | no | — | UNIQUE |
| secret_ref | Referencia local al secreto | varchar(120) | no | — | — |
| estado | Salud de la captura | varchar(18) | no | — | CHECK en {activo, sin_senal, detenido} |
| ultima_muestra | Última recepción válida | timestamptz | sí | — | — |

## ZonaFisica · propuesto

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador de revisión | bigint | no | IDENTITY | PK |
| canal_id | Canal que observa la zona | bigint | no | — | FK Canal.id |
| codigo | Código físico como V-01 | varchar(30) | no | — | UNIQUE* |
| clase | Visitas o residentes | varchar(20) | no | — | — |
| geometria | Polígono normalizado revisado | jsonb | no | — | — |
| revision | Versión de la geometría | integer | no | — | CHECK > 0 |

UNIQUE(canal_id, codigo, revision). Validar geometría y pertenencia al canal en la aplicación.

## Autorizacion · propuesto

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Permiso del recinto | bigint | no | IDENTITY | PK |
| destino_id | Plaza autorizada | bigint | no | — | FK ZonaFisica.id |
| inicio | Primer instante de vigencia | timestamptz | no | — | — |
| fin | Fin de vigencia | timestamptz | no | — | CHECK fin > inicio |
| aprobador_id | Autoridad habilitada que concedió el permiso | bigint | no | — | FK accounts_user.id |

## Estancia · propuesto

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Estancia individual | bigint | no | IDENTITY | PK |
| autorizacion_id | Permiso conciliado, opcional en revisión | bigint | sí | — | FK Autorizacion.id |
| zona_id | Revisión de la plaza | bigint | no | — | FK ZonaFisica.id |
| inicio | Inicio confirmado por el origen | timestamptz | no | — | — |
| salida | Salida confirmada | timestamptz | sí | — | CHECK salida ≥ inicio |
| segundos_observados | Tiempo sustentado en tramos válidos | integer | no | DEFAULT 0 | CHECK ≥ 0 |
| estado | Situación de estancia y revisión | varchar(18) | no | — | — |

Índice único parcial por zona para estancia confirmada activa. Conservar huecos y confirmar salida.

## VisitaIngreso · propuesto

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Registro de visita | bigint | no | IDENTITY | PK |
| estancia_id | Una sola ficha por estancia | bigint | no | — | UNIQUE · FK Estancia.id |
| ingreso | Ingreso confirmado | timestamptz | no | — | — |
| origen | Observación automática o confirmación manual | varchar(20) | no | — | — |
| autor_id | Guardia o administrador que registra | bigint | no | — | FK accounts_user.id |
| plazo_s | Plazo para registros nuevos de producción | integer | no | DEFAULT 7200 | CHECK = 7200 |
| nombre_declarado | Contacto declarado de esa visita | varchar(100) | sí | — | — |
| telefono | Celular de uso operativo restringido | varchar(24) | sí | — | — |

El diseño traslada el contacto descrito en Autorización en el informe a esta ficha por estancia según la regla del usuario. El control de acceso completo se aplica en el servidor.

## Observacion · propuesto

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Evidencia individual | bigint | no | IDENTITY | PK |
| canal_id | Origen del fotograma | bigint | no | — | FK Canal.id |
| zona_id | Zona evaluada | bigint | no | — | FK ZonaFisica.id |
| seq | Secuencia persistente por canal | bigint | no | — | CHECK ≥ 0 |
| objeto | Ordinal en muestra y zona | integer | no | — | CHECK ≥ 0 |
| instante | Instante de recepción | timestamptz | no | — | — |
| track_local | Referencia local al seguimiento | varchar(64) | sí | — | — |
| valido | Validez de observación | boolean | no | — | — |
| bbox | Caja normalizada si existe detección | jsonb | sí | — | — |

UNIQUE(canal_id, zona_id, seq, objeto). Persistir la secuencia entre reconexiones para evitar reutilización. Un hueco lleva validez falsa.

## Transicion · propuesto

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Paso entre dos zonas | bigint | no | IDENTITY | PK |
| estancia_id | Solo si la vinculación se sustenta | bigint | sí | — | FK Estancia.id |
| origen_id | Zona de partida | bigint | no | — | FK ZonaFisica.id |
| destino_id | Zona de llegada | bigint | no | — | FK ZonaFisica.id · CHECK distinto de origen |
| instante | Instante de la transición | timestamptz | no | — | — |
| evidencia | Referencias a observaciones revisables | jsonb | no | — | — |
| revision_humana | Requiere conciliación por operador | boolean | no | — | — |

## Incidencia · propuesto

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Caso operativo o técnico | bigint | no | IDENTITY | PK |
| canal_id | Canal implicado | bigint | no | — | FK Canal.id |
| estancia_id | Estancia asociada si se conoce | bigint | sí | — | FK Estancia.id |
| transicion_id | Transición origen si procede | bigint | sí | — | FK Transicion.id |
| tipo | Motivo de la incidencia | varchar(30) | no | — | — |
| clave_evento | Clave estable entre reintentos | varchar(160) | no | — | UNIQUE |
| estado | Abierta, derivada, confirmada o descartada | varchar(16) | no | — | — |
| abierta | Apertura del caso | timestamptz | no | — | — |
| cierre | Hora de resolución | timestamptz | sí | — | — |
| revisor_id | Responsable que verificó | bigint | sí | — | FK accounts_user.id |

## EntregaMetadato · propuesto

| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |
|---|---|---|---|---|---|
| id | Identificador generado por el sincronizador | uuid | no | — | PK |
| incidencia_id | Incidencia proyectada | bigint | no | — | FK Incidencia.id |
| version | Versión publicada | integer | no | — | CHECK > 0 |
| intentos | Número de intentos | integer | no | DEFAULT 0 | CHECK ≥ 0 |
| confirmado | Acuse de la proyección local | timestamptz | sí | — | — |

UNIQUE(incidencia_id, version). Solo se publican campos permitidos.

