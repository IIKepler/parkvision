"""Fuentes editoriales y formales; Archify conserva una vista complementaria tipada.

No importa ParkVision ni abre la base de datos. Regeneración: python generar.py.
"""
from pathlib import Path
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
import json, math, textwrap

OUT=Path(__file__).resolve().parents[1]
W=1400
INK='#263f50'; EDGE='#6a879c'; BLUE='#edf4fa'; TEAL='#e4f2f0'; GRAY='#f3f5f7'; WHITE='#ffffff'
STEMS=['figura_01_bpmn_supervision','figura_02_bpmn_permanencia','figura_03_bpmn_fallas','figura_04_uml_casos_uso','figura_05_uml_componentes','figura_06_modelo_datos','figura_07_topologia_comunicaciones','figura_08_infraestructura','figura_09_arquitectura']
TITLES=['BPMN · Supervisión de ocupación','BPMN · Control de permanencia','BPMN · Atención de fallas y alertas','UML · Casos de uso','UML · Componentes e interfaces','Modelo lógico de datos y relaciones','Topología de comunicaciones','Infraestructura TI propuesta','Arquitectura lógica de ParkVision']
BN='http://www.omg.org/spec/BPMN/20100524/MODEL'; BD='http://www.omg.org/spec/BPMN/20100524/DI'; DC='http://www.omg.org/spec/DD/20100524/DC'; DI='http://www.omg.org/spec/DD/20100524/DI'
for prefix,ns in [('bpmn',BN),('bpmndi',BD),('dc',DC),('di',DI)]:ET.register_namespace(prefix,ns)

def esc(s):return escape(str(s),{'"':'&quot;'})
def text(x,y,label,size=26,bold=False,anchor='middle',fill=INK):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-family="Arial, sans-serif" font-weight="{700 if bold else 400}" fill="{fill}">{esc(label)}</text>'
def wrap(x,y,label,width=180,size=26,bold=False):
    lines=[]
    for part in str(label).split('\n'):
        lines+=textwrap.wrap(part,max(8,int(width/(size*.50))),break_long_words=False,break_on_hyphens=False) or ['']
    return ''.join(text(x,y+(i-(len(lines)-1)/2)*size*1.13+size*.34,line,size,bold) for i,line in enumerate(lines))
def rect(x,y,w,h,fill=WHITE,dash=False,r=9,stroke=EDGE):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}" stroke="{stroke}" stroke-width="1.8"'+(' stroke-dasharray="10 7"' if dash else '')+'/>'
def path(pts,arrow='tip',dash=False,width=2):
    return '<path d="M '+' L '.join(f'{x},{y}' for x,y in pts)+f'" fill="none" stroke="{EDGE}" stroke-width="{width}" stroke-linejoin="round"'+(' stroke-dasharray="10 7"' if dash else '')+(f' marker-end="url(#{arrow})"' if arrow else '')+'/>'
def label(x,y,s,size=24):
    width=len(s)*size*.51+18
    return f'<g class="edge-label">{rect(x-width/2,y-size*.82,width,size*1.2,r=2,stroke="none")}{text(x,y,s,size)}</g>'
status_tag=label

class Figure:
    def __init__(self,n,h,subtitle):
        self.n=n;self.stem=STEMS[n-1];self.title=TITLES[n-1];self.h=h;self.subtitle=subtitle
        self.bg=[];self.edges=[];self.nodes=[];self.labels=[];self.boxes={};self.spec={'figure':n,'title':self.title,'height':h,'subtitle':subtitle,'objects':[],'relations':[]}
    def group(self,x,y,w,h,title,proposed=False):
        self.bg+=[rect(x,y,w,h,GRAY,proposed),text(x+18,y+33,title,26,True,'start')]
    def box(self,key,x,y,w,h,title,sub='',fill=BLUE,proposed=False,component=False):
        self.boxes[key]=(x,y,w,h)
        art=rect(x,y,w,h,fill,proposed)
        if component:
            art+=rect(x+w-37,y+12,23,27,WHITE,r=0)+rect(x+w-43,y+17,12,6,WHITE,r=0)+rect(x+w-43,y+28,12,6,WHITE,r=0)
        if sub:
            chunks=[]
            for value,size,bold in [(title,26,True),(sub,24,False)]:
                for part in value.split('\n'):
                    available=w-78 if component and bold else w-28
                    chunks.extend((line,size,bold) for line in textwrap.wrap(part,max(8,int(available/(size*.5))),break_long_words=False,break_on_hyphens=False))
            line_height=28;top=y+h/2-(len(chunks)-1)*line_height/2
            art+=''.join(text(x+w/2,top+j*line_height+size*.34,line,size,bold) for j,(line,size,bold) in enumerate(chunks))
        else:art+=wrap(x+w/2,y+h/2,title,w-28,26)
        self.nodes.append(f'<g data-node="{key}">{art}</g>')
        self.spec['objects'].append(dict(id=key,kind='component' if component else 'box',x=x,y=y,w=w,h=h,label=title,sublabel=sub,proposed=proposed))
    def line(self,a,b,s='',pts=None,dash=False,arrow='tip',at=None):
        if pts is None:
            x,y,w,h=self.boxes[a];X,Y,U,V=self.boxes[b]
            if abs(y+h/2-Y-V/2)<4:pts=[(x+w,y+h/2),(X,Y+V/2)] if X>x else [(x,y+h/2),(X+U,Y+V/2)]
            elif abs(x+w/2-X-U/2)<4:pts=[(x+w/2,y+h),(X+U/2,Y)] if Y>y else [(x+w/2,y),(X+U/2,Y+V)]
            else:pts=[(x+w/2,y+h),(x+w/2,(y+h+Y)/2),(X+U/2,(y+h+Y)/2),(X+U/2,Y)]
        self.edges.append(path(pts,arrow,dash))
        if s:
            if at is None:at=((pts[0][0]+pts[-1][0])/2,(pts[0][1]+pts[-1][1])/2-12)
            self.labels.append(label(*at,s))
        self.spec['relations'].append(dict(source=a,target=b,label=s,points=pts,proposed=dash,arrow=arrow))
    def note(self,x,y,s,width=1300,size=24):self.labels.append(wrap(x,y,s,width,size))
    def svg(self):
        defs=f'<defs><marker id="tip" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="8" markerHeight="8" orient="auto"><path d="M1 1 L11 6 L1 11 Z" fill="{EDGE}"/></marker><marker id="open" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="8" markerHeight="8" orient="auto"><path d="M1 1 L11 6 L1 11" fill="none" stroke="{EDGE}" stroke-width="1.5"/></marker><marker id="triangle" viewBox="0 0 12 12" refX="11" refY="6" markerWidth="10" markerHeight="10" orient="auto"><path d="M1 1 L11 6 L1 11 Z" fill="white" stroke="{EDGE}"/></marker></defs>'
        header=text(24,40,f'Figura {self.n}. {self.title}',34,True,'start')+text(24,77,self.subtitle,24,False,'start')
        footer=text(24,self.h-20,'ParkVision · 20-11-2026 · Inspección estática; validación en terreno pendiente.',24,False,'start')
        return f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{self.h}" viewBox="0 0 {W} {self.h}" role="img" aria-label="{esc(self.title)}"><title>{esc(self.title)}</title>{defs}{rect(0,0,W,self.h,WHITE,r=0,stroke="none")}{header}'+''.join(self.bg+self.edges+self.nodes+self.labels)+footer+'</svg>'

class Process(Figure):
    def __init__(self,n,h,subtitle,lanes):
        super().__init__(n,h,subtitle);self.lanes=lanes;self.bnodes={};self.bedges=[];self.subs={}
        self.defs=ET.Element('{'+BN+'}definitions',id='Definitions_'+str(n),targetNamespace='urn:parkvision:diagramas:20261120',exporter='ParkVision documentation / Archify companion',exporterVersion='1')
        self.proc=ET.SubElement(self.defs,'{'+BN+'}process',id='Process_'+str(n),name=self.title,isExecutable='false')
        self.laneset=ET.SubElement(self.proc,'{'+BN+'}laneSet',id='LaneSet_'+str(n))
        self.xlanes=[]
        for i,(name,y,hh) in enumerate(lanes):
            self.bg +=[rect(24,y,1352,hh,GRAY if i%2 else BLUE,r=0),rect(24,y,63,hh,TEAL,r=0),f'<g transform="translate(57,{y+hh/2}) rotate(-90)">{wrap(0,0,name,hh-28,24)}</g>']
            self.xlanes.append(ET.SubElement(self.laneset,'{'+BN+'}lane',id=f'Lane_{n}_{i}',name=name))
    def task(self,key,lane,x,y,label,kind='serviceTask',w=190,h=106,proposed=False,children=None):
        gid=f'f{self.n}_{key}'; parent=self.proc
        obj=ET.SubElement(parent,'{'+BN+'}'+kind,id=gid,name=label)
        if proposed:ET.SubElement(obj,'{'+BN+'}documentation').text='Propuesta, no implementada. Procedimiento humano sujeto a validación del recinto.'
        ET.SubElement(self.xlanes[lane],'{'+BN+'}flowNodeRef').text=gid
        art=rect(x-w/2,y-h/2,w,h,TEAL if kind=='userTask' else WHITE,r=10)
        if kind=='subProcess':art+=rect(x-8,y+h/2-18,16,15,WHITE,r=0)+text(x,y+h/2-5,'+',14,True)
        elif kind=='userTask':art+=f'<circle cx="{x-w/2+18}" cy="{y-h/2+15}" r="5" fill="none" stroke="{EDGE}"/><path d="M{x-w/2+11} {y-h/2+29}v-5q7-8 14 0v5" stroke="{EDGE}" fill="none"/>'
        elif kind=='serviceTask':art+=text(x-w/2+10,y-h/2+17,'⚙',16)
        art+=wrap(x,y-(10 if kind=='subProcess' else 0),label,w-24,24)
        if proposed:art+=status_tag(x,y+h/2+29,'Propuesto',24)
        self.nodes.append(f'<g data-node="{key}">{art}</g>');self.boxes[key]=(x-w/2,y-h/2,w,h);self.bnodes[key]=(obj,lane,kind)
        self.spec['objects'].append(dict(id=key,kind=kind,lane=lane,x=x-w/2,y=y-h/2,w=w,h=h,label=label,proposed=proposed))
        return obj
    def event(self,key,lane,x,y,label,end=False):
        kind='endEvent' if end else 'startEvent';gid=f'f{self.n}_{key}'
        obj=ET.SubElement(self.proc,'{'+BN+'}'+kind,id=gid,name=label);ET.SubElement(self.xlanes[lane],'{'+BN+'}flowNodeRef').text=gid
        self.nodes +=[f'<g data-node="{key}"><circle cx="{x}" cy="{y}" r="21" fill="white" stroke="{EDGE}" stroke-width="{4 if end else 2}"/>{wrap(x+20 if x<200 else x,y+52,label,150,24)}</g>']
        self.boxes[key]=(x-21,y-21,42,42);self.bnodes[key]=(obj,lane,kind)
        self.spec['objects'].append(dict(id=key,kind=kind,lane=lane,x=x-21,y=y-21,w=42,h=42,label=label))
    def gate(self,key,lane,x,y,label):
        obj=ET.SubElement(self.proc,'{'+BN+'}exclusiveGateway',id=f'f{self.n}_{key}',name=label);ET.SubElement(self.xlanes[lane],'{'+BN+'}flowNodeRef').text=f'f{self.n}_{key}'
        self.nodes +=[f'<g data-node="{key}"><polygon points="{x},{y-39} {x+43},{y} {x},{y+39} {x-43},{y}" fill="white" stroke="{EDGE}" stroke-width="2"/>{text(x,y+9,"×",31,True)}{wrap(x-105 if key=="fatal" else x,y-77,label,205,24,True)}</g>']
        self.boxes[key]=(x-43,y-39,86,78);self.bnodes[key]=(obj,lane,'exclusiveGateway')
        self.spec['objects'].append(dict(id=key,kind='exclusiveGateway',lane=lane,x=x-43,y=y-39,w=86,h=78,label=label))
    def flow(self,a,b,s='',pts=None,at=None,default=False):
        self.line(a,b,s,pts=pts,at=at)
        fid=f'f{self.n}_flow_{len(self.bedges)}';src=self.bnodes[a][0];dst=self.bnodes[b][0]
        obj=ET.SubElement(self.proc,'{'+BN+'}sequenceFlow',id=fid,sourceRef=src.get('id'),targetRef=dst.get('id'),**({'name':s} if s else {}))
        if src.tag.endswith('exclusiveGateway'):
            if default:src.set('default',fid)
            else:ET.SubElement(obj,'{'+BN+'}conditionExpression').text=s or 'Condición descrita en documentación'
        ET.SubElement(src,'{'+BN+'}outgoing').text=fid;ET.SubElement(dst,'{'+BN+'}incoming').text=fid
        self.bedges.append((fid,self.spec['relations'][-1]['points']))
    def detail(self,key,y,title,steps,proposed=False):
        """Subproceso expandido, mismo identificador semántico que la actividad [+]."""
        parent=self.bnodes[key][0];self.group(24,y,1352,210,title,proposed)
        self.subs[key]=[]
        labels=['Inicio',*steps,'Fin'];count=len(labels);gap=1280/(count-1)
        for i,lab in enumerate(labels):
            cx=60+i*gap;cy=y+120;gid=f'f{self.n}_{key}_inner_{i}'
            kind='startEvent' if i==0 else 'endEvent' if i==count-1 else 'exclusiveGateway' if key=='evaluate' and i==2 else 'userTask' if proposed or (key in {'review','review2'} and i<count-2) else 'serviceTask'
            obj=ET.SubElement(parent,'{'+BN+'}'+kind,id=gid,name=lab)
            if kind in {'startEvent','endEvent'}:
                ww=hh=36;art=f'<circle cx="{cx}" cy="{cy}" r="18" fill="white" stroke="{EDGE}" stroke-width="{4 if kind=="endEvent" else 2}"/>'
            elif kind=='exclusiveGateway':
                ww=hh=78
                art=f'<polygon points="{cx},{cy-39} {cx+39},{cy} {cx},{cy+39} {cx-39},{cy}" fill="white" stroke="{EDGE}" stroke-width="2"/>'+text(cx,cy+9,'×',31,True)+wrap(cx,cy-62,'¿Plazo vencido?',225,24,True)
            else:
                ww=min(245,gap-50);hh=132;art=rect(cx-ww/2,cy-hh/2,ww,hh,TEAL if kind=='userTask' else WHITE)+wrap(cx,cy,lab,ww-16,24)
            self.nodes.append(f'<g data-subnode="{gid}">{art}</g>');self.subs[key].append((gid,cx-ww/2,cy-hh/2,ww,hh))
            if i:
                prev=self.subs[key][-2];fid=f'{gid}_flow';flow=ET.SubElement(parent,'{'+BN+'}sequenceFlow',id=fid,sourceRef=prev[0],targetRef=gid)
                pts=[(prev[1]+prev[3],cy),(cx-ww/2,cy)];self.edges.append(path(pts));self.bedges.append((fid,pts))
                if key=='evaluate' and i==3:
                    flow.set('name','Sí');ET.SubElement(flow,'{'+BN+'}conditionExpression').text='ahora >= started_at + limit_seconds'
                    self.labels.append(label((pts[0][0]+pts[1][0])/2,cy-12,'Sí'))
        if key=='evaluate':
            gate=self.subs[key][2];end=self.subs[key][-1];fid=f'f{self.n}_{key}_inner_skip'
            node=next(x for x in parent if x.get('id')==gate[0]);node.set('default',fid)
            ET.SubElement(parent,'{'+BN+'}sequenceFlow',id=fid,name='No',sourceRef=gate[0],targetRef=end[0])
            cy=y+120;pts=[(gate[1]+39,cy+39),(gate[1]+39,y+198),(end[1]+18,y+198),(end[1]+18,cy+18)]
            self.edges.append(path(pts));self.bedges.append((fid,pts));self.labels.append(label(gate[1]+72,y+190,'No'))
        self.spec.setdefault('subprocess_details',[]).append(dict(id=key,title=title,steps=steps,proposed=proposed))
    def save_bpmn(self):
        # BPMN prescribes incoming/outgoing before task specifics; the authoring
        # API appends them after documentation, then stable-partitions children.
        for obj,_,_ in self.bnodes.values():
            ch=list(obj);front=[x for x in ch if x.tag.rsplit('}',1)[-1] in {'documentation','incoming','outgoing'}];rest=[x for x in ch if x not in front]
            order={'documentation':0,'incoming':1,'outgoing':2}
            obj[:]=sorted(front,key=lambda x:order[x.tag.rsplit('}',1)[-1]])+rest
        dia=ET.SubElement(self.defs,'{'+BD+'}BPMNDiagram',id=f'Diagram_{self.n}')
        plane=ET.SubElement(dia,'{'+BD+'}BPMNPlane',id=f'Plane_{self.n}',bpmnElement=self.proc.get('id'))
        def shape(parent,gid,bb,expanded=None):
            attrs={'id':'di_'+gid,'bpmnElement':gid}
            if expanded is not None:attrs['isExpanded']='true' if expanded else 'false'
            sh=ET.SubElement(parent,'{'+BD+'}BPMNShape',attrs);ET.SubElement(sh,'{'+DC+'}Bounds',{k:str(v) for k,v in zip(('x','y','width','height'),bb)})
        for i,(_,y,hh) in enumerate(self.lanes):shape(plane,f'Lane_{self.n}_{i}',(24,y,1352,hh))
        for key,(obj,lane,kind) in self.bnodes.items():shape(plane,obj.get('id'),self.boxes[key],False if kind=='subProcess' else None)
        for fid,pts in self.bedges:
            if '_inner_' in fid:continue
            edge=ET.SubElement(plane,'{'+BD+'}BPMNEdge',id='di_'+fid,bpmnElement=fid)
            for x,y in pts:ET.SubElement(edge,'{'+DI+'}waypoint',x=str(x),y=str(y))
        for key,items in self.subs.items():
            dd=ET.SubElement(self.defs,'{'+BD+'}BPMNDiagram',id=f'Detail_{self.n}_{key}')
            pp=ET.SubElement(dd,'{'+BD+'}BPMNPlane',id=f'DetailPlane_{self.n}_{key}',bpmnElement=f'f{self.n}_{key}')
            for gid,x,y,w,h in items:shape(pp,gid,(x,y,w,h))
            for fid,pts in self.bedges:
                if f'_{key}_inner_' not in fid:continue
                ee=ET.SubElement(pp,'{'+BD+'}BPMNEdge',id='di_'+fid,bpmnElement=fid)
                for x,y in pts:ET.SubElement(ee,'{'+DI+'}waypoint',x=str(x),y=str(y))
        ET.indent(self.defs);ET.ElementTree(self.defs).write(OUT/(self.stem+'.bpmn'),encoding='utf-8',xml_declaration=True)

def supervision():
    f=Process(1,1180,'Una cámara Android MJPEG local · tareas humanas y automáticas separadas', [('Administrador',110,180),('Sistema ParkVision',290,270),('Procesador local',560,170),('Guardia o conserje',730,160)])
    f.event('start',0,140,195,'Inicio')
    f.task('configure',0,345,195,'Configurar cámara y zonas',kind='userTask')
    f.task('validate',1,345,375,'Validar rol, endpoint y geometría')
    f.gate('valid',1,590,375,'¿Válida?')
    f.task('correct',0,590,195,'Corregir datos',kind='userTask',w=175)
    f.task('capture',2,590,645,'Recibir fotogramas MJPEG',w=180)
    f.task('yolo',2,815,645,'Ejecutar YOLO local',w=175)
    f.task('zones',2,1050,645,'Evaluar zonas y confirmaciones',w=190)
    f.gate('fresh',1,1050,375,'¿Observación vigente?')
    f.task('persist',1,1240,375,'Actualizar estados y eventos',w=180)
    f.task('unknown',1,830,490,'Sin observación; abrir hueco',w=210,h=100)
    f.task('present',3,1240,810,'Consultar panel autenticado',kind='userTask',w=180)
    f.gate('has_alert',3,1050,810,'¿Hay avisos?')
    f.task('review',3,820,810,'Revisar avisos',kind='subProcess',w=225)
    f.event('end',3,600,810,'Ciclo revisado',True)
    f.flow('start','configure');f.flow('configure','validate');f.flow('validate','valid')
    f.flow('valid','correct','No',at=(485,285),pts=[(547,375),(485,375),(485,195),(502.5,195)],default=True)
    f.flow('correct','configure',pts=[(502.5,195),(440,195)])
    f.flow('valid','capture','Sí',at=(620,520));f.flow('capture','yolo');f.flow('yolo','zones')
    f.flow('zones','fresh',pts=[(1050,592),(1050,414)])
    f.flow('fresh','persist','Sí',at=(1125,357))
    f.flow('fresh','unknown','No',pts=[(1007,375),(970,375),(970,490),(935,490)],at=(985,467),default=True)
    f.flow('persist','present',pts=[(1240,428),(1350,428),(1350,810),(1330,810)])
    f.flow('unknown','present',pts=[(725,490),(705,490),(705,746),(1240,746),(1240,757)])
    f.flow('present','has_alert');f.flow('has_alert','review','Sí',at=(965,794));f.flow('review','end')
    f.flow('has_alert','end','No',pts=[(1050,849),(1050,900),(470,900),(470,810),(579,810)],at=(1040,882),default=True)
    f.detail('review',910,'Subproceso [+] · revisión humana implementada', ['Consultar evidencia e historial','Confirmar o descartar; aportar motivo','Guardar decisión en AuditEvent'])
    return f

def permanence():
    f=Process(2,1490,'Plazo desde started_at · un hueco mantiene incertidumbre y no identifica al vehículo', [('Reglas locales',110,440),('Aplicación Django',550,170),('Guardia o conserje',720,180)])
    f.event('start',0,135,215,'Nueva evaluación')
    f.task('state',0,330,215,'Obtener estado de plaza',w=180)
    f.gate('fresh',0,565,215,'¿Muestra vigente?')
    f.task('confirm',0,830,215,'Confirmar ocupado ≥2 s; libre ≥3 s',w=230)
    f.task('stay',0,1150,215,'Abrir o actualizar estancia; cerrar si libre',w=270)
    f.task('gap',0,565,445,'Sin observación; conservar estancia incierta',w=255,h=120)
    f.task('evaluate',0,1150,445,'Evaluar permanencia',kind='subProcess',w=250)
    f.gate('alert',1,1150,635,'¿Aviso registrado?')
    f.event('noalert',1,850,635,'Sin nuevo aviso',True)
    f.task('review2',2,1150,810,'Revisar alerta y continuidad',kind='subProcess',w=250)
    f.event('end',2,830,810,'Decisión registrada',True)
    f.flow('start','state');f.flow('state','fresh');f.flow('fresh','confirm','Sí',at=(685,199));f.flow('confirm','stay');f.flow('stay','evaluate')
    f.flow('fresh','gap','No',at=(605,355),default=True);f.flow('gap','evaluate','Evaluar también el plazo',at=(850,425))
    f.flow('evaluate','alert',pts=[(1275,445),(1340,445),(1340,635),(1193,635)]);f.flow('alert','noalert','No',at=(994,618),default=True);f.flow('alert','review2','Sí',at=(1180,722));f.flow('review2','end')
    f.detail('evaluate',920,'Subproceso [+] · evaluación automática de permanencia', ['Recorrer estancias abiertas con límite','Comparar ahora ≥ inicio + límite','Vencido: crear LiveExpiry único; motivo según incertidumbre'])
    f.detail('review2',1150,'Subproceso [+] · decisión humana implementada', ['Consultar historial; comprobar posibles cambios de vehículo','Confirmar o descartar con motivo','Guardar decisión; reconocer aviso sin cerrar estancia'])
    f.note(700,1390,'Vigencia: 0 ≤ edad < 3 s. El vencimiento puede emitirse durante el hueco; no prueba ocupación continua.',size=24)
    return f

def faults():
    f=Process(3,1500,'Recuperación del prototipo y procedimiento de soporte propuesto, con alcance explícito', [('Procesador local',110,440),('Sistema ParkVision',550,175),('Guardia o conserje',725,185)])
    f.event('start',0,140,215,'Imagen o resultado obsoleto')
    f.task('gap',0,360,215,'Registrar gap y estado desconocido',w=220)
    f.task('diagnose',0,650,215,'Diagnosticar origen de falla',kind='subProcess',w=250)
    f.gate('transport',0,930,215,'¿Falla de captura?')
    f.task('retry',0,1190,215,'Reintentar conexión MJPEG',w=220)
    f.task('stop',0,930,445,'Inferencia fatal: Error y detener; reinicio explícito',w=280,h=125)
    f.gate('fatal',0,650,445,'¿Falla fatal?')
    f.task('wait',0,360,445,'Esperar resultado; conservar incertidumbre',w=250,h=125)
    f.task('recovered',0,1200,445,'Registrar recovered; reiniciar confirmaciones',w=225,h=125)
    f.gate('recover',1,1190,635,'¿Recuperada?')
    f.task('notify',1,650,635,'Presentar estado y motivo en panel',w=250)
    f.task('review',2,650,815,'Revisar incidencia; volver a iniciar si procede',kind='userTask',w=270)
    f.gate('need',2,930,815,'¿Requiere soporte?')
    f.task('escalate',2,1200,815,'Escalar y comprobar recuperación',kind='subProcess',w=250,proposed=True)
    f.event('end',2,350,815,'Revisión completada',True)
    f.flow('start','gap');f.flow('gap','diagnose');f.flow('diagnose','transport');f.flow('transport','retry','Sí',at=(1060,198))
    f.flow('transport','fatal','No',at=(820,316),pts=[(930,254),(930,320),(650,320),(650,406)],default=True)
    f.flow('fatal','stop','Sí',at=(745,428));f.flow('fatal','wait','No',at=(540,428),default=True)
    f.flow('wait','notify',pts=[(360,507.5),(360,635),(525,635)])
    f.flow('retry','recover',pts=[(1300,215),(1343,215),(1343,635),(1233,635)])
    f.flow('stop','notify',pts=[(930,507.5),(930,580),(650,580),(650,582.5)])
    f.flow('recover','notify','No',at=(920,615),pts=[(1147,635),(775,635)],default=True)
    f.flow('recover','recovered','Sí',at=(1095,555),pts=[(1147,635),(1100,635),(1100,535),(1200,535),(1200,507.5)])
    f.flow('recovered','notify',pts=[(1200,507.5),(1200,520),(650,520),(650,582.5)])
    f.flow('notify','review');f.flow('review','need');f.flow('need','escalate','Sí',at=(1065,798))
    f.flow('need','end','No',at=(620,890),pts=[(930,854),(930,904),(240,904),(240,815),(329,815)],default=True)
    f.flow('escalate','end',pts=[(1200,868),(1200,917),(210,917),(210,815),(329,815)])
    f.detail('diagnose',930,'Subproceso [+] · diagnóstico y recuperación existentes', ['Comprobar captura y edad <3 s','Transporte: timeout 3 s y espera 1 s; reconectar','Inferencia: error o timeout 30/90 s detiene el monitoreo'])
    f.detail('escalate',1160,'Subproceso [+] · soporte propuesto, sin módulo de tickets implementado', ['Registrar caso y derivar al responsable','Diagnosticar red, alimentación o proceso; recuperar','Verificar imagen + inferencia; registrar evidencia y cerrar'],True)
    f.note(700,1422,'Recuperada = imagen e inferencia vigentes (<3 s). Se guardan gap/recovered; tickets, SLA y avisos externos son propuestas.',size=24)
    return f

def usecases():
    f=Figure(4,1460,'Actores reales: Administrador y Guardia · fuente MJPEG fuera de los actores humanos')
    f.group(310,110,1060,1110,'ParkVision')
    def actor(key,x,y,lab):
        f.boxes[key]=(x-25,y-65,50,130)
        f.nodes.append(f'<g data-node="{key}"><circle cx="{x}" cy="{y-50}" r="17" fill="white" stroke="{EDGE}" stroke-width="2"/>'+path([(x,y-33),(x,y+15)],'')+path([(x-31,y-15),(x+31,y-15)],'')+path([(x-28,y+50),(x,y+15),(x+28,y+50)],'')+text(x,y+88,lab,27,True)+'</g>')
    actor('admin',145,310,'Administrador');actor('guard',145,875,'Guardia')
    cases=[('auth',505,215,'Autenticarse',False),('users',1080,215,'Administrar usuarios y roles',False),('camera',1080,400,'Configurar cámara y zonas',False),('occupancy',505,400,'Consultar ocupación y mapa',False),('monitor',505,585,'Ver cámara; iniciar o detener análisis',False),('alerts',1080,585,'Revisar avisos y decisiones',False),('records',505,770,'Consultar registros visibles',False),('visit',1080,770,'Registrar visita y salida manual',False),('limit',505,955,'Ajustar límite de plaza de visita',False),('multi',1080,955,'Integrar hasta cuatro cámaras IP',True),('authorization',1080,1130,'Gestionar autorizaciones completas',True)]
    for key,x,y,lab,future in cases:
        f.boxes[key]=(x-225,y-67,450,134)
        f.nodes.append(f'<g data-node="{key}"><ellipse cx="{x}" cy="{y}" rx="225" ry="67" fill="{TEAL if future else BLUE}" stroke="{EDGE}" stroke-width="1.8"'+(' stroke-dasharray="10 7"' if future else '')+'/>'+wrap(x,y-8 if future else y,lab,395,26)+(text(x,y+45,'Propuesta, no implementada',24,True) if future else '')+'</g>')
        f.spec['objects'].append(dict(id=key,kind='useCase',x=x-225,y=y-67,w=450,h=134,label=lab,proposed=future))
    # Associations share actor ports; orthogonal trunks stay outside ellipses.
    for key in ['auth','occupancy','monitor','records','limit']:
        x,y,w,h=f.boxes[key];f.line('guard',key,pts=[(170,875),(245,875),(245,y+h/2),(x,y+h/2)],arrow='')
    for key in ['users','camera','alerts','visit','multi','authorization']:
        x,y,w,h=f.boxes[key];start='admin' if key in {'users','camera','multi','authorization'} else 'guard'
        # right-side actor associations are routed in the gaps between rows
        sy=f.boxes[start][1]+65;yy=103 if key=='users' else y-24
        f.line(start,key,pts=[(170,sy),(278,sy),(278,yy),(1080,yy),(1080,y)],dash=key in {'multi','authorization'},arrow='')
    # Admin generalizes the operational role, matching the role checks on shared views.
    f.line('admin','guard',pts=[(145,375),(145,810)],arrow='triangle')
    f.note(700,1270,'Precondición de las funciones protegidas: sesión autenticada y permisos de servidor. Mapa editable: administración.',size=24)
    f.note(700,1327,'Matrícula de visita escrita manualmente. No hay vínculo automático con LiveStay ni autorización de acceso.',size=24)
    f.note(700,1370,'La generalización indica que Administración también puede ejecutar las funciones operativas del Guardia.',size=24)
    return f

def components():
    f=Figure(5,1590,'Componentes UML, puertos y conectores de ensamblaje · ejecución local separada de la web')
    f.group(24,120,1352,700,'Entrada y procesos de video · fuente externa, inferencia fuera de Django')
    f.box('source',65,190,285,115,'Android (externo)','HTTP MJPEG / LAN')
    f.box('capture',545,190,330,115,'Captura','operations/live_transport.py',component=True)
    f.box('infer',545,420,330,115,'Inferencia','live_transport.infer()',component=True)
    f.box('yolo',1010,420,325,115,'Detector YOLO','vision.LocalDetector',component=True)
    f.box('supervisor',65,420,305,115,'Supervisor','operations/live_worker.py',component=True)
    f.box('rules',65,650,305,115,'Reglas de plaza','live_state.py / zones_engine',component=True)
    f.box('cache',545,650,330,115,'Caché local efímera','JPEG + JSON; generación/seq')
    f.box('adapter',1010,190,325,115,'Adaptador RTSP/ONVIF','Propuesto; multicámara',proposed=True,component=True)
    f.group(24,870,850,450,'Aplicación Django · sin importación de YOLO en la petición')
    f.box('web',65,950,305,125,'Vistas y API interna','live_views.py / config.urls',component=True)
    f.box('auth',535,950,305,125,'Autenticación y permisos','accounts / decorators',component=True)
    f.box('ui',65,1160,305,115,'Interfaz web','templates / static/js',component=True)
    f.box('review',535,1160,305,115,'Avisos y revisión','notifications.py\nnotification_reviews.py',component=True)
    f.box('pg',1010,950,325,125,'PostgreSQL local','operations/models.py')
    f.box('user',1010,1160,325,115,'Navegador del guardia','HTTP local / HTTPS previsto')
    f.line('source','capture','MJPEG',at=(452,230));f.line('capture','supervisor','frames',pts=[(710,305),(710,360),(220,360),(220,420)],at=(460,347))
    f.line('infer','yolo','detect',at=(945,455))
    f.line('supervisor','infer','seq + JPEG',at=(451,450));f.line('supervisor','rules','observe / gap',at=(220,600))
    f.line('supervisor','cache','publicar JPEG/JSON',pts=[(370,510),(430,510),(430,707.5),(545,707.5)],at=(470,610))
    f.line('rules','pg','ORM: eventos / estancias',pts=[(220,765),(220,844),(1172,844),(1172,950)],at=(800,830))
    f.line('web','auth','rol y sesión',at=(452,998));f.line('web','cache','lectura vigente',pts=[(370,1012),(470,1012),(470,790),(710,790),(710,765)],at=(611,778))
    f.line('auth','pg','ORM',at=(929,998));f.line('web','ui','render',at=(220,1128))
    f.line('web','pg','ORM vivo',pts=[(220,950),(220,920),(1172,920),(1172,950)],at=(1160,908))
    f.line('review','pg','AuditEvent',pts=[(840,1217),(920,1217),(920,1115),(1172,1115),(1172,1075)],at=(1020,1103))
    f.line('user','ui','JSON / HTML privados',pts=[(1010,1252),(920,1252),(920,1360),(220,1360),(220,1275)],at=(610,1347))
    f.line('adapter','capture','Pendiente',dash=True,pts=[(1010,247),(875,247)],at=(1160,175))
    f.note(700,1420,'Contratos: colas maxsize=1; paquete (sequence, received_at, jpeg); respuesta (sequence, boxes).',size=24)
    f.note(700,1470,'Círculo y semicírculo: interfaz provista/requerida; cuadrado: puerto. Trazo discontinuo: dependencia propuesta.',size=24)
    # Ports identify interfaces without turning the view into a flowchart.
    for key in ['capture','infer','supervisor','rules','web','auth','review']:
        x,y,w,h=f.boxes[key];f.nodes.append(rect(x+w-6,y+h/2-6,12,12,WHITE,r=0))
    # UML assembly connectors: provided interface and required socket at the
    # contract, with solid connector segments. Proposed dependency stays dashed.
    for index,rel in enumerate(f.spec['relations']):
        if rel['proposed']:continue
        pts=rel['points'];f.edges[index]=path(pts,arrow='')
        best=max(zip(pts,pts[1:]),key=lambda ab:abs(ab[0][0]-ab[1][0])+abs(ab[0][1]-ab[1][1]))
        (ax,ay),(bx,by)=best;cx=(ax+bx)/2;cy=(ay+by)/2
        if ay==by:
            mark=f'<circle cx="{cx}" cy="{cy}" r="8" fill="white" stroke="{EDGE}" stroke-width="2"/><path d="M{cx+2} {cy-13} A13 13 0 0 1 {cx+2} {cy+13}" fill="none" stroke="{EDGE}" stroke-width="2"/>'
        else:
            mark=f'<circle cx="{cx}" cy="{cy}" r="8" fill="white" stroke="{EDGE}" stroke-width="2"/><path d="M{cx-13} {cy+2} A13 13 0 0 0 {cx+13} {cy+2}" fill="none" stroke="{EDGE}" stroke-width="2"/>'
        f.nodes.append(mark)
    return f

def er():
    f=Figure(6,1770,'Esquema Django/migraciones 0013–0018 · claves y cardinalidades; diccionario completo adjunto')
    def table(key,x,y,w,title,fields):
        h=65+len(fields)*33;f.boxes[key]=(x,y,w,h)
        body=rect(x,y,w,h,WHITE)+rect(x,y,w,55,BLUE)+text(x+w/2,y+37,title,28,True)
        for i,s in enumerate(fields):body+=text(x+14,y+86+i*33,s,24,False,'start')
        f.nodes.append(f'<g data-node="{key}">{body}</g>');f.spec['objects'].append(dict(id=key,kind='entity',x=x,y=y,w=w,h=h,label=title,fields=fields))
    table('camera',500,120,400,'LiveCamera',['PK id: smallint; CHECK id=1','endpoint: varchar(400)','desired, status, reason','generation, revision: integer','received_at, result_at: tz*','image_seq, result_seq: bigint'])
    table('zone',24,485,410,'LiveParkingZone',['PK id: bigint','FK camera_id → LiveCamera','name: varchar(100)','vertices: jsonb; revision: int','is_enabled, is_visitor: bool','visitor_limit_seconds: int'])
    table('session',965,485,410,'LiveSession',['PK id: bigint','FK camera_id; created_by_id','generation: int; UNIQUE(cam,gen)','started_at; ended_at: tz NULL','zones, states: jsonb','gap_open; last_observed_at'])
    table('stay',500,850,400,'LiveStay',['PK id: bigint','FK session_id; zone_id','zone_name: varchar(100)','started_at; last_observed_at','ended_at: tz NULL; uncertain','limit_seconds: int NULL'])
    table('event',965,850,410,'LiveEvent',['PK id: bigint; FK session_id','zone_key: bigint NULL; SIN FK','kind: varchar(30)','reason: varchar(250)','created_at: timestamptz'])
    table('expiry',500,1215,400,'LiveExpiry',['PK id: bigint','FK/UQ stay_id → LiveStay','created_at; reason: varchar(250)','acknowledged_at: tz NULL','FK acknowledged_by_id NULL'])
    table('map',24,850,410,'LiveMapPlacement',['PK id: bigint','FK/UQ zone_id NULL','name; is_visitor; accessible','x,y,width,height,angle: float','vertices: jsonb; revision: int'])
    table('user',24,1215,410,'accounts.User / AuditEvent',['User: PK id; role admin/guard','Session.created_by → User (1)','Expiry.ack_by → User (0..1)','AuditEvent.actor → User (0..1)','Decisión en details JSON, sin FK'])
    table('manual',965,1215,410,'OperationalVisit / Expiry',['Visit: PK id; FK registered_by','declared_name, phone, plate','duration_seconds; due_at','Expiry: FK/UQ visit_id','Sin FK a LiveStay ni a zona'])
    f.line('camera','zone',arrow='',pts=[(500,350),(230,350),(230,485)])
    f.line('camera','session',arrow='',pts=[(900,350),(1170,350),(1170,485)])
    f.line('zone','stay',arrow='',pts=[(434,650),(465,650),(465,950),(500,950)])
    f.line('session','stay',arrow='',pts=[(965,735),(930,735),(930,950),(900,950)])
    f.line('session','event',arrow='')
    f.line('stay','expiry',arrow='')
    f.line('zone','map',arrow='')
    for x,y,s in [(480,335,'1'),(255,470,'0..N'),(920,335,'1'),(1200,470,'0..N'),(450,688,'1'),(480,995,'0..N'),(948,770,'1'),(925,995,'0..N'),(1210,790,'1'),(1210,835,'0..N'),(740,1136,'1'),(740,1198,'0..1'),(270,790,'0..1'),(270,836,'0..1')]:f.labels.append(label(x,y,s))
    f.note(700,1510,'UNIQUE(session_id, zone_id) WHERE ended_at IS NULL: como máximo una estancia abierta por sesión y zona.',size=24)
    f.note(700,1570,'* tz = timestamp with time zone. Todas las FK mostradas usan PROTECT en ORM; no son flechas de flujo.',size=24)
    f.note(700,1630,'Histórico MP4 separado: VideoSource → VideoAnalysis → DetectionFrame / ZoneEvaluation; SimulationSession → Visit.',size=24)
    f.note(700,1690,'LiveMapPlacement es un plano; sus vértices no alimentan YOLO. No se añaden tablas de autorizaciones futuras.',size=24)
    return f

def topology():
    f=Figure(7,1310,'Laboratorio documentado y destino propuesto · puertos configurados, sin IP de cámara publicada')
    f.group(24,120,1352,450,'Laboratorio actual · Windows · una fuente autorizada')
    f.box('phone',65,205,285,110,'Cámara Android','HTTP MJPEG / IPv4 privada')
    f.box('lan',535,205,295,110,'LAN privada / Wi-Fi','Red del recinto o laboratorio')
    f.box('host',1010,205,325,110,'Equipo Windows','Captura + YOLO + Django')
    f.box('browser',535,405,295,110,'Navegador local','127.0.0.1:8000 / runlocal')
    f.box('pg',1010,405,325,110,'PostgreSQL local','127.0.0.1:5432 por defecto')
    f.line('phone','lan','MJPEG',at=(445,243));f.line('lan','host','respuesta HTTP',at=(920,243))
    f.line('host','pg','SQL/TCP local',at=(1190,365));f.line('browser','host','HTTP',pts=[(830,460),(920,460),(920,350),(1172,350),(1172,315)],at=(948,335))
    f.group(24,620,1352,460,'Producción propuesta · no desplegada ni validada',True)
    f.box('cams',65,715,285,110,'Hasta cuatro cámaras IP','RTSP/ONVIF: pendiente',proposed=True)
    f.box('switch',535,715,295,110,'Switch / LAN privada','Compatibilidad por verificar',proposed=True)
    f.box('server',1010,715,325,110,'Servidor dedicado local','Captura + YOLO + Django + BD',proposed=True)
    f.box('guard',65,935,285,110,'PC de conserjería','Navegador; sin YOLO',proposed=True)
    f.box('backup',535,935,295,110,'Respaldo separado','Acceso y medio por definir',proposed=True)
    f.box('remote',1010,935,325,110,'Consulta remota opcional','Acceso seguro por diseñar',proposed=True)
    f.line('cams','switch','Video IP',dash=True,at=(444,753));f.line('switch','server','LAN',dash=True,at=(920,753))
    f.line('guard','server','HTTPS en LAN previsto',dash=True,pts=[(207,935),(207,875),(1172,875),(1172,825)],at=(650,860))
    f.line('server','remote','Opcional',dash=True,at=(1210,886))
    f.line('server','backup','Copia local prevista',dash=True,pts=[(1010,800),(925,800),(925,990),(830,990)],at=(925,915))
    f.note(700,1138,'Compose declara 127.0.0.1:8443→8443 y PostgreSQL interno db:5432; no incorpora el worker vivo.',size=24)
    f.note(700,1190,'Puertos/IP de cámaras y acceso de producción: pendientes. El núcleo local está diseñado para operar sin Internet.',size=24)
    return f

def infrastructure():
    f=Figure(8,1310,'Escenario físico objetivo · todo el despliegue es propuesto y requiere dimensionamiento')
    f.group(24,120,410,1050,'Recinto / hardware',True)
    f.box('cams',65,225,325,130,'Cámaras IP compatibles','Hasta 4; modelo/códec/FPS por verificar',proposed=True)
    f.box('switch',65,495,325,130,'Switch y cableado LAN','PoE, ancho de banda y ubicación pendientes',proposed=True)
    f.box('ups',65,840,325,130,'UPS','Potencia y autonomía por dimensionar',proposed=True)
    f.group(485,120,890,700,'Servidor local dedicado · nodo físico propuesto',True)
    f.box('hardware',535,220,790,125,'CPU · RAM · GPU/VRAM · almacenamiento','Especificaciones, capacidad y costo pendientes de benchmark',proposed=True)
    f.box('os',535,405,790,100,'Ubuntu Server 24.04 LTS propuesto','Instalación y supervisión de servicios pendientes',proposed=True)
    f.box('worker',535,605,235,150,'Captura e inferencia','YOLO local; proceso separado',proposed=True)
    f.box('web',810,605,235,150,'Aplicación Django','Autenticación, panel y reglas',proposed=True)
    f.box('pg',1085,605,240,150,'PostgreSQL','Datos persistentes locales',proposed=True)
    f.group(485,870,890,300,'Operación y respaldo · equipos distintos del servidor',True)
    f.box('guard',535,955,335,150,'PC de conserjería','Solo navegador; no ejecuta YOLO',proposed=True)
    f.box('backup',990,955,335,150,'Dispositivo de respaldo','BD, configuración y archivos autorizados',proposed=True)
    f.line('cams','switch','LAN',dash=True,at=(265,432));f.line('switch','hardware','Red local',dash=True,pts=[(390,560),(460,560),(460,282),(535,282)],at=(460,390))
    f.line('hardware','os','SO previsto',dash=True,at=(930,387));f.line('os','web','Servicios locales',dash=True,at=(965,565))
    f.line('ups','hardware','Alimentación protegida',dash=True,pts=[(390,905),(452,905),(452,190),(930,190),(930,220)],at=(705,200))
    f.line('web','guard','HTTPS / LAN',dash=True,pts=[(927,755),(927,850),(702,850),(702,955)],at=(789,833))
    f.line('pg','backup','Copia y restauración',dash=True,at=(1210,852))
    f.note(700,1225,'Un servidor con UPS conserva un punto único de falla. Retención, RPO/RTO y restauración deben acordarse y ensayarse.',size=24)
    return f

def architecture():
    f=Figure(9,1470,'Ruta lógica actual · ampliación física y multicámara diferenciadas como propuestas')
    layers=[('1 · Fuentes de video',125),('2 · Captura de fotogramas',285),('3 · Visión artificial',445),('4 · Reglas de negocio',605),('5 · Persistencia',765),('6 · Aplicación web',925),('7 · Usuarios operativos',1085)]
    for i,(title,y) in enumerate(layers):
        f.bg+=[rect(24,y,1352,145,GRAY if i%2 else BLUE),text(44,y+41,title,27,True,'start')]
    f.box('camera',525,145,440,100,'Android autorizado','MJPEG HTTP en LAN')
    f.box('capture',525,305,440,100,'live_transport.capture()','JPEG; secuencia; fecha de recepción')
    f.box('infer',525,465,440,100,'Inferencia YOLO local','live_transport.infer → LocalDetector')
    f.box('rules',525,625,440,100,'Ocupación y permanencia','live_state: observe / gap / check_expiries')
    f.box('pg',525,785,440,100,'PostgreSQL local','Live*; usuarios; AuditEvent')
    f.box('django',525,945,440,100,'Django · vistas y permisos','Estado, imagen vigente y avisos')
    f.box('user',525,1105,440,100,'Administrador / Guardia','Navegador; revisión y decisión humana')
    f.box('future',1030,145,305,100,'Cámaras IP ×4','RTSP/ONVIF propuesto',proposed=True)
    f.box('preview',1030,465,305,100,'Caché JPEG/JSON','Vista previa ≠ inferencia')
    f.box('manual',1030,785,305,100,'Visitas operativas','Declaración manual separada')
    f.box('remote',1030,1105,305,100,'Consulta remota','Opcional; por diseñar',proposed=True)
    for a,b in zip(['camera','capture','infer','rules','pg','django'],['capture','infer','rules','pg','django','user']):f.line(a,b)
    f.line('future','capture','Adaptador pendiente',dash=True,pts=[(1182,245),(1182,281),(965,281),(965,355)],at=(1175,275))
    f.line('capture','preview','JPEG',pts=[(965,355),(1182,355),(1182,465)],at=(1120,338))
    f.line('preview','django','Lectura local vigente',pts=[(1182,565),(1000,565),(1000,995),(965,995)],at=(1100,680))
    f.line('manual','pg','ORM',at=(998,819))
    f.line('django','remote','Acceso seguro futuro',dash=True,pts=[(965,995),(1182,995),(1182,1105)],at=(1175,1032))
    f.note(700,1280,'Actual: Windows y una fuente. Destino: servidor dedicado Ubuntu propuesto; conserjería ejecuta solo el navegador.',size=24)
    f.note(700,1340,'No hay identificación persistente de vehículos, autorización automática ni multas. MP4 conserva un flujo histórico separado.',size=24)
    f.note(700,1400,'Captura, inferencia y reglas no requieren peticiones del navegador. La entrega de avisos al operador sí requiere el panel.',size=24)
    return f

def native_sources():
    """Vistas complementarias Archify; no se atribuye semántica BPMN/UML al renderer."""
    manifest=json.loads((OUT/'evidencia/fuentes_manifest.json').read_text(encoding='utf-8'))
    repo={'url':manifest['origin'],'revision':manifest['snapshot_revision'],'link_mode':'local-only'}
    source_map={'cam':('operations/live_transport.py',26,49),'capture':('operations/live_transport.py',86,139),'worker':('operations/live_worker.py',257,397),'vision':('operations/vision.py',29,96),'rules':('operations/live_state.py',147,223),'model':('operations/models.py',459,551),'web':('operations/live_views.py',69,106),'auth':('accounts/permissions.py',6,15),'review':('operations/notification_reviews.py',57,118),'manual':('operations/operational_visits.py',65,112),'future':('docs/diagrama_solicitud.txt',1,18),'pg':('config/settings.py',71,85),'run':('operations/management/commands/runlocal.py',100,148),'map':('operations/models.py',588,628)}
    overviews=[
      [('Administrador','Configura cámara y zonas','auth'),('Validación local','Endpoint y geometría','cam'),('Captura MJPEG','Fuente Android en LAN','capture'),('YOLO y zonas','Procesamiento separado','vision'),('Estado y vigencia','Hueco no equivale a libre','rules'),('Revisión humana','Decisiones en auditoría','review')],
      [('Observación válida','Edad menor a 3 segundos','rules'),('Confirmación','Ocupado 2s / libre 3s','rules'),('Estancia','Inicio y límite capturados','model'),('Evaluar plazo','Incluye huecos inciertos','rules'),('Aviso único','LiveExpiry por estancia','model'),('Decisión humana','Confirmar o descartar','review')],
      [('Pérdida observada','Imagen o inferencia','worker'),('Hueco persistido','Estado desconocido','rules'),('Recuperación local','MJPEG vuelve a conectar','capture'),('Panel operativo','Estado y motivo visibles','web'),('Revisión humana','Reiniciar si corresponde','web'),('Soporte propuesto','Ticket, evidencia y cierre','future')],
      [('Administrador','Usuarios y configuración','auth'),('Guardia','Monitoreo y decisiones','review'),('Consulta de ocupación','Zonas y estado vigente','web'),('Revisión de avisos','Historial y motivo','review'),('Visitas manuales','Datos declarados','manual'),('Ampliación propuesta','Multicámara y permisos','future')],
      [('Fuente MJPEG','HTTP privado','cam'),('Captura + colas','live_transport.py','capture'),('Worker e inferencia','live_worker.py / vision.py','worker'),('Reglas locales','live_state.py','rules'),('PostgreSQL','Modelos de dominio','pg'),('Django y navegador','Vistas, permisos y panel','web')],
      [('LiveCamera','CHECK id = 1','model'),('LiveParkingZone','FK camera_id','model'),('LiveSession','UQ camera + generation','model'),('LiveStay','Una estancia abierta','model'),('LiveExpiry','Una alerta por estancia','model'),('LiveEvent y soporte','Eventos, mapa y usuarios','map')],
      [('Android / LAN','Laboratorio documentado','cam'),('Equipo Windows','Worker y web separados','run'),('PostgreSQL local','5432 por defecto','pg'),('Producción propuesta','Hasta cuatro cámaras IP','future'),('Servidor dedicado','Captura, YOLO, web y BD','future'),('Conserjería y remoto','Navegador; remoto opcional','future')],
      [('Cámaras y LAN','Producción propuesta','future'),('Servidor dedicado','CPU/RAM/GPU por medir','future'),('Ubuntu propuesto','24.04 LTS por instalar','future'),('Servicios locales','YOLO, Django y PostgreSQL','future'),('PC del guardia','Solo navegador','future'),('UPS y respaldo','Dimensionar y restaurar','future')],
      [('Fuente autorizada','MJPEG actual; IP futuro','cam'),('Captura local','JPEG y secuencia','capture'),('Visión y reglas','YOLO + estado de zona','rules'),('Persistencia','PostgreSQL local','pg'),('Aplicación Django','Autenticación y panel','web'),('Usuarios operativos','Revisión humana','review')]
    ]
    for i,nodes in enumerate(overviews,1):
        spec={'schema_version':1,'diagram_type':'architecture','meta':{'title':f'Figura {i} · Vista Archify complementaria','subtitle':TITLES[i-1]+' · fuente formal e impresión en carpeta principal','output':f'docs/diagramas_archify/archify/{i:02d}/visor.html','quality_profile':'showcase','locale':'es','repository':repo},'components':[],'connections':[],'cards':[{'dot':'cyan','title':'Alcance de evidencia','items':['Copia de trabajo inspeccionada el 20-11-2026; snapshot documental distinto del HEAD original.','Inspección estática, sin ensayos de cámara, carga, recuperación o despliegue.']},{'dot':'slate','title':'Notación y lectura','items':['La lámina SVG/PNG principal conserva la notación formal solicitada.','Este visor Archify complementa las responsabilidades y no valida BPMN/UML.']} ]}
        coords=[(50,90),(430,90),(810,90),(810,300),(430,300),(50,300)]
        for j,(title,sub,key) in enumerate(nodes):
            p,a,b=source_map[key]
            source_path=Path(manifest['snapshot_root'])/p
            b=min(b,len(source_path.read_text(encoding='utf-8').splitlines()))
            spec['components'].append({'id':f'n{j}','type':'database' if key=='pg' else 'external' if j in {0,5} else 'backend','label':title,'sublabel':sub,'pos':list(coords[j]),'size':[235,88],'sources':[{'path':p,**({'line':a,'end_line':b} if key!='future' else {})}]})
            if j:spec['connections'].append({'id':f'e{j}','from':f'n{j-1}','to':f'n{j}',**({'variant':'dashed'} if key=='future' else {})})
        (OUT/(STEMS[i-1]+'.json')).write_text(json.dumps(spec,ensure_ascii=False,indent=2),encoding='utf-8')

def html(f,svg):
    return '<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>'+esc(f.title)+'</title><style>body{margin:0;background:#f3f5f7;color:#263f50;font:16px Arial}nav{display:flex;gap:18px;flex-wrap:wrap;padding:18px 24px;background:white}a,button{color:#295b79}main{max-width:1400px;margin:16px auto;background:white}svg{display:block;width:100%;height:auto}button{background:white;border:1px solid #6a879c;border-radius:5px;padding:6px 12px;cursor:pointer}@media print{nav{display:none}body{background:white}main{margin:0}}</style><nav><a href="indice.html">Las nueve figuras</a><a href="'+f.stem+'.svg">SVG editable</a><a href="'+f.stem+'.png">PNG de alta resolución</a><a href="archify/'+f'{f.n:02d}'+'/visor.html">Visor Archify complementario</a><button onclick="window.print()">Imprimir</button></nav><main>'+svg+'</main></html>'

def main():
    fs=[supervision(),permanence(),faults(),usecases(),components(),er(),topology(),infrastructure(),architecture()]
    for f in fs:
        svg=f.svg();(OUT/(f.stem+'.svg')).write_text(svg,encoding='utf-8');(OUT/(f.stem+'.html')).write_text(html(f,svg),encoding='utf-8')
        (OUT/'fuentes'/(f.stem+'.formal.json')).write_text(json.dumps(f.spec,ensure_ascii=False,indent=2),encoding='utf-8')
        if isinstance(f,Process):f.save_bpmn()
    native_sources()
    links=''.join(f'<article><a href="{f.stem}.html"><img src="{f.stem}.svg" alt="{esc(f.title)}"><strong>Figura {f.n}. {esc(f.title)}</strong></a><p><a href="{f.stem}.png">PNG</a> · <a href="{f.stem}.svg">SVG</a> · <a href="{f.stem}.json">JSON Archify</a>'+(' · <a href="'+f.stem+'.bpmn">BPMN 2.0</a>' if isinstance(f,Process) else '')+'</p></article>' for f in fs)
    (OUT/'indice.html').write_text('<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ParkVision · Nueve diagramas técnicos</title><style>body{font:17px Arial;background:#f3f5f7;color:#263f50;margin:30px}h1{font-size:30px}a{color:#295b79}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:24px}article{background:white;padding:16px;border:1px solid #cfdae2;border-radius:10px}img{width:100%;height:330px;object-fit:contain}strong{display:block;margin-top:12px}</style><h1>ParkVision · Capítulo III</h1><p>Nueve figuras revisadas contra la copia de trabajo del 20-11-2026. Línea continua: implementado; discontinua: propuesta, salvo la semántica formal BPMN/UML explicada en la entrega.</p><p><a href="entrega_revision.html">Matriz de cambios, pies de figura y párrafos corregidos</a> · <a href="diccionario_datos.md">Diccionario de datos</a> · <a href="laminas_carta.pdf">Láminas tamaño carta</a></p><section>'+links+'</section></html>',encoding='utf-8')
    print(json.dumps({'figures':len(fs),'BPMN_models':3,'output':str(OUT)},ensure_ascii=False))
if __name__=='__main__':main()
