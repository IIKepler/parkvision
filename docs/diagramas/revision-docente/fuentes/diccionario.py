"""Lee el estado de migraciones sin abrir PostgreSQL. Ejecutar con el entorno Django del proyecto."""
from pathlib import Path
import os,sys
P=Path(__file__).resolve().parents[1]; root=P.parents[2];sys.path.insert(0,str(root))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.db import connection
from django.db.migrations.loader import MigrationLoader
from django.db.models import NOT_PROVIDED
apps=MigrationLoader(None).project_state().apps
desc=dict(line.split(' ',1) for line in """id Identificador de la fila.
acknowledged_at Fecha de reconocimiento del aviso.
acknowledged_by Operador que reconoció el aviso.
action Tipo de acción auditada.
actor Autor de la acción.
alerts_enabled Habilitación de avisos en esta revisión.
analysis Análisis MP4 de referencia.
anchor_at Ancla de tiempo real del reloj de simulación.
archived Indica si la sesión fue archivada.
blocked_until Fin del bloqueo temporal de acceso.
bounds Envolvente normalizada de la geometría evaluada.
box Caja observada en el evento.
boxes Cajas normalizadas con clase y confianza.
camera Cámara de la configuración o sesión.
clock_ms Tiempo lógico acumulado en milisegundos.
closed_at Fecha real de confirmación de salida.
closed_by Operador que confirmó la salida.
closed_ms Posición del MP4 de la salida confirmada.
confidence Umbral de confianza configurado.
created_at Fecha de creación del registro.
created_by Usuario que creó el registro.
cursor_ms Posición del reproductor en milisegundos.
date_joined Fecha de alta de la cuenta.
desired Orden de operación solicitada al worker.
details Detalles admitidos de la acción de auditoría.
detected_classes Clases que evaluó el modelo.
device Dispositivo utilizado para inferencia.
due_ms Instante de vencimiento en el reloj del origen.
duration_ms Duración del archivo en milisegundos.
duration_seconds Plazo administrativo guardado en segundos.
email Correo de la cuenta.
end_ms Fin del intervalo observado en el MP4.
ended_at Fin registrado de la sesión o estancia.
endpoint Dirección configurada del emisor local.
engine_version Versión del motor de análisis.
entry Evento de ingreso seleccionado.
error Motivo de fallo disponible.
evaluation Revisión evaluada que originó la evidencia.
failures Intentos fallidos de acceso.
finished_at Fecha de término de la ejecución.
first_name Nombre de la cuenta.
gap_open Indica un hueco de observación abierto.
generation Generación de la cámara para descartar datos obsoletos.
group Grupo de permisos de Django.
heartbeat_at Última señal del proceso.
height Altura del fotograma en píxeles.
image_seq Secuencia de la imagen recibida.
image_size Tamaño de entrada de inferencia.
initial_observation El objeto ya estaba dentro al comenzar.
is_active Habilitación de la cuenta.
is_enabled Habilitación operativa de la fuente o zona.
is_entry Clasificación como zona de entrada.
is_parking Clasificación como plaza de estacionamiento.
is_running Indicador de procesador activo.
is_staff Acceso administrativo de Django.
is_superuser Marca de superusuario de Django.
is_visitor Clasificación como plaza para visitas.
key Clave de control de intentos de acceso.
kind Categoría del objeto, evento o aviso.
last_login Fecha del último acceso de la cuenta.
last_name Apellido de la cuenta.
last_observed_at Fecha de última observación válida.
limit_seconds Plazo capturado al iniciar esta estancia.
location Ubicación declarada de la fuente.
longest_ms Mayor intervalo de presencia observado.
mode Origen de la sesión de reproducción.
model_name Nombre de los pesos utilizados.
model_sha256 Huella de los pesos.
name Nombre asignado a la entidad.
note Motivo aportado en la revisión humana.
observed_ms Posición MP4 cuando se registró el aviso.
parking_name Nombre del estacionamiento.
password Hash de contraseña administrado por Django.
permission Permiso Django asociado.
playback Sesión del reproductor de plazas.
position_ms Posición persistida del reloj de visitas.
positive_samples Muestras con presencia en la zona.
processed_ms Posición hasta la que se procesó el MP4.
progress Porcentaje de avance.
reason Motivo del evento, estado o aviso.
received_at Fecha de recepción de la última imagen.
registered_by Operador que registró el ingreso.
requested_at Fecha de la solicitud de captura.
requested_by Usuario que solicitó el análisis.
resolved_at Fecha de resolución registrada.
restriction_active Restricción de uso habilitada para la zona.
result_at Fecha del último resultado.
result_seq Secuencia de la imagen evaluada.
reviewed_at Fecha de revisión humana.
reviewed_by Usuario que decidió en la revisión.
revision Número de revisión de configuración o zona.
role Rol operativo de la cuenta.
rule Regla de evaluación de presencia o restricción.
running Reloj de simulación en marcha.
sample_fps Frecuencia de muestreo configurada por segundo.
samples Cantidad de muestras procesadas.
session Sesión a la que pertenece el registro.
simulationsession Sesión de entrada fijada en la tabla intermedia.
size Tamaño del archivo en bytes.
source Fuente MP4 relacionada.
speed Factor del reloj de ensayo.
start_ms Inicio del intervalo observado en el MP4.
started_at Fecha de inicio.
started_ms Inicio de la estancia en el reloj MP4.
state Estado operativo o de revisión.
states Estados de plazas por clave en la sesión.
status Estado de trabajo o salud registrado.
stay Número de estancia dentro de plaza y reproducción.
subject Usuario afectado por la acción.
threshold_seconds Umbral de presencia en segundos.
time_zone Zona horaria configurada.
timeline Cronología de cambios por muestra.
timestamp_ms Instante del MP4 en milisegundos.
track_id Identificador local del seguimiento en un análisis.
tracking_enabled Seguimiento utilizado en el análisis.
uncertain Marca de continuidad pendiente de comprobación.
updated_at Fecha de última actualización.
user Cuenta de usuario asociada.
username Identificador de inicio de sesión.
version Versión para coordinar escrituras concurrentes.
vertices Vértices normalizados del contorno.
video Ruta privada del MP4.
visit Visita que originó el aviso.
visitor_limit_seconds Plazo configurado en segundos en la versión inspeccionada.
width Ancho del fotograma en píxeles.
x Desplazamiento horizontal en porcentaje.
y Desplazamiento vertical en porcentaje.
zone Zona de la estancia o evaluación.
zone_key Identificador histórico de zona sin FK.
zone_name Nombre de zona conservado en el snapshot.
zoneevaluation Evaluación fijada en la tabla intermedia.
zones Fotografía de configuración de zonas usada por la sesión.""".splitlines())
def md(x):return str(x).replace('|','\\|').replace('\n',' ')
out=['# Diccionario de datos de ParkVision','',
'La primera parte describe tablas de dominio y acceso de las apps accounts y operations, incluidas sus tablas intermedias. Se obtuvo del estado de migraciones Django hasta accounts 0001 y operations 0014 con el backend PostgreSQL. Las tablas internas del framework quedan fuera del modelo de negocio. Los defaults indicados son de creación en el ORM, salvo identidad generada por PostgreSQL. «—» significa sin default declarado. Un campo opcional de formulario puede seguir siendo NOT NULL en SQL.','']
count=0
for m in sorted(apps.get_models(include_auto_created=True),key=lambda m:m._meta.db_table):
 o=m._meta
 if o.app_label not in ('accounts','operations'):continue
 count+=1
 out+=['## '+o.db_table+' · existente','','| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |','|---|---|---|---|---|---|']
 for f in o.local_fields:
  default='—'; rules=[]
  if f.primary_key:rules.append('PK')
  if f.unique and not f.primary_key:rules.append('UNIQUE')
  if f.is_relation:rules.append('FK → '+f.target_field.model._meta.db_table+'.'+f.target_field.column)
  if getattr(f,'auto_now_add',False):default='ORM al crear'
  elif getattr(f,'auto_now',False):default='ORM al guardar'
  elif f.default is not NOT_PROVIDED:default=getattr(f.default,'__name__',repr(f.default))
  elif 'AutoField' in f.get_internal_type():default='IDENTITY'
  if f.get_internal_type().startswith('Positive'):rules.append('CHECK ≥ 0')
  if f.choices:rules.append('Opciones ORM: '+', '.join(str(v) for v,_ in f.flatchoices))
  meaning=desc[f.name]
  if o.model_name=='parkingzone' and f.name in ('width','height'):meaning=('Ancho' if f.name=='width' else 'Alto')+' normalizado de la zona (%).'
  if o.model_name=='liveexpiry' and f.name=='stay':meaning='Estancia en vivo que originó el vencimiento.'
  vals=[f.column,meaning,f.db_type(connection),('sí' if f.null else 'no'),default,', '.join(rules) or '—']
  out.append('| '+' | '.join(map(md,vals))+' |')
 for uc in o.unique_together:out+=['','Unicidad conjunta: '+', '.join(uc)+'.']
 for c in o.constraints:out+=['','Restricción de tabla: '+md(repr(c))+'.']
 if o.model_name=='auditevent':out+=['','La migración 0002 añade un trigger que rechaza UPDATE y DELETE.']
 out+=['']
out+=['# Extensión de producción propuesta','','Diseño de 3.4 con una fila de ingreso por estancia de visita, un ordinal por objeto y referencia al contacto de cada ingreso. Todas las claves y restricciones de esta parte son propuestas. Los timestamps son de servidor con zona horaria. La revisión humana determina la asociación entre canales.','']
tables={
'Canal': [('id','bigint','PK · IDENTITY','Identificador del canal'),('nombre','varchar(80)','UNIQUE','Nombre operativo'),('secret_ref','varchar(120)','—','Referencia local al secreto'),('estado','varchar(18)','CHECK en {activo, sin_senal, detenido}','Salud de la captura'),('ultima_muestra','timestamptz','NULL','Última recepción válida')],
'ZonaFisica':[('id','bigint','PK · IDENTITY','Identificador de revisión'),('canal_id','bigint','FK Canal.id','Canal que observa la zona'),('codigo','varchar(30)','UNIQUE*','Código físico como V-01'),('clase','varchar(20)','—','Visitas o residentes'),('geometria','jsonb','—','Polígono normalizado revisado'),('revision','integer','CHECK > 0','Versión de la geometría')],
'Autorizacion':[('id','bigint','PK · IDENTITY','Permiso del recinto'),('destino_id','bigint','FK ZonaFisica.id','Plaza autorizada'),('inicio','timestamptz','—','Primer instante de vigencia'),('fin','timestamptz','CHECK fin > inicio','Fin de vigencia'),('aprobador_id','bigint','FK accounts_user.id','Autoridad habilitada que concedió el permiso')],
'Estancia':[('id','bigint','PK · IDENTITY','Estancia individual'),('autorizacion_id','bigint','NULL · FK Autorizacion.id','Permiso conciliado, opcional en revisión'),('zona_id','bigint','FK ZonaFisica.id','Revisión de la plaza'),('inicio','timestamptz','—','Inicio confirmado por el origen'),('salida','timestamptz','NULL · CHECK salida ≥ inicio','Salida confirmada'),('segundos_observados','integer','DEFAULT 0 · CHECK ≥ 0','Tiempo sustentado en tramos válidos'),('estado','varchar(18)','—','Situación de estancia y revisión')],
'VisitaIngreso':[('id','bigint','PK · IDENTITY','Registro de visita'),('estancia_id','bigint','UNIQUE · FK Estancia.id','Una sola ficha por estancia'),('ingreso','timestamptz','—','Ingreso confirmado'),('origen','varchar(20)','—','Observación automática o confirmación manual'),('autor_id','bigint','FK accounts_user.id','Guardia o administrador que registra'),('plazo_s','integer','DEFAULT 7200 · CHECK = 7200','Plazo para registros nuevos de producción'),('nombre_declarado','varchar(100)','NULL','Contacto declarado de esa visita'),('telefono','varchar(24)','NULL','Celular de uso operativo restringido')],
'Observacion':[('id','bigint','PK · IDENTITY','Evidencia individual'),('canal_id','bigint','FK Canal.id','Origen del fotograma'),('zona_id','bigint','FK ZonaFisica.id','Zona evaluada'),('seq','bigint','CHECK ≥ 0','Secuencia persistente por canal'),('objeto','integer','CHECK ≥ 0','Ordinal en muestra y zona'),('instante','timestamptz','—','Instante de recepción'),('track_local','varchar(64)','NULL','Referencia local al seguimiento'),('valido','boolean','—','Validez de observación'),('bbox','jsonb','NULL','Caja normalizada si existe detección')],
'Transicion':[('id','bigint','PK · IDENTITY','Paso entre dos zonas'),('estancia_id','bigint','NULL · FK Estancia.id','Solo si la vinculación se sustenta'),('origen_id','bigint','FK ZonaFisica.id','Zona de partida'),('destino_id','bigint','FK ZonaFisica.id · CHECK distinto de origen','Zona de llegada'),('instante','timestamptz','—','Instante de la transición'),('evidencia','jsonb','—','Referencias a observaciones revisables'),('revision_humana','boolean','—','Requiere conciliación por operador')],
'Incidencia':[('id','bigint','PK · IDENTITY','Caso operativo o técnico'),('canal_id','bigint','FK Canal.id','Canal implicado'),('estancia_id','bigint','NULL · FK Estancia.id','Estancia asociada si se conoce'),('transicion_id','bigint','NULL · FK Transicion.id','Transición origen si procede'),('tipo','varchar(30)','—','Motivo de la incidencia'),('clave_evento','varchar(160)','UNIQUE','Clave estable entre reintentos'),('estado','varchar(16)','—','Abierta, derivada, confirmada o descartada'),('abierta','timestamptz','—','Apertura del caso'),('cierre','timestamptz','NULL','Hora de resolución'),('revisor_id','bigint','NULL · FK accounts_user.id','Responsable que verificó')],
'EntregaMetadato':[('id','uuid','PK','Identificador generado por el sincronizador'),('incidencia_id','bigint','FK Incidencia.id','Incidencia proyectada'),('version','integer','CHECK > 0','Versión publicada'),('intentos','integer','DEFAULT 0 · CHECK ≥ 0','Número de intentos'),('confirmado','timestamptz','NULL','Acuse de la proyección local')]}
limits={'ZonaFisica':'UNIQUE(canal_id, codigo, revision). Validar geometría y pertenencia al canal en la aplicación.','Estancia':'Índice único parcial por zona para estancia confirmada activa. Conservar huecos y confirmar salida.','Observacion':'UNIQUE(canal_id, zona_id, seq, objeto). Persistir la secuencia entre reconexiones para evitar reutilización. Un hueco lleva validez falsa.','EntregaMetadato':'UNIQUE(incidencia_id, version). Solo se publican campos permitidos.','VisitaIngreso':'El diseño traslada el contacto descrito en Autorización en el informe a esta ficha por estancia según la regla del usuario. El control de acceso completo se aplica en el servidor.'}
for name,fields in tables.items():
 out+=['## '+name+' · propuesto','','| Campo | Significado | PostgreSQL | Nulo | Default / generación | Claves y restricciones |','|---|---|---|---|---|---|']
 for col,typ,key,meaning in fields:
  parts=key.split(' · '); default=next((x for x in parts if x.startswith('DEFAULT') or x=='IDENTITY'),'—')
  rules=' · '.join(x for x in parts if x not in ('NULL',default)) or '—'
  out.append('| '+' | '.join(map(md,[col,meaning,typ,'sí' if 'NULL' in parts else 'no',default,rules]))+' |')
 if name in limits:out+=['',limits[name]]
 out+=['']
(P/'diccionario.md').write_text('\n'.join(out)+'\n',encoding='utf8')
print(count,'tablas existentes',len(tables),'propuestas')
