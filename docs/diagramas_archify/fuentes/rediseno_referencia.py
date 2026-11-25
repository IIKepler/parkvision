"""Rediseño editorial compacto siguiendo la referencia visual del usuario.

Conserva las láminas técnicas completas, BPMN y evidencia de la primera entrega.
Las vistas compactas son un acceso de lectura; no sustituyen sus modelos formales.
"""
from pathlib import Path
from html import escape
import json, re, shutil, textwrap
from xml.etree import ElementTree as ET
OUT=Path(__file__).resolve().parents[1]
W=1440;INK='#25364a';MUTED='#75869c';GREEN='#08b581';MINT='#ddf3e9';LINE='#93a4b9';BORDER='#cfdaeb'
STEMS=['figura_01_bpmn_supervision','figura_02_bpmn_permanencia','figura_03_bpmn_fallas','figura_04_uml_casos_uso','figura_05_uml_componentes','figura_06_modelo_datos','figura_07_topologia_comunicaciones','figura_08_infraestructura','figura_09_arquitectura']
TITLES=['Supervisión de ocupación · cámara en vivo','Control de permanencia · cámara en vivo','Atención de fallas y alertas','Casos de uso · usuarios y permisos','Componentes · procesamiento local','Modelo de datos · monitoreo en vivo','Topología de comunicaciones','Infraestructura TI · producción propuesta','Arquitectura lógica · operación local']
FONT="'Cascadia Code',Consolas,monospace"
def txt(x,y,s,size=20,bold=False,anchor='middle',color=INK,family=FONT):
    return f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}" fill="{color}">{escape(str(s))}</text>'
def wrapped(x,y,s,width=210,size=20,bold=False,color=INK,anchor='middle'):
    ls=[]
    for p in s.split('\n'):ls+=textwrap.wrap(p,max(8,int(width/(size*.58))),break_long_words=False,break_on_hyphens=False) or ['']
    return ''.join(txt(x,y+(i-(len(ls)-1)/2)*size*1.22+size*.32,l,size,bold,anchor,color) for i,l in enumerate(ls))
def rect(x,y,w,h,fill='white',stroke=BORDER,r=10,dash=False):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.6"'+(' stroke-dasharray="8 6"' if dash else '')+'/>'
def route(pts,arrow=True,dash=False):
    return '<path d="M '+' L '.join(f'{x},{y}' for x,y in pts)+f'" fill="none" stroke="{LINE}" stroke-width="1.65" stroke-linejoin="round"'+(' stroke-dasharray="8 6"' if dash else '')+(' marker-end="url(#arrow)"' if arrow else '')+'/>'

class Sheet:
    def __init__(self,n,h=650):
        self.n=n;self.h=h;self.boxes={};self.bg=[];self.edges=[];self.nodes=[];self.labels=[];self.spec={'figure':n,'title':TITLES[n-1],'width':W,'height':h,'reference':'Imagen proporcionada por el usuario; variante compacta verde','nodes':[],'relations':[]}
    def lane(self,y,h,label,x=70,w=1300,proposed=False):
        self.bg += [rect(x,y,w,h,'#fbfdff',BORDER,16,proposed),txt(x+18,y+25,label,15.5,anchor='start',color='#8d9eb8')]
    def box(self,key,x,y,title,sub='',w=220,h=76,future=False,component=False,subprocess=False):
        self.boxes[key]=(x,y,w,h)
        art=rect(x,y,w,h,MINT,GREEN,7,future)
        if component:
            art+=rect(x+w-25,y+10,14,17,'#effaf5',GREEN,0)+rect(x+w-29,y+13,8,4,'#effaf5',GREEN,0)+rect(x+w-29,y+20,8,4,'#effaf5',GREEN,0)
        else:art+=f'<path d="M{x+14},{y+11} l4,4 -4,4 -4,-4z" fill="white" stroke="{GREEN}" stroke-width="1.2"/>'
        if sub:
            title=title.replace(' [+]','')
            ls=textwrap.wrap(title,max(10,int((w-25)/(17*.55))),break_long_words=False,break_on_hyphens=False)
            ss=[]
            for p in sub.split('\n'):ss+=textwrap.wrap(p,max(10,int((w-20)/(16*.55))),break_long_words=False,break_on_hyphens=False)
            gap=21;total=(len(ls)+len(ss)-1)*gap;top=y+h/2-total/2-(6 if subprocess else 0)
            for i,line in enumerate(ls):art+=txt(x+w/2,top+i*gap+5,line,17,True)
            for i,line in enumerate(ss):art+=txt(x+w/2,top+(len(ls)+i)*gap+4,line,16,False,color=MUTED)
        else:art+=wrapped(x+w/2,y+h/2,title,w-30,20,True)
        if subprocess:art+=rect(x+w/2-6,y+h-15,12,11,'white',GREEN,0)+txt(x+w/2,y+h-5,'+',11,True)
        self.nodes.append(f'<g data-node="{key}">{art}</g>')
        self.spec['nodes'].append(dict(id=key,x=x,y=y,w=w,h=h,title=title,subtitle=sub,proposed=future,component=component,subprocess=subprocess))
    def line(self,a,b,label='',points=None,future=False,arrow=True,at=None):
        x,y,w,h=self.boxes[a];X,Y,U,V=self.boxes[b]
        if points is None:
            if abs(y+h/2-Y-V/2)<1:points=[(x+w,y+h/2),(X,Y+V/2)] if X>x else [(x,y+h/2),(X+U,Y+V/2)]
            elif abs(x+w/2-X-U/2)<1:points=[(x+w/2,y+h),(X+U/2,Y)] if Y>y else [(x+w/2,y),(X+U/2,Y+V)]
            else:points=[(x+w/2,y+h),(x+w/2,(y+h+Y)/2),(X+U/2,(y+h+Y)/2),(X+U/2,Y)]
        self.edges.append(route(points,arrow,future));self.spec['relations'].append(dict(source=a,target=b,label=label,points=points,proposed=future,arrow=arrow))
        if label:
            xx,yy=at or ((points[0][0]+points[-1][0])/2,(points[0][1]+points[-1][1])/2-12)
            self.labels.append(rect(xx-len(label)*4.9-8,yy-18,len(label)*9.8+16,24,'#fbfdff','none',3)+txt(xx,yy,label,16.5,color=MUTED))
    def note(self,y,s):self.labels.append(txt(60,y,s,18,anchor='start',color='#40536b',family="'Segoe UI',Arial,sans-serif"))
    def svg(self):
        defs=f'<defs><pattern id="dots" width="28" height="28" patternUnits="userSpaceOnUse"><circle cx="7" cy="7" r="1.15" fill="#dbe8fb"/></pattern><clipPath id="card"><rect x="8" y="102" width="1424" height="{self.h-114}" rx="22"/></clipPath><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1 L9 5 L0 9z" fill="{LINE}"/></marker><marker id="generalization" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="10" markerHeight="10" orient="auto"><path d="M1 1 L11 6 L1 11z" fill="white" stroke="{LINE}" stroke-width="1.5"/></marker></defs>'
        title=txt(44,57,'ParkVision IA · '+TITLES[self.n-1],28,True,'start','#17243a',"'Segoe UI',Arial,sans-serif")
        head='<circle cx="13" cy="46" r="13" fill="#d0e8ee"/><circle cx="13" cy="46" r="6" fill="#08a3bd"/>'+title
        card=rect(8,102,1424,self.h-114,'white','#e3eaf4',22)+f'<rect x="8" y="102" width="1424" height="{self.h-114}" fill="url(#dots)" clip-path="url(#card)"/>'
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="1440" height="{self.h}" viewBox="0 0 1440 {self.h}" role="img" aria-label="{escape(TITLES[self.n-1])}"><title>{escape(TITLES[self.n-1])}</title>{defs}'+rect(0,0,W,self.h,'#f4f5f7','none',0)+head+card+''.join(self.bg+self.edges+self.nodes+self.labels)+'</svg>'

def supervision():
    s=Sheet(1,790)
    s.lane(180,130,'01 / Administración · configuración autorizada')
    s.lane(330,145,'02 / Captura y visión artificial (servidor local)')
    s.lane(495,135,'03 / Estado operativo y revisión del guardia')
    s.box('config',90,218,'Configurar cámara','Android MJPEG y zonas')
    s.box('valid',345,218,'Validar ajustes','Rol, URL y zonas')
    s.box('capture',345,373,'Capturar fotogramas','HTTP MJPEG / LAN')
    s.box('yolo',600,373,'Ejecutar YOLO','Proceso fuera de Django')
    s.box('zones',855,373,'Evaluar zonas','Muestras y confirmación')
    s.box('fresh',1110,373,'Comprobar vigencia','Imagen e inferencia <3 s')
    s.box('state',1110,534,'Publicar estado','Válido o Sin observación')
    s.box('review',855,534,'Revisar avisos [+]','Decisión humana; auditoría',subprocess=True,h=82)
    s.line('config','valid');s.line('valid','capture');s.line('capture','yolo');s.line('yolo','zones');s.line('zones','fresh');s.line('fresh','state');s.line('state','review')
    s.note(690,'La pérdida de observación abre un hueco; nunca equivale a plaza libre.')
    s.note(725,'Actual: una cámara local. La integración de cuatro cámaras IP permanece propuesta.')
    return s

def permanence():
    s=Sheet(2,660)
    s.lane(190,150,'01 / Detección y estancias (servidor local)')
    s.lane(365,125,'02 / Guardia y revisión')
    for key,x,title,sub in [('session',90,'Abrir sesión','Fuente y zonas activas'),('detect',345,'Detectar ocupación','Muestras válidas de YOLO'),('confirm',600,'Confirmar estado','2 s ocupado / 3 s libre'),('expiry',855,'Evaluar plazo [+]','Límite e incertidumbre'),('save',1110,'Guardar si vence','Aviso único por estancia')]:s.box(key,x,233,title,sub,subprocess=key=='expiry',h=80)
    s.box('review',1110,408,'Revisar y reconocer','No confirma salida',h=76,subprocess=True)
    for a,b in zip(['session','detect','confirm','expiry'],['detect','confirm','expiry','save']):s.line(a,b)
    s.line('save','review')
    s.note(560,'La falta de imágenes o inferencia válida se registra como «Sin observación».')
    s.note(596,'El plazo puede vencer durante un hueco; la continuidad del mismo vehículo requiere revisión.')
    return s

def faults():
    s=Sheet(3,820)
    s.lane(180,150,'01 / Detección y recuperación local')
    s.lane(355,145,'02 / Operación y verificación')
    s.lane(525,140,'03 / Escalamiento de soporte · propuesto',proposed=True)
    for key,x,title,sub in [('loss',90,'Detectar pérdida','Imagen o inferencia obsoleta'),('gap',345,'Registrar hueco','Sin observación; incertidumbre'),('diag',600,'Diagnosticar [+]','Captura / espera / error fatal'),('retry',855,'Recuperar captura','MJPEG: timeout 3 s; espera 1 s'),('fatal',1110,'Si inferencia falla','Detener; reinicio explícito')]:s.box(key,x,223,title,sub,h=82,subprocess=key=='diag')
    for a,b in [('loss','gap'),('gap','diag'),('diag','retry'),('diag','fatal')]:
        if b=='fatal':s.line(a,b,points=[(710,223),(710,215),(1220,215),(1220,223)])
        else:s.line(a,b)
    s.box('panel',855,401,'Presentar condición','Panel autenticado; estado y motivo',h=88)
    s.box('human',600,401,'Revisar incidencia','Reiniciar si procede',h=88)
    s.line('retry','panel');s.line('fatal','panel',points=[(1220,305),(1220,375),(965,375),(965,401)]);s.line('panel','human')
    for key,x,title,sub in [('case',345,'Escalar caso [+]','Responsable y diagnóstico'),('verify',600,'Verificar señal','Imagen e inferencia vigentes'),('close',855,'Registrar y cerrar','Evidencia de recuperación')]:s.box(key,x,569,title,sub,future=True,h=80,subprocess=key=='case')
    s.line('human','case',future=True,points=[(600,445),(560,445),(560,609),(565,609)])
    s.line('case','verify',future=True);s.line('verify','close',future=True)
    s.note(735,'Los tickets, SLA y avisos fuera del panel son propuestas. Una espera de inferencia no implica error fatal.')
    return s

def usecases():
    s=Sheet(4,930);s.lane(180,620,'01 / ParkVision · casos de uso y control de acceso',x=300,w=1070)
    def actor(key,x,y,name):
        s.boxes[key]=(x-25,y-45,50,100)
        s.nodes.append(f'<g data-node="{key}"><circle cx="{x}" cy="{y-30}" r="14" fill="white" stroke="{GREEN}" stroke-width="2"/>'+route([(x,y-16),(x,y+25)],False)+route([(x-25,y),(x+25,y)],False)+route([(x-22,y+50),(x,y+25),(x+22,y+50)],False)+txt(x,y+82,name,20,True)+'</g>')
    actor('admin',150,310,'Administrador');actor('guard',150,600,'Guardia')
    cases=[('auth',480,270,'Autenticarse',False),('users',815,270,'Administrar usuarios',False),('camera',1150,270,'Configurar cámara y zonas',False),('occupancy',480,415,'Consultar ocupación',False),('monitor',815,415,'Ver e iniciar monitoreo',False),('alerts',1150,415,'Revisar avisos',False),('history',480,560,'Consultar registros',False),('visits',815,560,'Registrar visita y salida',False),('limit',1150,560,'Ajustar plazo de visita',False),('multi',650,720,'Integrar cuatro cámaras IP',True),('permits',1080,720,'Gestionar autorizaciones',True)]
    for key,cx,cy,title,future in cases:
        s.boxes[key]=(cx-145,cy-42,290,84)
        s.nodes.append(f'<g data-node="{key}"><ellipse cx="{cx}" cy="{cy}" rx="145" ry="42" fill="{MINT}" stroke="{GREEN}" stroke-width="1.6"'+(' stroke-dasharray="8 6"' if future else '')+'/>'+wrapped(cx,cy-14 if future else cy,title,265,17 if future else 18,True)+(txt(cx,cy+30,'Propuesto',14,color=MUTED) if future else '')+'</g>')
    # Routes cross the boundary through the free corridors between rows.
    for key in ['auth','occupancy','history']:
        x,y,w,h=s.boxes[key];s.line('guard',key,points=[(175,600),(265,600),(265,y+h/2),(x,y+h/2)],arrow=False)
    for key in ['users','camera','monitor','alerts','visits','limit','multi','permits']:
        x,y,w,h=s.boxes[key];actor_id='admin' if key in {'users','camera','multi','permits'} else 'guard';ay=310 if actor_id=='admin' else 600
        corridor=y-18
        s.line(actor_id,key,points=[(175,ay),(285,ay),(285,corridor),(x+w/2,corridor),(x+w/2,y)],future=key in {'multi','permits'},arrow=False)
    s.line('admin','guard',points=[(175,310),(235,310),(235,550),(150,550),(150,556)],arrow=False)
    s.edges[-1]=s.edges[-1].replace('/>',' marker-end="url(#generalization)"/>')
    s.note(850,'Administración también ejecuta las funciones operativas. La cámara es fuente de imágenes, no actor humano.')
    s.note(886,'La matrícula de una visita se declara manualmente; no se reconoce desde la cámara.')
    return s

def components():
    s=Sheet(5,790)
    s.lane(180,155,'01 / Captura, inferencia y reglas · fuera de la petición web')
    items=[('source',90,'Fuente Android','HTTP MJPEG'),('capture',300,'Captura','live_transport.py'),('worker',510,'Supervisor','live_worker.py'),('yolo',720,'Inferencia YOLO','vision.LocalDetector'),('rules',930,'Reglas de plaza','live_state.py'),('pg',1140,'PostgreSQL','models.py')]
    for key,x,title,sub in items:s.box(key,x,225,title,sub,w=190,h=84,component=key not in {'source','pg'})
    for a,b in zip([x[0] for x in items[:-1]],[x[0] for x in items[1:]]):s.line(a,b,arrow=False)
    s.lane(360,150,'02 / Aplicación Django, presentación y control de acceso')
    s.box('auth',90,404,'Autenticación','accounts / permisos',w=250,h=84,component=True)
    s.box('web',420,404,'Django y vistas','live_views.py',w=250,h=84,component=True)
    s.box('ui',750,404,'Interfaz y avisos','templates / notifications',w=250,h=84,component=True)
    s.box('browser',1080,404,'Navegador','Guardia / administrador',w=250,h=84)
    s.line('auth','web',arrow=False);s.line('web','ui',arrow=False);s.line('ui','browser',arrow=False)
    s.line('web','pg','ORM local',points=[(545,404),(545,350),(1235,350),(1235,309)],at=(1160,350),arrow=False)
    s.lane(535,115,'03 / Caché implementada y adaptador propuesto')
    s.box('adapter',420,565,'Adaptador RTSP/ONVIF','Hasta cuatro cámaras; pendiente',w=330,h=70,future=True,component=True)
    s.box('cache',855,565,'Caché JPEG/JSON','Vista previa ≠ inferencia',w=330,h=70)
    s.line('worker','cache',points=[(605,309),(605,344),(1375,344),(1375,600),(1185,600)],arrow=False)
    s.note(710,'Colas acotadas: secuencia + JPEG → cajas. La aplicación web consulta resultados y caché local vigente.')
    s.note(746,'Interfaces y contratos completos: detalle técnico. RTSP/ONVIF y multicámara son propuestas.')
    return s

def data_model():
    s=Sheet(6,930);s.lane(180,595,'01 / Esquema de monitoreo en vivo')
    def table(key,x,y,name,fields):
        w=285;h=150;s.boxes[key]=(x,y,w,h)
        art=rect(x,y,w,h,MINT,GREEN,7)+txt(x+w/2,y+30,name,20,True)+route([(x,y+43),(x+w,y+43)],False)
        for j,line in enumerate(fields):art+=txt(x+13,y+71+j*23,line,16.5,anchor='start',color='#50677c')
        s.nodes.append(f'<g data-node="{key}">{art}</g>')
    table('camera',90,232,'LiveCamera',['PK id; CHECK id=1','endpoint; generación','secuencia / vigencia'])
    table('zone',405,232,'LiveParkingZone',['PK id; FK camera_id','vertices; is_visitor','visitor_limit_seconds'])
    table('session',720,232,'LiveSession',['PK id; FK camera_id','FK created_by_id','UQ cámara + generación'])
    table('event',1035,232,'LiveEvent',['PK id; FK session_id','kind; reason; created_at','zone_key: sin FK'])
    table('user',90,520,'User / AuditEvent',['Rol admin / guard','Autoría y revisiones','details JSON; sin FK aviso'])
    table('map',405,520,'LiveMapPlacement',['PK id; FK/UQ zone_id NULL','Plano esquemático','No alimenta inferencia'])
    table('stay',720,520,'LiveStay',['PK id; FK sesión + zona','inicio / fin; uncertain','Una abierta por sesión-zona'])
    table('expiry',1035,520,'LiveExpiry',['PK id; FK/UQ stay_id','motivo; fecha; revisor','Máximo un aviso / estancia'])
    s.line('camera','zone','1 : 0..N',arrow=False,at=(390,405));s.line('camera','session','1 : 0..N',points=[(232.5,232),(232.5,218),(862.5,218),(862.5,232)],arrow=False,at=(715,215))
    s.line('session','event','1 : 0..N',arrow=False,at=(1018,215));s.line('session','stay','1 : 0..N',arrow=False,at=(910,460));s.line('zone','stay','1 : 0..N',points=[(547.5,382),(547.5,452),(862.5,452),(862.5,520)],arrow=False,at=(710,441));s.line('stay','expiry','1 : 0..1',arrow=False,at=(1015,500))
    s.line('zone','map','0..1 : 0..1',arrow=False,at=(610,485))
    s.note(830,'Visitas declaradas: OperationalVisit y OperationalVisitExpiry, sin FK a cámara, zona ni LiveStay.')
    s.note(866,'Los modelos MP4 quedan separados. El diccionario adjunto conserva los 264 campos y restricciones.')
    return s

def topology():
    s=Sheet(7,790);s.lane(180,150,'01 / Laboratorio actual · una cámara y procesamiento local')
    for key,x,title,sub in [('android',90,'Cámara Android','HTTP MJPEG / IPv4 privada'),('lan',345,'Wi-Fi / LAN','Red privada'),('windows',600,'Equipo Windows','Captura + YOLO + Django'),('pg',855,'PostgreSQL local','127.0.0.1:5432 por defecto'),('local',1110,'Navegador local','127.0.0.1:8000 / runlocal')]:s.box(key,x,223,title,sub,h=86)
    s.line('android','lan');s.line('lan','windows');s.line('windows','pg');s.line('local','windows',points=[(1220,223),(1220,213),(710,213),(710,223)])
    s.lane(360,250,'02 / Producción propuesta · pendiente de despliegue y prueba',proposed=True)
    for key,x,title,sub in [('cams',90,'Hasta cuatro IP','RTSP/ONVIF por integrar'),('switch',345,'Switch / LAN','Compatibilidad por verificar'),('server',600,'Servidor dedicado','YOLO + Django + PostgreSQL'),('guard',855,'PC de conserjería','HTTPS en LAN previsto'),('remote',1110,'Consulta remota','Opcional; acceso por diseñar')]:s.box(key,x,405,title,sub,future=True,h=86)
    s.line('cams','switch',future=True);s.line('switch','server',future=True);s.line('server','guard',future=True)
    s.line('server','remote',future=True,points=[(710,491),(710,515),(1220,515),(1220,491)])
    s.box('backup',600,525,'Respaldo separado','Medio y acceso por definir',future=True,h=70)
    s.line('server','backup',future=True)
    s.note(680,'Compose declara HTTPS :8443 y BD interna db:5432. La IP y los puertos de las cámaras no se inventan.')
    s.note(718,'El núcleo local no requiere Internet; la consulta remota y la integración multicámara son propuestas.')
    return s

def infrastructure():
    s=Sheet(8,820);s.lane(180,145,'01 / Equipamiento físico del recinto · propuesta',proposed=True)
    for key,x,title,sub in [('cams',90,'Cámaras IP','Hasta cuatro compatibles'),('lan',345,'Switch y LAN','PoE / cableado por definir'),('server',600,'Servidor dedicado','CPU / RAM / GPU por medir'),('disk',855,'Almacenamiento','Capacidad y retención pendientes'),('ups',1110,'UPS','Autonomía por dimensionar')]:s.box(key,x,223,title,sub,future=True,h=86)
    s.line('cams','lan',future=True);s.line('lan','server',future=True);s.line('server','disk',future=True);s.line('ups','server',future=True,points=[(1220,223),(1220,213),(710,213),(710,223)])
    s.lane(355,145,'02 / Servicios previstos en el servidor local · Ubuntu Server 24.04 LTS propuesto',proposed=True)
    for key,x,title,sub in [('os',90,'Ubuntu Server','Instalación pendiente'),('infer',345,'Captura y YOLO','Proceso local separado'),('web',600,'Aplicación Django','Permisos, reglas y panel'),('pg',855,'PostgreSQL','Persistencia local'),('guard',1110,'PC del guardia','Solo navegador; sin YOLO')]:s.box(key,x,399,title,sub,future=True,h=86)
    for a,b in [('os','infer'),('infer','web'),('web','pg'),('web','guard')]:
        if b=='guard':s.line(a,b,future=True,points=[(710,485),(710,515),(1220,515),(1220,485)])
        else:s.line(a,b,future=True)
    s.lane(540,110,'03 / Respaldo y recuperación · propuesto',proposed=True)
    s.box('backup',600,570,'Medio de respaldo separado','BD, configuración y archivos autorizados',w=430,h=68,future=True)
    s.line('pg','backup',future=True,points=[(965,485),(965,528),(815,528),(815,570)])
    s.note(720,'Un único servidor con UPS conserva un punto de falla. No constituye alta disponibilidad.')
    s.note(758,'Dimensionamiento, cotizaciones y pruebas de carga/restauración pendientes.')
    return s

def architecture():
    s=Sheet(9,710);s.lane(180,190,'01 / Ruta operativa local · observación → revisión humana')
    items=[('source',85,'Video','Android MJPEG'),('capture',270,'Captura','Fotogramas / secuencia'),('vision',455,'Visión local','YOLO / worker'),('rules',640,'Reglas','Zona / estancia / plazo'),('pg',825,'Persistencia','PostgreSQL / eventos'),('django',1010,'Aplicación web','Django / permisos'),('human',1195,'Usuarios','Guardia / administrador')]
    for key,x,title,sub in items:s.box(key,x,235,title,sub,w=165,h=100)
    for a,b in zip([x[0] for x in items[:-1]],[x[0] for x in items[1:]]):s.line(a,b)
    s.lane(400,155,'02 / Capacidades de apoyo y evolución propuesta')
    s.box('future',85,446,'Hasta cuatro IP','RTSP/ONVIF: propuesto',w=280,future=True,h=82)
    s.box('cache',455,446,'Caché JPEG/JSON','Vista previa ≠ observación',w=280,h=82)
    s.box('visits',825,446,'Visitas declaradas','Registro manual separado',w=280,h=82)
    s.box('remote',1195,446,'Acceso remoto','Opcional; propuesta',w=165,h=82,future=True)
    s.line('future','capture',future=True,points=[(225,446),(225,390),(352.5,390),(352.5,335)])
    s.line('django','remote',future=True,points=[(1092.5,335),(1092.5,385),(1277.5,385),(1277.5,446)])
    s.line('visits','pg',points=[(965,446),(965,385),(907.5,385),(907.5,335)])
    s.note(620,'YOLO se ejecuta fuera de Django. La vista previa reciente no establece ocupación ni identidad.')
    s.note(658,'Actual: Windows y una cámara. Objetivo: servidor dedicado local; sin nube como requisito del núcleo.')
    return s

def prepare():
    old=OUT/'version_anterior';old.mkdir(exist_ok=True)
    detail=OUT/'detalle_tecnico';detail.mkdir(exist_ok=True)
    for stem in STEMS:
        for ext in ['svg','png','html']:
            src=OUT/(stem+'.'+ext)
            if src.exists() and not (old/src.name).exists():shutil.copy2(src,old/src.name)
            if src.exists() and not (detail/src.name).exists():shutil.copy2(src,detail/src.name)
    if (OUT/'ParkVision_diagramas_archify.zip').exists() and not (old/'entrega_original.zip').exists():shutil.copy2(OUT/'ParkVision_diagramas_archify.zip',old/'entrega_original.zip')
    for name in ['laminas_carta.docx','laminas_carta.pdf','entrega_revision.html','LEEME.txt']:
        if (OUT/name).exists() and not (old/name).exists():shutil.copy2(OUT/name,old/name)
    for ext in ['docx','pdf']:
        target=detail/('laminas_formales.'+ext)
        if (old/('laminas_carta.'+ext)).exists() and not target.exists():shutil.copy2(old/('laminas_carta.'+ext),target)
    ref=Path('C:/Users/keple/AppData/Local/Temp/codex-clipboard-de548625-3186-490a-b6a3-2e18589e265f.png')
    if ref.exists():shutil.copy2(ref,OUT/'originales/referencia_estilo_usuario.png')
    # Restyle complete technical plates without changing text, topology or DI.
    palette={'#edf4fa':MINT,'#e4f2f0':MINT,'#f3f5f7':'#fbfdff','#6a879c':GREEN,'#263f50':INK}
    for stem in STEMS:
        raw=(old/(stem+'.svg')).read_text(encoding='utf-8')
        for before,after in palette.items():raw=raw.replace(before,after)
        (detail/(stem+'.svg')).write_text(raw,encoding='utf-8')
        technical='<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ParkVision · Detalle técnico</title><style>body{margin:0;background:#f4f5f7;font:16px Segoe UI,Arial;color:#25364a}nav{padding:20px}a{color:#497087;margin-right:25px}main{max-width:1400px;margin:auto;background:white}svg{display:block;width:100%;height:auto}</style><nav><a href="../'+stem+'.html">← Volver a vista compacta</a><a href="'+stem+'.svg">SVG técnico</a>'+('<a href="../'+stem+'.bpmn">BPMN editable</a>' if stem in STEMS[:3] else '')+'</nav><main>'+raw+'</main></html>'
        (detail/(stem+'.html')).write_text(technical,encoding='utf-8')

def viewer(s,svg):
    stem=STEMS[s.n-1]
    # Large explanations and formal notation stay below the compact main view.
    return '<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ParkVision · '+escape(TITLES[s.n-1])+'</title><style>body{margin:0;background:#f4f5f7;color:#25364a;font:15px Segoe UI,Arial,sans-serif}main{max-width:1440px;margin:0 auto}svg{width:100%;height:auto;display:block}nav{display:flex;gap:22px;align-items:center;flex-wrap:wrap;padding:16px 24px;border-top:1px solid #e4eaf2}a,summary{color:#497087}a{text-decoration:none}a:hover{text-decoration:underline}details{margin:8px 24px 26px}summary{cursor:pointer}details p{max-width:1000px;line-height:1.6}details img{width:100%;background:white}small{color:#75869c}@media print{nav,details{display:none}}</style><main>'+svg+'<nav><a href="indice.html">← Las nueve figuras</a><a href="'+stem+'.svg">SVG</a><a href="'+stem+'.png">PNG</a><a href="detalle_tecnico/'+stem+'.html">Detalle técnico completo</a><a href="entrega_revision.html">Evidencia y revisión</a><small>Implementado: continuo · Propuesto: discontinuo</small></nav><details><summary>Ver detalle técnico'+(' y notación BPMN completa' if s.n<=3 else '')+'</summary><p>Esta vista compacta conserva la familia visual de la referencia. La lámina completa y los modelos editables conservan las decisiones, relaciones, subprocesos y restricciones de la revisión técnica.</p><img src="detalle_tecnico/'+stem+'.svg" alt="Detalle técnico de la figura '+str(s.n)+'"></details></main></html>'

def actualizar_revision():
    path=OUT/'entrega_revision.html'
    if not path.exists():return
    html=path.read_text(encoding='utf-8')
    if 'id="rediseno-visual"' not in html:
        html=html.replace('</h1>','</h1><p id="rediseno-visual"><strong>Rediseño según la referencia del usuario.</strong> Las nueve vistas principales usan composición horizontal, fondo punteado, carriles claros, cajas verdes y texto monoespaciado. Los diagramas BPMN completos, con eventos, decisiones y subprocesos, se conservan en el detalle técnico de cada figura. Las vistas operativas compactas no sustituyen esos modelos formales. <a href="detalle_tecnico/laminas_formales.pdf">Láminas técnicas completas de la primera entrega</a>.</p>',1)
    html=re.sub(r'<p>Cada figura conserva SVG, PNG.*?</p>','<p>Cada vista principal conserva SVG editable, PNG de 4.200 px y HTML. Su fuente visual está en fuentes/rediseno_referencia.py y su inventario en fuentes/*.visual.json. Los JSON y visores Archify complementarios, la evidencia del repositorio y los archivos BPMN se conservan. detalle_tecnico/ contiene las láminas completas con relaciones, decisiones y subprocesos; version_anterior/ conserva la entrega previa para comparación. La interfaz fija de Archify puede mostrar controles en inglés, mientras las figuras están en español.</p>',html,flags=re.S)
    html=re.sub(r'<p>Convenciones:.*?</p>','<p>En las vistas compactas, los nodos verdes pertenecen a la misma familia visual que la referencia; las etiquetas de carril distinguen responsables. Trazo continuo: implementado; discontinuo y rótulo: propuesto. En los BPMN completos se conservan eventos, XOR, tareas humanas y automáticas, y subprocesos expandidos. Sus secuencias continúan siendo líneas continuas; los contornos y rótulos expresan el estado de implementación.</p>',html,flags=re.S)
    html=re.sub(r'<p>Para Word carta:.*?</p>','<p>La nueva copia Word utiliza carta horizontal y figuras de 25,4 cm de ancho para conservar la composición de la referencia y el tamaño del texto. Los títulos de caja de 17 unidades equivalen a 8,5 pt; los subtítulos de 16 unidades equivalen a 8 pt. El PNG de 4.200 px ofrece aproximadamente 420 píxeles por pulgada a ese ancho. La copia técnica anterior permanece disponible para comparación y edición.</p>',html,flags=re.S)
    path.write_text(html,encoding='utf-8')
    (OUT/'LEEME.txt').write_text('''ParkVision — rediseño visual según la referencia del usuario

Abrir indice.html para las nueve figuras compactas.
La vista inicial utiliza fondo punteado, carriles claros, cajas verdes,
tipografía monoespaciada y lectura horizontal.

SVG y PNG principales: nuevos diagramas compactos.
HTML principal: vista compacta y acceso al detalle de cada figura.
detalle_tecnico/: diagramas completos y las láminas formales previas.
Los tres .bpmn conservan eventos, compuertas, tareas y subprocesos.
Las vistas operativas compactas no sustituyen la notación BPMN completa.
JSON Archify y archify/01–09: fuentes y visores complementarios verificados.
fuentes/rediseno_referencia.py: generador de la familia visual actual.
fuentes/*.visual.json: inventario editable de los objetos visuales.
fuentes/generar.py: generador técnico de la versión inicial.

laminas_carta.docx y laminas_carta.pdf: nueve páginas carta horizontal,
figuras de 25,4 cm y pies de figura. Modelo completo previo en
detalle_tecnico/laminas_formales.docx y .pdf.

entrega_revision.html: matriz, fuentes, límites y textos de reemplazo.
diccionario_datos.md / .csv: 30 tablas y 264 campos, sin cambios funcionales.
evidencia/validacion_entrega.json: controles y huellas de los archivos actuales.
originales/: referencias del informe y captura aportada por el usuario.
version_anterior/: copia local de la entrega previa, sin eliminar originales.

El rediseño no añade implementación ni pruebas de campo. Una cámara Android
MJPEG sigue siendo la capacidad viva documentada. Cuatro cámaras IP,
RTSP/ONVIF, servidor Ubuntu dedicado y consulta remota son propuestas.
La pérdida de imagen o inferencia no convierte la plaza en libre.
El vencimiento durante un hueco conserva incertidumbre sobre continuidad.
La matrícula de una visita se declara manualmente, sin reconocimiento óptico.
''',encoding='utf-8')

def main():
    prepare();sheets=[supervision(),permanence(),faults(),usecases(),components(),data_model(),topology(),infrastructure(),architecture()]
    for s in sheets:
        stem=STEMS[s.n-1];svg=s.svg()
        (OUT/(stem+'.svg')).write_text(svg,encoding='utf-8');(OUT/(stem+'.html')).write_text(viewer(s,svg),encoding='utf-8')
        (OUT/'fuentes'/(stem+'.visual.json')).write_text(json.dumps(s.spec,ensure_ascii=False,indent=2),encoding='utf-8')
    cards=''.join('<article><a href="'+STEMS[s.n-1]+'.html"><img src="'+STEMS[s.n-1]+'.svg" alt="Figura '+str(s.n)+'"><h2>'+f'{s.n:02d}'+' / '+escape(TITLES[s.n-1])+'</h2></a><p><a href="'+STEMS[s.n-1]+'.svg">SVG</a> · <a href="'+STEMS[s.n-1]+'.png">PNG</a> · <a href="detalle_tecnico/'+STEMS[s.n-1]+'.html">Detalle completo</a></p></article>' for s in sheets)
    (OUT/'indice.html').write_text('<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ParkVision IA · Diagramas técnicos</title><style>body{margin:0;background:#f4f5f7;color:#25364a;font:16px Segoe UI,Arial,sans-serif}header,main{max-width:1440px;margin:auto;padding:24px}header{padding-bottom:8px}h1{font-size:28px;margin:0 0 12px}h1:before{content:"";display:inline-block;width:10px;height:10px;border:5px solid #d0e8ee;border-radius:50%;background:#08a3bd;margin-right:12px}p{color:#75869c;line-height:1.6}a{color:#497087;text-decoration:none}section{display:grid;gap:22px;grid-template-columns:repeat(2,minmax(0,1fr))}article{background:white;border:1px solid #e3eaf4;border-radius:16px;overflow:hidden}article img{display:block;width:100%;height:auto}article h2{font-size:16px;margin:12px 20px 6px;font-weight:600}article p{margin:0 20px 16px}nav{display:flex;gap:24px;flex-wrap:wrap;font-size:14px}section article:nth-child(2){grid-column:1/-1}section article:nth-child(2) img{max-width:1100px;margin:auto}@media(max-width:900px){section{grid-template-columns:1fr}header,main{padding:14px}}</style><header><h1>ParkVision IA · Diagramas técnicos</h1><p>Familia visual de la referencia: fondo punteado, carriles claros, cajas verdes y lectura horizontal.</p><nav><a href="entrega_revision.html">Revisión, pies y párrafos</a><a href="laminas_carta.pdf">PDF carta</a><a href="laminas_carta.docx">Word</a><a href="ParkVision_diagramas_archify.zip">Paquete completo</a></nav></header><main><section>'+cards+'</section></main></html>',encoding='utf-8')
    actualizar_revision()
    print(json.dumps({'style':'referencia verde compacta','figures':len(sheets),'previous_version_preserved':True},ensure_ascii=False))
if __name__=='__main__':main()
