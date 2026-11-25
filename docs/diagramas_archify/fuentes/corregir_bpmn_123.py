"""BPMN 2.0.2 formal, con la identidad visual solicitada para cada figura.

Archify conserva la especificación workflow complementaria y sus recibos.
El modelo .bpmn y este renderer conservan la simbología que Archify no ofrece.
No importa ni ejecuta código funcional de ParkVision.
"""
from pathlib import Path
from html import escape
from xml.etree import ElementTree as E
import hashlib, json, shutil, subprocess, textwrap, zipfile

OUT=Path(__file__).resolve().parents[1]; ROOT=OUT.parents[1]
REV=OUT/'revision_bpmn_20261120'; REV.mkdir(exist_ok=True)
STEMS=['figura_01_bpmn_supervision','figura_02_bpmn_permanencia','figura_03_bpmn_fallas']
TITLES=['Proceso BPMN de supervisión de ocupación','Proceso BPMN de control de permanencia y revisión humana','Proceso BPMN de atención de fallas y recuperación']
BN='http://www.omg.org/spec/BPMN/20100524/MODEL'
BD='http://www.omg.org/spec/BPMN/20100524/DI'
DC='http://www.omg.org/spec/DD/20100524/DC'; DI='http://www.omg.org/spec/DD/20100524/DI'
for k,v in [('bpmn',BN),('bpmndi',BD),('dc',DC),('di',DI)]: E.register_namespace(k,v)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def text(x,y,s,size=22,bold=False,anchor='middle',color='#25364a',mono=True):
    family='Consolas,monospace' if mono else 'Segoe UI,Arial,sans-serif'
    return f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{700 if bold else 400}" text-anchor="{anchor}" fill="{color}">{escape(s)}</text>'
def wrap(x,y,s,w=170,size=22,bold=False,mono=True):
    lines=[]
    for part in s.split('\n'):lines+=textwrap.wrap(part,max(6,int(w/(size*(.56 if mono else .51)))),break_long_words=False,break_on_hyphens=False) or ['']
    return ''.join(text(x,y+(i-(len(lines)-1)/2)*size*(1.32 if not mono else 1.18)+size*.33,a,size,bold,mono=mono) for i,a in enumerate(lines))
def rect(x,y,w,h,fill,stroke,r=7,dash=False):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.7"'+(' stroke-dasharray="9 6"' if dash else '')+'/>'

class Model:
    def __init__(self,n,h,lanes):
        self.n=n;self.h=h;self.stem=STEMS[n-1];self.title=TITLES[n-1];self.lanes=lanes;self.nodes={};self.flows=[];self.details={};self.notes=[]
        self.ink='#506a79' if n==1 else '#08b581';self.fill='#e7eff4' if n==1 else '#ddf3e9';self.edge='#506a79' if n==1 else '#93a4b9'
    def node(self,key,lane,x,y,label,kind='serviceTask',w=180,h=90,proposed=False,doc=''):
        if kind in ('startEvent','endEvent'):w=h=44
        if kind=='exclusiveGateway':w=h=56
        self.nodes[key]=dict(id=key,lane=lane,x=x-w/2,y=y-h/2,w=w,h=h,label=label,kind=kind,proposed=proposed,documentation=doc)
        return key
    def flow(self,a,b,label='',via=None,sides=('right','left'),at=None):
        def port(k,s):
            p=self.nodes[k];x,y,w,h=(p[t] for t in ['x','y','w','h'])
            return {'left':(x,y+h/2),'right':(x+w,y+h/2),'top':(x+w/2,y),'bottom':(x+w/2,y+h)}[s]
        pts=[port(a,sides[0]),*(via or []),port(b,sides[1])]
        self.flows.append(dict(id=f'flow_{len(self.flows)+1}',source=a,target=b,label=label,points=pts,at=at))
    def detail(self,key,title,steps,proposed=False):self.details[key]=dict(title=title,steps=steps,proposed=proposed)
    def note(self,y,s):self.notes.append(text(65,y,s,20,anchor='start',color='#40536b',mono=False))
    def art(self,p):
        x,y,w,h=(p[t] for t in ['x','y','w','h']);cx=x+w/2;cy=y+h/2;k=p['kind'];ink=self.ink;mono=self.n!=1
        if k in ('startEvent','endEvent'):
            lx,ly=p.get('labelPos',(cx,cy+64))
            return f'<g data-node="{p["id"]}" data-kind="{k}"><circle cx="{cx}" cy="{cy}" r="22" fill="white" stroke="{ink}" stroke-width="{4.5 if k=="endEvent" else 1.8}"/>'+wrap(lx,ly,p['label'],170,20,mono=mono)+'</g>'
        if k=='exclusiveGateway':
            lx,ly=p.get('labelPos',(cx,y-40))
            return f'<g data-node="{p["id"]}" data-kind="{k}"><polygon points="{cx},{y} {x+w},{cy} {cx},{y+h} {x},{cy}" fill="white" stroke="{ink}" stroke-width="1.8"/>'+text(cx,cy+8,'×',31,True,color=ink,mono=False)+wrap(lx,ly,p['label'],195,21,True,mono=mono)+'</g>'
        art=rect(x,y,w,h,self.fill,ink,7)+wrap(cx,cy-(8 if k=='subProcess' else 0),p['label'],w-22,22,True,mono=mono)
        if k=='subProcess':art+=rect(cx-8,y+h-20,16,14,'white',ink,0)+text(cx,y+h-8,'+',14,True,color=ink)
        return f'<g data-node="{p["id"]}" data-kind="{k}">{art}</g>'
    def svg(self):
        bg=[];edges=[];labels=[]
        if self.n==1:
            header=text(50,62,'Figura 1. '+self.title,30,anchor='start',color='#1b4259',mono=False)
            for i,(name,y,h,proposed) in enumerate(self.lanes):
                bg+=[rect(50,y,1700,h,'#f7f9fa' if i%2==0 else 'white','#c7d5de',0),rect(50,y,85,h,'#e7eef3','#c7d5de',0),f'<g transform="translate(94,{y+h/2}) rotate(-90)">'+text(0,7,name,21,color='#1b4259',mono=False)+'</g>']
        else:
            header=f'<circle cx="20" cy="46" r="14" fill="#d0e8ee"/><circle cx="20" cy="46" r="7" fill="#08a3bd"/>'+text(50,57,'ParkVision IA · '+self.title,28,True,'start','#17243a',False)
            bg.append(rect(8,102,1784,self.h-114,'white','#e3eaf4',22))
            for name,y,h,proposed in self.lanes:
                bg+=[rect(55,y,1720,h,'#fbfdff','#cfdaeb',16,proposed),text(75,y+30,name,20,anchor='start',color='#75869c')]
        for f in self.flows:
            pts=f['points'];edges.append('<path d="M '+' L '.join(f'{x},{y}' for x,y in pts)+f'" fill="none" stroke="{self.edge}" stroke-width="1.8" stroke-linejoin="round" marker-end="url(#arrow)"/>')
            if f['label']:
                x,y=f['at'] or ((pts[0][0]+pts[-1][0])/2,(pts[0][1]+pts[-1][1])/2-12)
                ww=len(f['label'])*12+16;labels+=[rect(x-ww/2,y-21,ww,29,'white','none',2),text(x,y,f['label'],21,color='#50677c',mono=self.n!=1)]
        defs=f'<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1 L9 5 L0 9z" fill="{self.edge}"/></marker></defs>'
        return '<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="'+str(self.h)+'" viewBox="0 0 1800 '+str(self.h)+'" role="img"><title>'+escape(self.title)+'</title>'+defs+rect(0,0,1800,self.h,'white' if self.n==1 else '#f4f5f7','none',0)+header+''.join(bg+edges+[self.art(p) for p in self.nodes.values()]+labels+self.notes)+'</svg>'
    def xml(self):
        defs=E.Element('{'+BN+'}definitions',id=f'Definitions_{self.n}',targetNamespace='urn:parkvision:correccion:20261120',exporter='Archify workflow companion / formal BPMN renderer',exporterVersion='2')
        proc=E.SubElement(defs,'{'+BN+'}process',id=f'Process_{self.n}',name=self.title,isExecutable='false')
        E.SubElement(proc,'{'+BN+'}documentation').text='Proceso operativo analítico no ejecutable. Una piscina organizativa; los carriles separan responsabilidades, por lo que sus conexiones son flujos de secuencia. Los subprocesos son actividades BPMN, no los contenedores de carriles.'
        ls=E.SubElement(proc,'{'+BN+'}laneSet',id=f'Lanes_{self.n}');xl=[]
        for i,(name,_,_,proposed) in enumerate(self.lanes):
            lane=E.SubElement(ls,'{'+BN+'}lane',id=f'Lane_{self.n}_{i}',name=name)
            if proposed:E.SubElement(lane,'{'+BN+'}documentation').text='Procedimiento propuesto; sin módulo de tickets, SLA ni notificación externa implementados.'
            xl.append(lane)
        nodes={}
        def gid(k):return f'f{self.n}_{k}'
        for k,p in self.nodes.items():
            nodes[k]=E.SubElement(proc,'{'+BN+'}'+p['kind'],id=gid(k),name=p['label'])
            if p['documentation'] or p['proposed']:E.SubElement(nodes[k],'{'+BN+'}documentation').text=p['documentation']+(' Procedimiento propuesto, no implementado.' if p['proposed'] else '')
            E.SubElement(xl[p['lane']],'{'+BN+'}flowNodeRef').text=gid(k)
        for f in self.flows:
            a,b=f['source'],f['target'];fid=gid(f['id'])
            E.SubElement(nodes[a],'{'+BN+'}outgoing').text=fid;E.SubElement(nodes[b],'{'+BN+'}incoming').text=fid
        for f in self.flows:
            flow=E.SubElement(proc,'{'+BN+'}sequenceFlow',id=gid(f['id']),sourceRef=gid(f['source']),targetRef=gid(f['target']),**({'name':f['label']} if f['label'] else {}))
            if self.nodes[f['source']]['kind']=='exclusiveGateway':E.SubElement(flow,'{'+BN+'}conditionExpression').text=f['label']
        details={}
        for k,d in self.details.items():
            parent=nodes[k];items=[('startEvent','Inicio'),*[(('manualTask' if d['proposed'] else 'userTask' if k.startswith('review') else 'serviceTask'),s) for s in d['steps']],('endEvent','Fin')]
            inner=[]
            for j,(kind,lab) in enumerate(items):inner.append(E.SubElement(parent,'{'+BN+'}'+kind,id=gid(k+f'_inner_{j}'),name=lab))
            for j in range(len(inner)-1):
                fid=gid(k+f'_inner_flow_{j}');E.SubElement(inner[j],'{'+BN+'}outgoing').text=fid;E.SubElement(inner[j+1],'{'+BN+'}incoming').text=fid
                E.SubElement(parent,'{'+BN+'}sequenceFlow',id=fid,sourceRef=inner[j].get('id'),targetRef=inner[j+1].get('id'))
            details[k]=inner
        dia=E.SubElement(defs,'{'+BD+'}BPMNDiagram',id=f'Diagram_{self.n}');plane=E.SubElement(dia,'{'+BD+'}BPMNPlane',id=f'Plane_{self.n}',bpmnElement=proc.get('id'))
        def shape(pl,k,x,y,w,h,expanded=None):
            args=dict(id='di_'+k,bpmnElement=k)
            if expanded is not None:args['isExpanded']='true' if expanded else 'false'
            sh=E.SubElement(pl,'{'+BD+'}BPMNShape',**args);E.SubElement(sh,'{'+DC+'}Bounds',x=str(x),y=str(y),width=str(w),height=str(h))
        def edge(pl,key,pts):
            el=E.SubElement(pl,'{'+BD+'}BPMNEdge',id='di_'+key,bpmnElement=key)
            for x,y in pts:E.SubElement(el,'{'+DI+'}waypoint',x=str(x),y=str(y))
        for i,(_,y,h,_) in enumerate(self.lanes):shape(plane,f'Lane_{self.n}_{i}',50 if self.n==1 else 55,y,1700 if self.n==1 else 1720,h)
        for k,p in self.nodes.items():shape(plane,gid(k),p['x'],p['y'],p['w'],p['h'],False if p['kind']=='subProcess' else None)
        for f in self.flows:edge(plane,gid(f['id']),f['points'])
        for key,inner in details.items():
            dp=E.SubElement(defs,'{'+BD+'}BPMNDiagram',id=f'Detail_{self.n}_{key}');pl=E.SubElement(dp,'{'+BD+'}BPMNPlane',id=f'DetailPlane_{self.n}_{key}',bpmnElement=gid(key))
            for j,obj in enumerate(inner):
                event=j in (0,len(inner)-1);ww,hh=(44,44) if event else (230,90)
                shape(pl,obj.get('id'),100+j*310-ww/2,145-hh/2,ww,hh)
            for j in range(len(inner)-1):
                edge(pl,gid(key+f'_inner_flow_{j}'),[(100+j*310+(22 if j==0 else 115),145),(100+(j+1)*310-(22 if j+1==len(inner)-1 else 115),145)])
        # BPMN schema order requires all incoming elements before outgoing.
        for obj in nodes.values():
            front=[c for c in obj if c.tag.rsplit('}',1)[-1] in {'documentation','incoming','outgoing'}];rest=[c for c in obj if c not in front]
            order={'documentation':0,'incoming':1,'outgoing':2};obj[:]=sorted(front,key=lambda c:order[c.tag.rsplit('}',1)[-1]])+rest
        E.indent(defs);E.ElementTree(defs).write(OUT/(self.stem+'.bpmn'),encoding='utf-8',xml_declaration=True)
    def detail_svg(self):
        arts=[]
        for i,(key,d) in enumerate(self.details.items()):
            y=110+i*230;arts+=[rect(45,y,1710,200,'white','#cfdaeb',12,d['proposed']),text(70,y+35,d['title']+(' · propuesto' if d['proposed'] else ''),25,True,'start','#25364a',False)]
            steps=['Inicio',*d['steps'],'Fin'];count=len(steps);gap=1480/(count-1)
            for j,s in enumerate(steps):
                x=160+j*gap;event=j in (0,count-1);ww,hh=(44,44) if event else (230,96)
                kind=('startEvent' if j==0 else 'endEvent') if event else ('manualTask' if d['proposed'] else 'userTask' if key.startswith('review') else 'serviceTask')
                p=dict(id=key+f'_detail_{j}',kind=kind,x=x-ww/2,y=y+126-hh/2,w=ww,h=hh,label=s,proposed=False)
                arts.append(self.art(p))
                if j:arts.append(f'<path d="M{x-gap+(22 if j==1 else 115)},{y+126} H{x-ww/2}" stroke="{self.edge}" stroke-width="1.8" marker-end="url(#arrow)"/>')
        h=140+len(self.details)*230
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="{h}" viewBox="0 0 1800 {h}"><defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0 1 L9 5 L0 9z" fill="{self.edge}"/></marker></defs>'+rect(0,0,1800,h,'white','none',0)+text(50,60,f'Figura {self.n} · contenido de los subprocesos [+]',30,True,'start','#1b4259',False)+''.join(arts)+'</svg>'

def supervision():
    m=Model(1,1240,[('Administrador',130,180,False),('Aplicación ParkVision',330,255,False),('Procesador local',605,300,False),('Guardia o conserje',925,180,False)])
    for args in [
      ('start',0,175,230,'Solicitud de monitoreo','startEvent'),('configure',0,360,230,'Configurar cámara y zonas','userTask'),('correct',0,590,230,'Corregir conexión o ajustes','userTask'),
      ('validate',1,360,425,'Validar ajustes y permisos'),('probe',1,590,425,'Probar fuente MJPEG'),('available',1,820,425,'¿Fuente disponible?','exclusiveGateway'),('session',1,1080,425,'Iniciar sesión'),('problem',1,820,535,'Informar conexión'),('panel',1,1570,425,'Mostrar estados y avisos'),
      ('capture',2,300,710,'Capturar fotogramas MJPEG'),('yolo',2,550,710,'Ejecutar YOLO26s'),('fresh',2,800,710,'¿Inferencia válida y reciente?','exclusiveGateway'),('zones',2,1070,710,'Evaluar ocupación','subProcess'),('persist',2,1350,710,'Actualizar estados y eventos'),('gap',2,800,840,'Registrar Sin observación'),
      ('alerts',3,1570,1015,'¿Hay avisos?','exclusiveGateway'),('review',3,1300,1015,'Revisar alertas','subProcess'),('end',3,1080,1015,'Fin de iteración','endEvent')]:m.node(*args)
    m.flow('start','configure');m.flow('configure','validate',sides=('bottom','top'));m.flow('validate','probe');m.flow('probe','available');m.flow('available','session','Sí',at=(950,405));m.flow('available','problem','No',sides=('bottom','top'),at=(860,495));m.flow('problem','correct',sides=('left','top'),via=[(140,535),(140,160),(590,160)]);m.flow('correct','probe',sides=('bottom','top'))
    m.flow('session','capture',sides=('bottom','left'),via=[(1080,580),(180,580),(180,710)]);m.flow('capture','yolo');m.flow('yolo','fresh');m.flow('fresh','zones','Sí',at=(930,690));m.flow('fresh','gap','No',sides=('bottom','top'),at=(840,790));m.flow('zones','persist');m.flow('gap','persist',sides=('right','bottom'),via=[(1350,840)]);m.flow('persist','panel',sides=('right','bottom'),via=[(1570,710)]);m.flow('panel','alerts',sides=('bottom','top'))
    m.flow('alerts','review','Sí',sides=('left','right'),at=(1430,995));m.flow('review','end',sides=('left','right'));m.flow('alerts','end','No',sides=('bottom','bottom'),via=[(1570,1080),(1080,1080)],at=(1460,1070))
    m.detail('zones','Evaluar ocupación de las zonas configuradas',['Leer geometría de zonas','Evaluar detecciones en cada zona','Aplicar confirmación 2 s / 3 s','Preparar estados y eventos'])
    m.detail('review','Revisión humana de alertas',['Consultar evidencia e historial','Confirmar o descartar con motivo','Guardar decisión en AuditEvent'])
    m.nodes['start']['labelPos']=(205,278);m.nodes['end']['labelPos']=(960,1015);m.nodes['alerts']['labelPos']=(1490,950)
    m.note(1155,'Una cámara Android MJPEG en LAN; YOLO se ejecuta fuera de las peticiones web. Vigencia: 0 ≤ edad < 3 s.')
    m.note(1193,'La sesión continúa por iteraciones; Detener la finaliza. La prueba previa es operativa: start no exige probe.')
    return m

def permanence():
    m=Model(2,1160,[('01 / Detección y estancias (servidor local)',170,620,False),('02 / Guardia y revisión',830,200,False)])
    for args in [('start',0,120,310,'Sesión activa','startEvent'),('observations',0,310,310,'Obtener observaciones'),('fresh',0,520,310,'¿Observación reciente?','exclusiveGateway'),('confirm',0,760,310,'Confirmar ocupación','subProcess'),('occupied',0,1000,310,'¿Ocupación confirmada?','exclusiveGateway'),('stay',0,1240,310,'Abrir o actualizar estancia'),('gap',0,520,600,'Marcar hueco y Sin observación'),('release',0,1000,600,'Esperar o estimar liberación'),('time',0,1240,600,'Evaluar tiempo de estancia'),('limit',0,1460,600,'¿Venció el límite?','exclusiveGateway'),('expiry',0,1670,600,'Crear aviso si falta'),('pending',0,1670,750,'¿Aviso pendiente?','exclusiveGateway'),('continue',0,140,600,'Seguir observando','endEvent'),('present',1,1670,925,'Presentar aviso'),('review',1,1390,925,'Revisar vencimiento','subProcess'),('audit',1,1100,925,'Registrar reconocimiento','userTask'),('end',1,860,925,'Seguir monitoreo','endEvent')]:m.node(*args,w=180)
    m.flow('start','observations');m.flow('observations','fresh');m.flow('fresh','confirm','Sí',at=(640,290));m.flow('fresh','gap','No',sides=('bottom','top'),at=(560,455));m.flow('confirm','occupied');m.flow('occupied','stay','Sí',at=(1110,290));m.flow('occupied','release','No',sides=('bottom','top'),at=(1040,460));m.flow('stay','time',sides=('bottom','top'))
    m.flow('gap','time',sides=('bottom','bottom'),via=[(520,740),(1240,740)]);m.flow('release','time',sides=('bottom','bottom'),via=[(1000,700),(1240,700)]);m.flow('time','limit');m.flow('limit','expiry','Sí',at=(1534,580));m.flow('limit','continue','No',sides=('bottom','bottom'),via=[(1460,770),(140,770)],at=(1485,720));m.flow('expiry','pending',sides=('bottom','top'));m.flow('pending','present','Sí',sides=('bottom','top'),at=(1710,830));m.flow('pending','end','No',sides=('right','bottom'),via=[(1775,750),(1775,1010),(860,1010)],at=(1750,785));m.flow('present','review',sides=('left','right'));m.flow('review','audit',sides=('left','right'));m.flow('audit','end',sides=('left','right'))
    m.nodes['continue']['labelPos']=(265,600)
    m.nodes['end']['labelPos']=(735,925)
    m.nodes['pending']['labelPos']=(1540,715)
    next(f for f in m.flows if f['source']=='limit' and f['label']=='No')['at']=(1420,720)
    m.nodes['release']['documentation']='Sin ocupación confirmada se espera; solo muestras válidas de ausencia durante 3 s permiten estimar libre y cerrar la estancia. Una discontinuidad no confirma liberación.'
    m.nodes['audit']['documentation']='El guardia envía el reconocimiento; Django conserva acknowledged_at y registra la decisión en AuditEvent. No cierra LiveStay.'
    m.detail('confirm','Confirmar ocupación y estimar liberación',['Evaluar detecciones por zona','Aplicar 2 s ocupado / 3 s libre','Devolver estado confirmado'])
    m.detail('review','Revisar y reconocer vencimiento',['Consultar evidencia e historial','Verificar continuidad e incertidumbre','Confirmar o descartar con motivo'])
    m.note(1080,'Vigencia: 0 ≤ edad < 3 s, imagen e inferencia coherentes. Liberación estimada solo con muestras válidas.')
    m.note(1120,'Un hueco conserva la incertidumbre y el reloj; puede vencer el plazo. Reconocer un aviso no confirma salida.')
    return m

def faults():
    m=Model(3,1360,[('01 / Detección y recuperación local',170,500,False),('02 / Operación y verificación',710,220,False),('03 / Escalamiento de soporte — propuesto',960,280,True)])
    for args in [('start',0,120,310,'Pérdida o falla','startEvent'),('detect',0,310,310,'Detectar pérdida o error'),('gap',0,550,310,'Registrar hueco y Sin observación'),('diagnose',0,800,310,'Diagnosticar falla','subProcess'),('capture',0,1040,310,'¿Falla de captura?','exclusiveGateway'),('retry',0,1300,310,'Reconectar MJPEG'),('fatal',0,1040,560,'¿Fallo fatal?','exclusiveGateway'),('wait',0,800,560,'Esperar resultado vigente'),('stop',0,1300,560,'Detener; pedir reinicio'),('recovered',0,1580,310,'¿Imagen e inferencia válidas?','exclusiveGateway'),('update',0,1580,560,'Actualizar estado'),('ok',0,1580,650,'Retomar monitoreo','endEvent'),('notify',1,1580,840,'Informar condición en panel'),('review',1,1270,840,'Revisar incidencia','userTask'),('support',1,1000,840,'¿Requiere soporte?','exclusiveGateway'),('action',1,750,840,'Revisar o reiniciar','userTask'),('pending',1,480,840,'Verificación pendiente','endEvent'),('escalate',2,1000,1080,'Escalar al responsable','subProcess'),('verify',2,1250,1080,'Verificar recuperación','manualTask'),('valid',2,1480,1080,'¿Recuperación efectiva?','exclusiveGateway'),('close',2,1680,1080,'Registrar y cerrar','manualTask'),('end',2,1680,1190,'Fin de incidencia','endEvent')]:m.node(*args,w=180,proposed=args[1]==2)
    m.nodes['wait']['x']=1210;m.nodes['stop']['x']=710
    m.nodes['capture']['label']='¿Captura recuperable?'
    m.nodes['capture']['documentation']='Sí: fallo de transporte HTTP/MJPEG con proceso de captura vivo. No: procesamiento o capturador muerto; este último también detiene y requiere reinicio explícito.'
    m.nodes['fatal']['documentation']='Fatal: error de inferencia, proceso de captura o inferencia muerto, preparación mayor de 90 s o solicitud pendiente mayor de 30 s. Esperar GPU, preparar o tener una solicitud pendiente dentro del umbral no es fatal por sí solo.'
    m.nodes['fatal']['labelPos']=(930,490)
    m.nodes['ok']['labelPos']=(1690,650)
    m.nodes['ok']['y']-=5
    m.flow('start','detect');m.flow('detect','gap');m.flow('gap','diagnose');m.flow('diagnose','capture');m.flow('capture','retry','Sí',at=(1170,290));m.flow('capture','fatal','No',sides=('bottom','top'),at=(1080,435));m.flow('fatal','stop','Sí',sides=('left','right'),at=(920,540));m.flow('fatal','wait','No',at=(1170,540));m.flow('retry','recovered');m.flow('wait','recovered',sides=('top','left'),via=[(1300,450),(1460,450),(1460,310)])
    m.flow('recovered','update','Sí',sides=('bottom','top'),at=(1620,450));m.flow('update','ok',sides=('bottom','top'));m.flow('recovered','notify','No',sides=('right','right'),via=[(1770,310),(1770,840)],at=(1750,740));m.flow('stop','notify',sides=('bottom','top'),via=[(800,690),(1580,690)]);m.flow('notify','review',sides=('left','right'));m.flow('review','support',sides=('left','right'));m.flow('support','action','No',sides=('left','right'),at=(875,820));m.flow('action','pending',sides=('left','right'));m.flow('support','escalate','Sí',sides=('bottom','top'),at=(1040,975));m.flow('escalate','verify');m.flow('verify','valid');m.flow('valid','close','Sí',at=(1549,1060));m.flow('close','end',sides=('bottom','top'));m.flow('valid','escalate','No',sides=('bottom','bottom'),via=[(1480,1180),(1000,1180)],at=(1400,1170))
    m.detail('diagnose','Diagnosticar captura y procesamiento',['Comprobar imagen y vigencia','Distinguir captura de procesamiento','Distinguir espera de error fatal'])
    m.detail('escalate','Escalar al responsable y documentar intervención',['Comunicar condición y evidencia','Asignar responsable de revisión','Diagnosticar y ejecutar corrección'],True)
    m.note(1290,'Transporte vivo: timeout 3 s y espera 1 s. Capturador muerto o inferencia fatal: detener y pedir reinicio explícito.')
    m.note(1330,'Inferencia: >30 s por solicitud o >90 s preparando detienen. Soporte y cierre propuestos, sin tickets ni SLA.')
    return m

def backup():
    saved=REV/'anteriores';saved.mkdir(exist_ok=True)
    targets=[OUT/(s+ext) for s in STEMS for ext in ['.svg','.png','.html','.json','.bpmn']]
    targets += [OUT/'fuentes'/(s+ext) for s in STEMS for ext in ['.formal.json','.visual.json']]
    targets += [OUT/n for n in ['indice.html','laminas_carta.docx','laminas_carta.pdf','entrega_revision.html','LEEME.txt']]
    for p in targets:
        if p.exists() and not (saved/p.name).exists():shutil.copy2(p,saved/p.name)
    old=json.loads((OUT/'evidencia/fuentes_manifest.json').read_text(encoding='utf-8'))
    changed=[f['path'] for f in old['files'] if sha(ROOT/f['path'])!=f['sha256']]
    if changed:raise RuntimeError('Hay fuentes distintas del snapshot previo: '+str(changed))
    record={'date':'2026-11-20','source_files_checked':len(old['files']),'sources_unchanged':True,'report':'C:/Users/keple/Downloads/ParkVision_Desarrollo_Implementacion_REVISION_INTEGRAL.docx','other_figures':{p.name:sha(p) for s in ['04','05','06','07','08','09'] for p in OUT.glob('figura_'+s+'*') if p.is_file()}}
    (REV/'evidencia_inicio.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    return old

def native(models,meta):
    # Native workflow summaries supplement, and never replace, formal BPMN.
    summaries=[
      [('admin','Configurar fuente','Cámara Android y zonas','operations/live_views.py',154,190),('validate','Validar permisos','Rol, endpoint y geometría','operations/live_views.py',154,207),('capture','Capturar MJPEG','HTTP privado autorizado','operations/live_transport.py',86,139),('infer','Inferir y evaluar','YOLO independiente; vigencia','operations/live_worker.py',309,390),('state','Actualizar estados','Ocupación o hueco incierto','operations/live_state.py',165,231),('human','Revisar alertas','Decisión guardada en auditoría','operations/notification_reviews.py',58,108)],
      [('observe','Observar la plaza','Imagen e inferencia recientes','operations/live_state.py',77,101),('confirm','Confirmar ocupación','2 s ocupado / 3 s libre','operations/live_state.py',175,220),('stay','Gestionar estancia','Abrir, actualizar o cerrar','operations/live_state.py',190,226),('time','Evaluar permanencia','Incluye huecos inciertos','operations/live_state.py',150,177),('expiry','Registrar aviso único','Sin afirmar identidad continua','operations/live_state.py',149,162),('review','Revisar y reconocer','Confirmar o descartar con motivo','operations/notification_reviews.py',58,108)],
      [('detect','Detectar pérdida','Captura o inferencia obsoleta','operations/live_worker.py',150,179),('gap','Registrar hueco','Sin observación; incertidumbre','operations/live_state.py',165,177),('diagnose','Diagnosticar origen','Captura, espera o fallo fatal','operations/live_worker.py',309,358),('recover','Recuperar o detener','Reintento MJPEG; reinicio explícito','operations/live_transport.py',86,139),('panel','Presentar condición','Estado y motivo en panel','operations/live_views.py',69,101),('operator','Revisar incidencia','Soporte humano sigue propuesto','operations/live_views.py',191,211)]
    ]
    for model,rows in zip(models,summaries):
        folder=REV/f'archify_{model.n:02d}';folder.mkdir(exist_ok=True)
        spec={'schema_version':2,'diagram_type':'workflow','meta':{'title':f'Figura {model.n} · proceso operativo (vista Archify complementaria)','output':f'docs/diagramas_archify/revision_bpmn_20261120/archify_{model.n:02d}/visor.html','quality_profile':'showcase','locale':'es','repository':{'url':meta['origin'],'revision':meta['snapshot_revision'],'link_mode':'local-only'}},'lanes':[{'id':'operation','label':'Secuencia operativa resumida'}],'nodes':[],'edges':[],'mainPath':[r[0] for r in rows],'cards':[{'dot':'cyan','title':'Fuente formal','items':['El SVG principal y el archivo .bpmn contienen eventos, compuertas y subprocesos.','Este renderer workflow de Archify no valida ni dibuja semántica BPMN 2.0.2.']},{'dot':'slate','title':'Límite de evidencia','items':['Inspección estática de la copia local; sin pruebas de cámara, base de datos o rendimiento.','El soporte técnico futuro no se presenta como implementación.']}]}
        for j,(key,label,sub,path,a,b) in enumerate(rows):
            b=min(b,len((Path(meta['snapshot_root'])/path).read_text(encoding='utf-8').splitlines()))
            spec['nodes'].append({'id':key,'lane':'operation','col':j,'type':'backend','label':label,'sublabel':sub,'width':168,'sources':[{'path':path,'line':a,'end_line':b}]})
            if j:spec['edges'].append({'id':f'edge{j}','from':rows[j-1][0],'to':key})
        if model.n==3:
            spec['lanes']=[{'id':'operation','label':'Detección y diagnóstico'},{'id':'recovery','label':'Recuperación y revisión'}]
            for j,node in enumerate(spec['nodes']):
                if j>=3:node['lane']='recovery';node['col']=j-1
        (folder/'candidate.json').write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding='utf-8')
        (OUT/(model.stem+'.json')).write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding='utf-8')

def main():
    meta=backup();models=[supervision(),permanence(),faults()]
    for m in models:
        svg=m.svg();(OUT/(m.stem+'.svg')).write_text(svg,encoding='utf-8');m.xml()
        detail=m.detail_svg();(OUT/(m.stem+'_subprocesos.svg')).write_text(detail,encoding='utf-8')
        source=json.dumps({'figure':m.n,'title':m.title,'lanes':m.lanes,'nodes':list(m.nodes.values()),'flows':m.flows,'subprocesses':m.details},ensure_ascii=False,indent=2)
        for suffix in ['.bpmn.visual.json','.formal.json','.visual.json']:(OUT/'fuentes'/(m.stem+suffix)).write_text(source,encoding='utf-8')
        nav=f'<a href="indice.html">Galería de figuras</a><a href="{m.stem}.png">PNG</a><a href="{m.stem}.svg">SVG</a><a href="{m.stem}.bpmn">Modelo BPMN 2.0.2</a><a href="revision_bpmn_20261120/archify_{m.n:02d}/visor.html">Archify complementario</a><a href="revision_bpmn_20261120/revision.html">Cambios y comprobación</a>'
        page='<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+escape(m.title)+'</title><style>body{margin:0;background:#f4f5f7;font:17px Segoe UI,Arial;color:#25364a}nav{display:flex;gap:20px;flex-wrap:wrap;padding:18px;background:white}a{color:#1b6075}main{max-width:1800px;margin:auto}main>svg{display:block;width:100%;height:auto}details{margin:22px;padding:18px;background:white;border:1px solid #cfdaeb;border-radius:12px}summary{cursor:pointer}details svg{width:100%;height:auto}p{padding:0 22px}@media print{nav,details{display:none}body{background:white}}</style><nav>'+nav+'</nav><main>'+svg+'<details><summary>Contenido de los subprocesos [+]</summary>'+detail+'</details></main><p>Una piscina organizativa, responsabilidades en carriles y flujos de secuencia. Los subprocesos colapsados tienen contenido en el modelo BPMN y en el detalle desplegable. El borde discontinuo delimita alcance propuesto; las secuencias BPMN mantienen línea continua.</p></html>'
        (OUT/(m.stem+'.html')).write_text(page,encoding='utf-8')
    native(models,meta)
    index=(OUT/'indice.html').read_text(encoding='utf-8')
    if 'revision_bpmn_20261120/revision.html' not in index:index=index.replace('<section>','<p><a href="revision_bpmn_20261120/revision.html">Corrección formal de figuras 1, 2 y 3 · criterio 2.1.2.3</a></p><section>',1)
    (OUT/'indice.html').write_text(index,encoding='utf-8')
    print(json.dumps({'BPMN':len(models),'subprocesses':[len(m.details) for m in models],'functional_code_modified':False},ensure_ascii=False))
if __name__=='__main__':main()
