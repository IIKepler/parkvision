import ast
import json
import shutil
import subprocess
from pathlib import Path

ROOT = Path('D:/ParkVisionIA')
OUT = Path(__file__).resolve().parent
SKILL = Path('C:/Users/keple/.agents/skills/archify')
SNAP = OUT / 'evidence-repo'
FILES = [
    'AGENTS.md', 'README.md', 'config/settings.py', 'config/urls.py', 'config/asgi.py',
    'accounts/models.py', 'accounts/permissions.py', 'accounts/services.py', 'accounts/views.py',
    'accounts/signals.py', 'accounts/forms.py', 'operations/models.py', 'operations/forms.py',
    'operations/video.py', 'operations/analysis.py', 'operations/vision.py', 'operations/zones_engine.py',
    'operations/zone_views.py', 'operations/zone_forms.py', 'operations/notifications.py',
    'operations/reports.py', 'operations/views.py', 'operations/middleware.py',
    'operations/management/commands/runlocal.py', 'operations/management/commands/analyze_videos.py',
    'static/js/analysis.js', 'static/js/notifications.js', 'static/js/zones.js', 'static/js/theme.js',
    'templates/operations/camera_delete.html', 'templates/operations/monitoring.html', 'templates/base.html',
    'scripts/train_vision.py', 'scripts/prepare_vision.py', 'scripts/portable_postgres.py',
    'compose.yaml', 'Dockerfile', 'docker/start.sh', 'requirements.txt', 'requirements-vision.txt',
    'docs/ALCANCE.md', 'docs/VALIDACION.md', 'docs/ENTRENAMIENTO.md',
]

def git(*args, cwd=ROOT):
    return subprocess.check_output(['git', *args], cwd=cwd, text=True, encoding='utf-8').strip()

if not (SNAP / '.git').exists():
    SNAP.mkdir(parents=True)
    identity = {'original_revision': git('rev-parse', 'HEAD'), 'origin': git('remote', 'get-url', 'origin'),
                'changed_paths': git('status', '--short').splitlines(),
                'description': 'Copia local del código actual; excluye .env, datos, modelos, videos y logs.'}
    for name in FILES:
        target = SNAP / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, target)
    git('init', cwd=SNAP)
    git('add', '--all', cwd=SNAP)
    git('-c', 'user.name=Archify local evidence', '-c', 'user.email=archify@local.invalid',
        '-c', 'commit.gpgsign=false', 'commit', '-m', 'Local source evidence for ParkVision diagrams', cwd=SNAP)
    identity['snapshot_revision'] = git('rev-parse', 'HEAD', cwd=SNAP)
    (OUT / 'source-manifest.json').write_text(json.dumps(identity, ensure_ascii=False, indent=2), encoding='utf-8')
identity = json.loads((OUT / 'source-manifest.json').read_text(encoding='utf-8'))
locale = json.loads((SKILL / 'examples/locales/es.json').read_text(encoding='utf-8'))
if 'translations' in locale:
    locale = locale['translations']

def ref(file, symbol=None):
    txt = (SNAP / file).read_text(encoding='utf-8-sig')
    start, end = 1, len(txt.splitlines())
    if symbol:
        found = [n for n in ast.walk(ast.parse(txt)) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.name == symbol]
        assert found, (file, symbol)
        node = found[0]
        start, end = min([node.lineno] + [d.lineno for d in node.decorator_list]), node.end_lineno
    return {'path': file, 'line': start, 'end_line': end}

def refs(*items):
    return [ref(*i) if isinstance(i, tuple) else ref(i) for i in items]

def card(title, *items, dot='cyan'):
    return {'dot': dot, 'title': title, 'items': list(items)}

catalog = []
def base(slug, typ, title, cards=()):
    folder = OUT / slug
    folder.mkdir(exist_ok=True)
    d = {'schema_version': 2 if typ in ('workflow', 'lifecycle') else 1, 'diagram_type': typ,
         'meta': {'title': 'ParkVision IA · ' + title, 'output': (folder / (slug + '.html')).relative_to(ROOT).as_posix(),
                  'locale': 'es', 'translations': locale, 'quality_profile': 'showcase',
                  'repository': {'url': identity['origin'], 'revision': identity['snapshot_revision'], 'link_mode': 'local-only'}},
         'cards': list(cards)}
    catalog.append({'slug': slug, 'type': typ, 'title': title})
    return d

def save(d):
    slug = Path(d['meta']['output']).stem
    (OUT / slug / 'candidate.json').write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')

def a(id, label, sub, typ, x, y, sources, w=190):
    return dict(id=id, label=label, sublabel=sub, type=typ, pos=[x,y], size=[w,72], sources=sources)
def e(fr,to,label='',**kw):
    return dict(id=fr+'-'+to, **{'from':fr,'to':to}, **({'label':label} if label else {}), **kw)
def wn(id,label,sub,typ,lane,col,sources):
    return dict(id=id,label=label,sublabel=sub,type=typ,lane=lane,col=col,width=170,sources=sources)
def workflow(slug,title,lanes,nodes,edges,path,cards=()):
    d=base(slug,'workflow',title,cards)
    d.update(lanes=[dict(id=i,label=l,**({'variant':'exception'} if i=='exception' else {})) for i,l in lanes],nodes=nodes,edges=edges,mainPath=path)
    save(d)
def part(id,label,typ,sources,sub=''):
    return dict(id=id,label=label,type=typ,sublabel=sub,sources=sources)
def seq(slug,title,parts,messages,cards=()):
    d=base(slug,'sequence',title,cards)
    d.update(participants=parts,messages=[dict(id='msg-'+str(i),**{'from':fr,'to':to},label=label,y=170+i*48,variant=variant) for i,(fr,to,label,variant) in enumerate(messages)])
    save(d)
def state(id,label,sub,typ,lane,col,sources):
    return dict(id=id,label=label,sublabel=sub,type=typ,lane=lane,col=col,width=170,sources=sources)
def life(slug,title,lanes,states,transitions,cards=()):
    d=base(slug,'lifecycle',title,cards)
    d.update(lanes=[dict(id=i,label=l) for i,l in lanes],states=states,transitions=transitions)
    save(d)

settings=refs('config/settings.py')
models=lambda s: refs(('operations/models.py',s))
video=lambda s: refs(('operations/video.py',s))
vision=lambda s: refs(('operations/vision.py',s))
analysis=lambda s: refs(('operations/analysis.py',s))
zones=lambda s: refs(('operations/zones_engine.py',s))
zviews=lambda s: refs(('operations/zone_views.py',s))
notify=lambda s: refs(('operations/notifications.py',s))
command=refs(('operations/management/commands/analyze_videos.py','Command'))
runlocal=refs(('operations/management/commands/runlocal.py','Command'))
permissions=refs('accounts/permissions.py','accounts/services.py')

d=base('01-arquitectura','architecture','Arquitectura general',[
    card('Ejecución local','Django atiende la interfaz; analyze_videos ejecuta la inferencia en otro proceso.','PostgreSQL conserva usuarios, cola, resultados, zonas, alertas y auditoría.'),
    card('Límites actuales','Cámaras simuladas con MP4. RTSP, reservas y ocupación real siguen pendientes.','No hay inferencia remota; los pesos se preparan explícitamente antes de iniciar.',dot='amber')])
d['components']=[a('browser','Navegador','Administrador / guardia','frontend',40,160,refs('templates/base.html','accounts/models.py')),
 a('web','Django + Uvicorn','Sesión, permisos y endpoints','backend',380,160,refs('config/urls.py','config/settings.py')),
 a('db','PostgreSQL','Cola y datos persistentes','database',720,160,settings),
 a('files','MP4 privados','runtime/evidence','database',380,440,refs('config/settings.py',('operations/video.py','camera_stream'))),
 a('worker','Procesador YOLO','analyze_videos','backend',720,440,command),
 a('weights','Pesos locales','YOLO26s · GPU o CPU','database',1060,440,vision('LocalDetector'))]
d['connections']=[e('browser','web','HTTP local'),e('web','db','ORM / SQL'),e('web','files','Carga / lectura'),e('worker','db','Cola / resultados'),e('worker','files','Lee MP4'),e('weights','worker','Carga .pt')]
save(d)

d=base('02-despliegue-local','architecture','Despliegue local',[
 card('Arranque','python scripts/portable_postgres.py start prepara el servidor ya instalado según .env.','python manage.py runlocal valida puerto, base y pesos antes de lanzar web y YOLO.'),
 card('Supervisión','runlocal reutiliza un procesador ya activo; detiene solo los hijos que él inició.','Puerto web predeterminado 8000. Puerto PostgreSQL configurable; no se copian secretos.',dot='amber')])
d['components']=[a('operator','Operador','PowerShell / entorno .venv','external',40,150,runlocal),a('launcher','runlocal','Supervisor de procesos','backend',370,150,runlocal),
 a('web','Uvicorn','127.0.0.1:8000','backend',700,150,runlocal),a('worker','analyze_videos','Bloqueo único en PostgreSQL','backend',370,440,command),
 a('db','PostgreSQL local','Puerto definido en .env','database',700,440,refs('config/settings.py',('scripts/portable_postgres.py','main')))]
d['connections']=[e('operator','launcher','Inicia'),e('launcher','web','Subproceso'),e('launcher','worker','Inicia / reutiliza'),e('web','db','SQL'),e('worker','db','SQL / bloqueo')]
save(d)

d=base('03-compose','architecture','Despliegue declarado en Compose',[
 card('Configuración, no despliegue comprobado','Compose declara web + db en red local interna; no declara un servicio YOLO.','El Dockerfile instala requirements.txt, sin requirements-vision.txt.'),
 card('Controles','Web con usuario sin privilegios, raíz de solo lectura y capacidades retiradas.','Certificados montados; migraciones y estáticos antes de Uvicorn TLS.',dot='rose')])
d['components']=[a('client','Navegador','127.0.0.1:8443 por defecto','frontend',40,180,refs('compose.yaml')),
 a('web','Contenedor web','Uvicorn TLS :8443','backend',380,180,refs('compose.yaml','docker/start.sh','Dockerfile')),
 a('db','Contenedor db','postgres:17.11-bookworm','database',720,180,refs('compose.yaml')),
 a('certs','Certificados','Montaje /certs:ro','security',380,450,refs('compose.yaml','docker/start.sh')),
 a('data','Volumen database','Datos PostgreSQL','database',720,450,refs('compose.yaml')),
 a('videos','Volumen videos','/app/runtime/evidence','database',380,-80,refs('compose.yaml'))]
d['connections']=[e('client','web','HTTPS'),e('web','db','SQL :5432'),e('certs','web','TLS'),e('db','data','Persistencia'),e('web','videos','MP4 privados')]
save(d)

d=base('04-modelo-operativo','architecture','Modelo de datos operativos',[
 card('Relaciones','Las flechas van del registro padre a sus dependientes; 1:N en cada relación.','VideoAnalysis.source y DetectionFrame.analysis usan CASCADE; las otras relaciones dibujadas usan PROTECT.'),
 card('Entidades de apoyo','User: creador, solicitante y revisor. AuditEvent: actor/subject protegidos y solo anexado.','Installation: recinto único y bloqueo administrativo. LoginThrottle: intentos por cuenta. VisionWorker: heartbeat.',dot='violet'),
 card('Eliminación confirmada','camera_delete elimina dependencias protegidas en una transacción y conserva AuditEvent.','Las revisiones de zonas quedan en ZoneEvaluation con nombre, límites y regla copiados.',dot='rose')])
d['components']=[a('source','VideoSource','Nombre / ubicación / archivo','database',40,250,models('VideoSource')),
 a('job','VideoAnalysis','Estado / progreso / modelo','database',410,250,models('VideoAnalysis')),
 a('frame','DetectionFrame','Tiempo + cajas JSON','database',780,250,models('DetectionFrame')),
 a('zone','ParkingZone','Rectángulo / regla / revisión','database',40,540,models('ParkingZone')),
 a('eval','ZoneEvaluation','Zona + análisis + revisión','database',410,540,models('ZoneEvaluation')),
 a('alert','PresenceAlert','Revisión humana y notas','database',780,540,models('PresenceAlert')),
 a('technical','ProcessingAlert','Motivo / acuse / resolución','database',410,-40,models('ProcessingAlert'))]
d['connections']=[e('source','job','1:N · CASCADE'),e('job','frame','1:N · CASCADE'),e('source','zone','1:N · PROTECT'),e('zone','eval','1:N · PROTECT'),e('job','eval','1:N · PROTECT'),e('eval','alert','1:N · PROTECT'),e('job','technical','1:N · PROTECT')]
save(d)

workflow('05-acceso-permisos','Acceso y permisos',[('main','Inicio de sesión'),('exception','Restricciones'),('use','Sesión activa')],[
 wn('login','Ingresar credenciales','POST /acceso/','frontend','main',0,refs(('accounts/views.py','SignInView'))),
 wn('throttle','Control de intentos','Por cuenta normalizada','security','main',1,refs(('accounts/views.py','SignInView'))),
 wn('auth','Autenticación','Usuario activo + contraseña','security','main',2,refs(('accounts/forms.py','SignInForm'))),
 wn('session','Sesión Django','Redirige al panel','backend','main',3,refs(('accounts/views.py','SignInView'),'config/settings.py')),
 wn('role','Verificar permisos','Login + rol en servidor','security','use',3,permissions),
 wn('operate','Operar el sistema','Según rol y visibilidad','frontend','use',4,refs('config/urls.py','operations/zone_views.py')),
 wn('blocked','Acceso bloqueado','5 fallos / espera 300 s','security','exception',1,refs(('accounts/views.py','SignInView'),'config/settings.py')),
 wn('denied','Credenciales inválidas','Registra acceso rechazado','security','exception',2,refs(('accounts/views.py','SignInView'),'accounts/signals.py')),
 wn('forbidden','Sin permiso','403 / login requerido','security','exception',3,permissions)],
 [e('login','throttle'),e('throttle','auth','Permitido'),e('auth','session','Válidas'),e('session','role'),e('role','operate','Autorizado'),e('throttle','blocked','Bloqueo vigente',role='error'),e('auth','denied','Inválidas',role='error'),e('role','forbidden','Sin acceso',role='error')],
 ['login','throttle','auth','session','role','operate'],[card('Roles','Administrador: usuarios, configuración, cámaras, análisis y zonas.','Guardia: fuentes habilitadas, monitoreo, alertas visibles y reportes permitidos.'),card('Auditoría','Se registran login, logout y accesos rechazados sin conservar contraseñas.','Sesión de hasta 8 horas; cierre del navegador expira la sesión.',dot='rose')])

workflow('06-camaras','Carga y reproducción de cámaras',[('main','Carga administrativa'),('exception','Error de carga'),('read','Monitoreo autenticado')],[
 wn('upload','Agregar cámara','Nombre + archivo MP4','frontend','main',0,video('camera_create')),
 wn('validate','Validar MP4','Extensión / 1 GB / ftyp','security','main',1,refs(('operations/forms.py','VideoSourceForm'))),
 wn('save','Guardar fuente','Archivo + fila + auditoría','backend','main',2,video('camera_create')),
 wn('list','Biblioteca','Editar o desactivar','frontend','main',3,refs(('operations/video.py','camera_list'),('operations/video.py','camera_edit'))),
 wn('error','Corregir carga','Formulario con errores','security','exception',1,refs(('operations/forms.py','VideoSourceForm'))),
 wn('stream','Solicitar video','GET / HEAD con permiso','security','read',3,video('camera_stream')),
 wn('range','Entregar bytes','Range / 206 / privado','backend','read',4,refs(('operations/video.py','camera_stream'),('operations/video.py','byte_range'))),
 wn('play','Reproducir MP4','Decodifica el navegador','frontend','read',5,refs('templates/operations/monitoring.html'))],
 [e('upload','validate'),e('validate','save','Válido'),e('save','list'),e('validate','error','Inválido',role='error'),e('list','stream'),e('stream','range','Fuente visible'),e('range','play')],['upload','validate','save','list','stream','range','play'],[card('Privacidad','No existe /media/ público. El guardia no puede transmitir una fuente deshabilitada.','La decodificación del video para reproducción pertenece al navegador; YOLO funciona separado.')])

workflow('07-eliminar-camara','Eliminación confirmada de cámaras',[('main','Confirmación administrativa'),('exception','Conservar datos'),('delete','Transacción y archivo')],[
 wn('choose','Eliminar cámara','Abrir confirmación','frontend','main',0,video('camera_delete')),
 wn('warn','Advertir pérdida','Video y datos asociados','security','main',1,refs('templates/operations/camera_delete.html')),
 wn('confirm','Confirmación explícita','Checkbox + POST con CSRF','security','main',2,refs('templates/operations/camera_delete.html',('operations/video.py','camera_delete'))),
 wn('keep','Cancelar / no confirmar','Conservar cámara y datos','frontend','exception',2,video('camera_delete')),
 wn('lock','Revalidar y bloquear','Administrador / fuente / trabajos','security','delete',2,refs(('operations/video.py','camera_delete'),'accounts/services.py')),
 wn('deps','Borrar dependencias','Alertas / evaluaciones / zonas','backend','delete',3,video('camera_delete')),
 wn('source','Borrar fuente','Análisis / detecciones / auditoría','backend','delete',4,video('camera_delete')),
 wn('file','Eliminar MP4','Después del commit','backend','delete',5,refs(('operations/video.py','camera_delete'),('operations/video.py','remove_video_file')))],
 [e('choose','warn'),e('warn','confirm'),e('confirm','keep','No',role='branch'),e('confirm','lock','Sí'),e('lock','deps'),e('deps','source'),e('source','file','Commit')],['choose','warn','confirm','lock','deps','source','file'],[card('Qué se conserva','AuditEvent conserva las acciones realizadas. Los PDF ya descargados permanecen en el equipo.','Un error dentro de la transacción revierte los datos; el archivo se borra solo tras el commit.'),card('Procesamiento activo','Las escrituras de YOLO verifican que el trabajo siga existiendo y en estado running.','Un archivo abierto en Windows puede quedar pendiente de limpieza.',dot='amber')])

workflow('08-arranque','Arranque y supervisión local',[('main','Validaciones previas'),('exception','Arranque bloqueado'),('runtime','Procesos locales')],[
 wn('run','Ejecutar runlocal','Entorno local preparado','external','main',0,runlocal),
 wn('checks','Validar entorno','HTTP local / puerto / DB / .pt','security','main',1,runlocal),
 wn('static','Preparar estáticos','collectstatic','backend','main',2,runlocal),
 wn('worker','Procesador separado','Inicia o reutiliza YOLO','backend','runtime',2,runlocal),
 wn('web','Servidor web','Uvicorn en localhost','backend','runtime',3,runlocal),
 wn('watch','Supervisar hijos','Comprueba salida cada 1 s','backend','runtime',4,runlocal),
 wn('stop','Detener hijos propios','Ctrl+C / fallo / cierre','backend','runtime',5,refs(('operations/management/commands/runlocal.py','stop_child'),('operations/management/commands/runlocal.py','Command'))),
 wn('fail','Corregir requisito','No inicia el servicio','security','exception',1,runlocal)],
 [e('run','checks'),e('checks','static','Correcto'),e('checks','fail','Falla',role='error'),e('static','worker'),e('worker','web'),e('web','watch'),e('watch','stop','Salir / fallo')],['run','checks','static','worker','web','watch','stop'],[card('Dependencias','PostgreSQL se inicia por separado; runlocal no descarga modelos.','El procesador utiliza un bloqueo asesor para impedir duplicados; su heartbeat permite informar actividad.')])

workflow('09-zonas-reglas','Zonas y reglas de presencia',[('main','Configuración administrativa'),('eval','Evaluación separada'),('exception','Sin evaluación o alerta')],[
 wn('draw','Definir zona','Rectángulo + regla + umbral','frontend','main',0,zviews('zone_edit')),
 wn('revision','Guardar revisión','Auditoría + revisión incremental','backend','main',1,zviews('zone_edit')),
 wn('queue','Encolar evaluación','Análisis completo y zona activa','messagebus','main',2,zones('enqueue_zone')),
 wn('claim','Tomar evaluación','queued → running','backend','eval',2,zones('claim_evaluation')),
 wn('samples','Leer detecciones','Clase + centro en rectángulo','backend','eval',3,zones('evaluate')),
 wn('interval','Medir intervalos','Vacío / hueco corta presencia','backend','eval',4,zones('evaluate')),
 wn('alert','Persistir evaluación','Alertas si supera umbral','database','eval',5,zones('evaluate')),
 wn('wait','Sin prerrequisitos','No encolar; pedir análisis','security','exception',2,refs(('operations/zones_engine.py','enqueue_zone'),('operations/zone_views.py','zone_evaluate')))],
 [e('draw','revision'),e('revision','queue'),e('queue','claim','Disponible'),e('queue','wait','No cumple',role='error'),e('claim','samples'),e('samples','interval'),e('interval','alert')],['draw','revision','queue','claim','samples','interval','alert'],[card('Umbrales','Presencia general: duración ≥ umbral configurable. Vehículo restringido: >30 s. Persona restringida: >5 s.','Persona/vehículo restringido requieren restricción activa; persona requiere análisis que incluya person.'),card('Interpretación','No identifica al mismo objeto entre muestras. Una alerta puede combinar objetos sucesivos.','Falta de detección no significa espacio libre; toda alerta requiere revisión.',dot='amber')])

seq('10-secuencia-yolo','Solicitud y procesamiento YOLO',[
 part('ui','Interfaz','frontend',refs('static/js/analysis.js')),part('web','Django','backend',analysis('analysis_start')),
 part('db','PostgreSQL','database',models('VideoAnalysis')),part('worker','YOLO','backend',refs('operations/vision.py','operations/management/commands/analyze_videos.py'))],[
 ('ui','web','POST analizar + CSRF','security'),('web','db','Validar admin; crear queued','emphasis'),('web','ui','202 + estado de trabajo','return'),
 ('worker','db','Bloqueo asesor + claim_job','emphasis'),('db','worker','Trabajo running','return'),('worker','worker','Leer MP4; inferencia local','default'),
 ('worker','db','Guardar lotes + progreso','dashed'),('ui','web','GET estado (consultas)','default'),('web','db','Consultar estado / heartbeat','default'),
 ('web','ui','JSON progreso y estado','return'),('worker','db','completed; encolar zonas','emphasis'),('ui','web','GET fotogramas por tiempo','default'),
 ('web','db','Cajas solo si completed','default'),('web','ui','JSON; dibujar sobre MP4','return')],[card('Ramas','Un análisis activo se reutiliza; falta de pesos → 503; falta de MP4 → 409.','Cancelar usa POST administrativo; cada lote rechaza trabajos cancelados o eliminados.'),card('Persistencia','El web no ejecuta YOLO. La cola está en PostgreSQL; no usa un broker externo.','Cada evaluación de zonas se procesa antes del siguiente trabajo de video.',dot='violet')])

seq('11-secuencia-avisos','Avisos, consultas y revisión',[
 part('ui','Campana','frontend',refs('static/js/notifications.js')),part('web','Django','backend',refs('operations/notifications.py','operations/zone_views.py')),
 part('db','PostgreSQL','database',refs(('operations/models.py','PresenceAlert'),('operations/models.py','ProcessingAlert')))],[
 ('ui','web','POST novedades + CSRF (5 s)','security'),('web','db','Observar fallos / >30 s sin resultados','default'),('web','db','Guardar incidente una vez por tipo','emphasis'),
 ('web','db','Leer pendientes visibles','default'),('web','ui','JSON: total + hasta 40 avisos','return'),('ui','ui','Campana; nuevos avisos; tono selectivo','default'),
 ('ui','web','POST revisión / acuse + CSRF','security'),('web','db','Bloquear; registrar decisión y auditoría','emphasis'),('web','ui','Redirigir al detalle','return')],
 [card('Sonido','Requiere habilitación del usuario. No reproduce avisos antiguos al entrar.','Tono para persona/vehículo restringido y procesamiento detenido; no para cada consulta.'),card('Observación','Los incidentes de procesamiento se detectan al consultar desde una sesión autenticada.','Sin navegador abierto no existe monitor independiente de fallos.',dot='amber')])

seq('12-secuencia-reportes','Generación de reportes PDF',[
 part('ui','Usuario','frontend',zviews('report_pdf')),part('web','Django','backend',zviews('report_pdf')),
 part('db','PostgreSQL','database',models('VideoAnalysis')),part('pdf','ReportLab','backend',refs(('operations/reports.py','build_report')))],[
 ('ui','web','POST PDF + sesión + CSRF','security'),('web','db','Análisis completed y visible','default'),('web','db','Leer evaluaciones y alertas permitidas','default'),
 ('web','web','Límite 200 evaluaciones / 2000 alertas','security'),('web','pdf','Pasar datos y configuración del recinto','emphasis'),('pdf','web','Bytes PDF A4 en memoria','return'),
 ('web','db','Registrar report_exported','dashed'),('web','ui','application/pdf como descarga','return')],
 [card('Contenido','Origen, modelo, hash, muestreo, revisiones de zonas, alertas y revisión humana.','El informe declara límites del MP4; no certifica precisión, identidad ni ocupación.'),card('Ramas','Análisis no disponible/visible → 404; exceso de filas → 422.','No hay un archivo PDF persistente del servidor en este flujo.',dot='amber')])

life('13-estados-analisis','Estados del análisis de video',[('main','Trabajo persistente'),('recovery','Interrupción y recuperación'),('terminal','Cancelación')],[
 state('queued','En cola','queued','start','main',0,analysis('analysis_start')),
 state('running','Analizando','running','active','main',1,vision('claim_job')),
 state('completed','Completado','completed · resultados','success','main',2,vision('process_job')),
 state('failed','Fallido','failed · error registrado','failure','recovery',1,refs(('operations/vision.py','process_job'),'operations/management/commands/analyze_videos.py')),
 state('retry','Nuevo análisis','Nuevo registro queued','start','recovery',0,analysis('analysis_start')),
 state('cancelled','Cancelado','cancelled · no más lotes','failure','terminal',1,analysis('analysis_cancel'))],
 [e('queued','running','Tomar'),e('running','completed','Finaliza'),e('running','failed','Error / reinicio',variant='security'),e('failed','retry','Solicitar',variant='dashed'),e('retry','queued','Encolar'),e('queued','cancelled','Cancelar',variant='security'),e('running','cancelled','Cancelar',variant='security')],
 [card('Estados reales','Reanalizar crea otro registro; no modifica un resultado completed anterior.','Al reiniciar el procesador, los análisis running pasan a failed. Las evaluaciones running vuelven a queued.'),card('Eliminación','Eliminar la cámara borra el registro, no añade un sexto valor al campo status.','Los lotes verifican running antes de escribir; cancelación y eliminación cortan escrituras tardías.',dot='rose')])

life('14-estados-alertas','Revisión de alertas de presencia',[('main','Alerta persistente'),('terminal','Decisiones conservadas')],[
 state('pending','Pendiente','Detección requiere revisión','start','main',0,zones('evaluate')),
 state('review','Revisión humana','Actor activo y alerta visible','decision','main',1,zviews('alert_detail')),
 state('confirmed','Confirmada','Estado + actor + fecha + nota','success','terminal',1,zviews('alert_detail')),
 state('dismissed','Descartada','Estado + actor + fecha + nota','neutral','terminal',2,zviews('alert_detail'))],
 [e('pending','review','Abrir detalle'),e('review','confirmed','Confirmar'),e('review','dismissed','Descartar')],
 [card('Modelo y flujo','pending, confirmed y dismissed son los valores persistentes. Revisión humana representa el paso de interfaz.','Una decisión registrada no se sobrescribe. Se registra auditoría y se retira del feed de pendientes.'),card('Alertas técnicas','ProcessingAlert usa acknowledged_at y resolved_at, no estos estados.','El acuse es manual; resolución de stalled se registra al observar nuevos resultados o salida del estado activo.',dot='amber')])

d=base('15-flujo-datos','dataflow','Flujo de datos de video y detección',[
 card('Datos locales','El MP4 se conserva como archivo privado; la base guarda coordenadas, clases, confianza y tiempos.','No se guardan fotogramas en DetectionFrame ni se reconocen identidades.'),card('Consumo','El navegador recibe video por rangos y cajas JSON; los reportes se generan bajo demanda.','No se deriva disponibilidad libre ni reservas desde ausencia de detecciones.',dot='amber')])
d['stages']=[dict(label=s) for s in ['Archivos','Procesamiento','Persistencia','Reglas','Consumo']]
def dn(id,label,sub,typ,stage,row,sources):
    return dict(id=id,label=label,sublabel=sub,type=typ,stage=stage,row=row,width=170,sources=sources)
d['nodes']=[dn('mp4','MP4 privado','runtime/evidence','database',0,0,video('camera_create')),
 dn('weights','Pesos .pt','Modelo local confiable','database',0,2,vision('LocalDetector')),
 dn('infer','OpenCV + YOLO','Muestreo / cajas','backend',1,0,vision('process_job')),
 dn('frames','DetectionFrame','Tiempo + cajas JSON','database',2,0,vision('save_batch')),
 dn('zones','ParkingZone','Rectángulo / regla','database',2,2,models('ParkingZone')),
 dn('evaluate','Evaluar zonas','Intervalos + umbral','backend',3,0,zones('evaluate')),
 dn('alerts','Alertas','Revisión humana','database',4,0,refs(('operations/zones_engine.py','evaluate'),('operations/zone_views.py','alert_detail'))),
 dn('overlay','Overlay / PDF','Datos autorizados','frontend',4,2,refs(('operations/analysis.py','analysis_frames'),('operations/zone_views.py','report_pdf')))]
d['flows']=[e('mp4','infer','Video'),e('weights','infer','Pesos'),e('infer','frames','Cajas / tiempo'),e('frames','evaluate','Muestras'),e('zones','evaluate','Regla / límites'),e('evaluate','alerts','Intervalos'),e('frames','overlay','Cajas JSON'),e('alerts','overlay','Datos revisados')]
save(d)

d=base('16-entrenamiento','dataflow','Entrenamiento y validación opcionales',[
 card('Herramienta disponible, no entrenamiento realizado','scripts/train_vision.py acepta check, train o validate como ejecución explícita.','Faltan datos anotados representativos; este diagrama muestra el código, no resultados de precisión.'),
 card('Separación operativa','Las conexiones de red y las integraciones externas se deshabilitan.','Los resultados no sustituyen los pesos operativos; activarlos requiere un cambio manual aprobado.',dot='amber')])
d['stages']=[dict(label=s) for s in ['Entradas locales','Validación','Ejecución','Resultados']]
trainref=refs(('scripts/train_vision.py','main'))
d['nodes']=[dn('dataset','Dataset YOLO','train / val / test + etiquetas','database',0,0,refs(('scripts/train_vision.py','inspect_dataset'))),
 dn('weights','Pesos .pt','Archivo local existente','database',0,2,trainref),
 dn('inspect','Inspeccionar','Cajas / clases / duplicados','security',1,0,refs(('scripts/train_vision.py','inspect_dataset'))),
 dn('offline','Preparar ejecución','Hash + opciones + sin red','security',1,2,trainref),
 dn('run','YOLO train / val','CPU o GPU explícita','backend',2,1,trainref),
 dn('results','Resultados locales','Manifest / métricas / pesos','database',3,1,trainref)]
d['flows']=[e('dataset','inspect','Imágenes / etiquetas'),e('weights','offline','Modelo'),e('inspect','run','Dataset válido'),e('offline','run','Configuración'),e('run','results','Archivos de ejecución')]
save(d)

(OUT/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'diagrams':len(catalog),'snapshot':identity['snapshot_revision'],'folder':str(OUT)},ensure_ascii=False))
