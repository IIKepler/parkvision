"""Regenera las figuras SVG y la colaboración BPMN desde laminas.json, con Python 3."""
from pathlib import Path
from xml.sax.saxutils import escape
import json, textwrap
from xml.etree import ElementTree as ET

HERE=Path(__file__).resolve().parent
OUT=HERE.parent
FIGS=json.loads((HERE/'laminas.json').read_text(encoding='utf-8'))
(OUT/'word').mkdir(exist_ok=True)
ink='#153747'; teal='#006d70'; blue='#276079'; faint='#cfdddf'; amber='#935824'
def esc(s):return escape(str(s),{'"':'&quot;'})
def rect(x,y,w,h,fill='#ffffff',stroke='none',radius=0,extra=''):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}" {extra}/>'
def txt(x,y,s,size=16,color=ink,weight=400,anchor='middle'):
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-family="Arial, sans-serif" font-size="{size}" fill="{color}" font-weight="{weight}">{esc(s)}</text>'
def lines(x,y,s,width,size=16,color=ink,bold=400):
    parts=textwrap.wrap(s,width=width,break_long_words=False,break_on_hyphens=False) or ['']
    return ''.join(txt(x,y+(i-(len(parts)-1)/2)*size*1.1+size*.32,z,size,color,bold) for i,z in enumerate(parts))
def path(pts,arrow=True,dash=False,col=blue):
    d='M '+' L '.join(f'{x:g},{y:g}' for x,y in pts)
    return f'<path d="{d}" fill="none" stroke="{col}" stroke-width="1.8" stroke-linejoin="round"'+(' stroke-dasharray="5 4"' if dash else '')+(' marker-end="url(#tip)"' if arrow else '')+'/>'
def tag(x,y,s):
    w=len(s)*7.5+17
    return rect(x-w/2,y-10,w,21,'#fff',faint,9)+txt(x,y+5,s,13,teal,700)
def icon(x,y,name):
    items={'actor':'<circle cx="12" cy="5" r="3"/><path d="M12 9v9m-7-5h14m-7 5-5 7m5-7 5 7"/>','camera':'<path d="m1 6 16-3 4 8-16 4zM7 16l2 4h9m0-4v7"/>','chip':'<rect x="4" y="4" width="16" height="16" rx="3"/><rect x="8" y="8" width="8" height="8"/><path d="M8 1v3m7-3v3M8 20v3m7-3v3M1 9h3m16 0h3M1 16h3m16 0h3"/>','data':'<ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5v14c0 5 18 5 18 0V5M3 12c0 5 18 5 18 0"/>','screen':'<rect x="2" y="3" width="20" height="15" rx="2"/><path d="M12 18v4m-6 0h12"/>','shield':'<path d="m12 2 9 3v7c0 5-5 9-9 11-4-2-9-6-9-11V5z"/><path d="m8 12 3 3 6-7"/>','rule':'<rect x="2" y="3" width="20" height="18" rx="2"/><path d="m5 9 2 2 3-4m2 2h7m-14 7h14"/>'}
    return f'<g transform="translate({x},{y})" stroke="{teal}" stroke-width="1.7" fill="none" stroke-linecap="round">{items[name]}</g>'
W=760
definitions='<defs><marker id="tip" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="m0 0 10 5-10 5z" fill="#276079"/></marker></defs>'
# Shared notation for the three collaborations.
B='http://www.omg.org/spec/BPMN/20100524/MODEL'; DI='http://www.omg.org/spec/BPMN/20100524/DI'; DC='http://www.omg.org/spec/DD/20100524/DC'; WI='http://www.omg.org/spec/DD/20100524/DI'
for k,v in [('bpmn',B),('bpmndi',DI),('dc',DC),('di',WI)]:ET.register_namespace(k,v)
def be(p,k,**attrs):return ET.SubElement(p,'{'+B+'}'+k,attrs)
bdoc=ET.Element('{'+B+'}definitions',{'id':'DefsParkVision','targetNamespace':'urn:parkvision:capitulo3','xmlns:pv':'urn:parkvision:capitulo3'})
def bpmn(f):
    n=len(f['lanes']); cw=720/n; pool=f.get('pools',[0]*n); pid=f['proc']; shapes={}; way={}; pool_names=list(dict.fromkeys(pool))
    maxrow=max(a[2] for a in f['nodes']); H=218+maxrow*101+71
    bg=''; drawing=''; nodes={a[0]:a for a in f['nodes']}
    co=be(bdoc,'collaboration',id='coll_'+pid)
    dia=ET.Element('{'+DI+'}BPMNDiagram',{'id':'diagram_'+pid,'name':f['title']}); bdoc.append(dia)
    plane=ET.SubElement(dia,'{'+DI+'}BPMNPlane',{'id':'plane_'+pid,'bpmnElement':'coll_'+pid})
    def bounds(key,x,y,w,h):
        sh=ET.SubElement(plane,'{'+DI+'}BPMNShape',{'id':'di_'+key,'bpmnElement':key})
        ET.SubElement(sh,'{'+DC+'}Bounds',{k:str(v) for k,v in zip(('x','y','width','height'),(x,y,w,h))})
    procs={};lanes={}
    for i in pool_names:
        roleidx=[j for j in range(n) if pool[j]==i]
        proc_id=f['externalProcs'][i] if 'externalProcs' in f else (pid if len(pool_names)==1 or i==1 else pid+'_solicitante')
        pp=be(bdoc,'process',id=proc_id,name=f['title'],isExecutable='false');procs[i]=pp
        part='participant_'+proc_id
        be(co,'participant',id=part,processRef=proc_id,name='Visitante' if pid=='ingreso' and i==0 else 'Condominio de Chillán')
        bounds(part,20+roleidx[0]*cw,108,len(roleidx)*cw,H-132)
        ls=be(pp,'laneSet',id='lanes_'+proc_id)
        for j in roleidx:
            lid='lane_'+pid+str(j);lanes[j]=be(ls,'lane',id=lid,name=f['lanes'][j])
            bounds(lid,20+j*cw,108,cw,H-132)
    for j,label in enumerate(f['lanes']):
        x=20+j*cw
        bg+=rect(x,108,cw,H-132,'#f2f7f6' if j%2==0 else '#f7f9fb',faint)+rect(x,108,cw,35,teal if j==0 else blue)+txt(x+cw/2,131,label,15,'#fff',700)
        if j and pool[j-1]!=pool[j]:bg+=rect(x-3,108,6,H-132,'#fff',ink)
    def eid(key):return pid+'_'+key
    for key,l,row,shape,label,*call in f['nodes']:
        x=20+cw*(l+.5);y=194+row*101
        r=16;w=min(cw-72,226);h=58
        if shape in ('start','end','messageStart'):
            hh=ww=2*r
            drawing+=f'<circle cx="{x}" cy="{y}" r="{r}" fill="white" stroke="{teal}" stroke-width="{4 if shape=="end" else 2}"/>'
            if shape=='messageStart':drawing+=path([(x-9,y-5),(x+9,y-5),(x+9,y+6),(x-9,y+6),(x-9,y-5),(x,y+1),(x+9,y-5)],False)
            drawing+=lines(x,y+32,label,27,14,ink,600)
            if shape in ('start','messageStart'):
                # Give a downward sequence line a clear corridor below the event label.
                drawing+=rect(x-min(100,len(label)*4.1),y+20,min(200,len(label)*8.2),23,'#f2f7f6' if l%2==0 else '#f7f9fb')+lines(x,y+32,label,27,14,ink,600)
        elif shape=='gate':
            ww=min(cw-45,196);hh=77
            drawing+=f'<polygon points="{x},{y-hh/2} {x+ww/2},{y} {x},{y+hh/2} {x-ww/2},{y}" fill="#fff2d9" stroke="{amber}" stroke-width="1.8"/>'+lines(x,y,label,17,14,ink,700)
        else:
            ww=w;hh=h
            drawing+=rect(x-w/2,y-h/2,w,h,'#fff',teal,8,'stroke-width="2.8"' if shape=='call' else 'stroke-width="1.5"')+lines(x,y-(3 if shape=='call' else 0),label,int(w/8.5),15,ink,600)
            if shape=='call':drawing+=rect(x-5,y+h/2-12,10,10,'white',teal)+txt(x,y+h/2-3,'+',12,teal)
        attrs={'id':eid(key),'name':label}
        if call:attrs['calledElement']='pv:'+call[0]
        tagname={'start':'startEvent','messageStart':'startEvent','end':'endEvent','gate':'exclusiveGateway','task':'task','call':'callActivity'}[shape]
        el=be(procs[pool[l]],tagname,**attrs)
        if shape=='messageStart':be(el,'messageEventDefinition',id=eid(key)+'_message')
        be(lanes[l],'flowNodeRef').text=eid(key)
        shapes[key]=(x,y,ww/2,hh/2,shape);bounds(eid(key),x-ww/2,y-hh/2,ww,hh)
    connectors=''; labels=''
    for i,(a,b,*rest) in enumerate(f['edges']):
        info=(rest+['','',''])[:3];lab,mt,route=info
        x,y,u,v,sa=shapes[a];X,Y,U,V,sb=shapes[b]; dx=1 if X>x else -1;dy=1 if Y>y else -1
        if route.startswith('outer'):
            sign=-1 if route.endswith('left') else 1
            outer=(20+cw*nodes[a][1]+7) if sign<0 else (20+cw*(1+nodes[a][1])-7)
            pts=[(x+u*sign,y),(outer,y),(outer,Y),(X+U*sign,Y)]
            lx=x+sign*(cw*.31);ly=(y+Y)/2-8
            if route=='outer-left' and sa=='gate':
                porty=y+v*.45
                pts=[(x-u*.55,porty),(outer,porty),(outer,Y),(X-U,Y)]
                lx=outer+24;ly=Y-43
        elif x==X:
            pts=[(x,y+v*dy),(X,Y-V*dy)]
            lx=x+24;ly=(pts[0][1]+pts[-1][1])/2
        elif y==Y:
            pts=[(x+u*dx,y),(X-U*dx,Y)]
            lx=(pts[0][0]+pts[-1][0])/2;ly=y-15
        elif route=='left-down' and sa=='gate':
            mid=(y+Y)/2
            px=x-u*.48
            pts=[(px,y+v*.52),(px,mid),(X,mid),(X,Y-V)]
            lx=(px+X)/2;ly=mid-12
        else:
            mid=(y+Y)/2
            pts=[(x,y+v*dy),(x,mid),(X,mid),(X,Y-V*dy)]
            lx=(x+X)/2;ly=mid-12
        connectors+=path(pts,dash=mt=='msg')
        if lab:labels+=tag(lx,ly,lab)
        attrs={'id':eid('flow'+str(i)),'sourceRef':eid(a),'targetRef':eid(b)}
        if lab:attrs['name']=lab
        be(co if mt=='msg' else procs[pool[nodes[a][1]]],'messageFlow' if mt=='msg' else 'sequenceFlow',**attrs)
        q=ET.SubElement(plane,'{'+DI+'}BPMNEdge',{'id':'di_'+attrs['id'],'bpmnElement':attrs['id']})
        for px,py in pts:ET.SubElement(q,'{'+WI+'}waypoint',{'x':str(px),'y':str(py)})
    return H,bg+connectors+drawing+labels
def table_diagram(f):
    rows=f['rows'];use=f['kind']=='use';er=f['kind']=='er';H=171+len(rows)*83
    s=''
    if use:s+=rect(257,106,480,H-127,'#eff6f4',teal,10)+txt(273,129,'ParkVision',16,teal,700,'start')
    else:
        s+=txt(28,129,'ENTIDAD PRINCIPAL' if er else ('UBICACIÓN / EQUIPO' if f['id']=='08' else 'ORIGEN'),13,teal,700,'start')+txt(380,129,'RELACIÓN' if er else 'ENLACE',13,teal,700)+txt(735,129,'ENTIDAD RELACIONADA' if er else 'DESTINO',13,teal,700,'end')
    for i,row in enumerate(rows):
        y=164+i*83
        if use:
            l,r,note=row;s+=icon(24,y-12,'camera' if 'Cámara' in l else 'actor')+txt(62,y+5,l,16,ink,600,'start')+path([(240,y),(280,y)],False)
            s+=f'<ellipse cx="501" cy="{y}" rx="217" ry="24" fill="#fff" stroke="{teal}" stroke-width="1.6"/>'+txt(501,y+5,r,15,ink,600)+txt(500,y+42,note,14,blue)
        else:
            l,lab,r,note=row
            s+=rect(19,y-19,209,40,'#edf5f4',faint,5)+rect(529,y-19,212,40,'#f1f5fa',faint,5)
            s+=lines(123,y+1,l,24,16,ink,600)+lines(635,y+1,r,24,16,ink,600)
            if f['id']=='05a':
                for margin in (22,532):
                    s+=rect(margin,y-14,9,11,'white',blue)+rect(margin-2,y-12,5,3,'white',blue)+rect(margin-2,y-7,5,3,'white',blue)
            s+=path([(229,y+1),(528,y+1)],not er)+tag(379,y,lab)+txt(380,y+44,note,15,blue)
            if i<len(rows)-1:s+=path([(22,y+57),(738,y+57)],False,col='#e0e9e9')
    return H,s
def solution(f):
    # The same technical contracts are placed on two routes that share a persistent event.
    H=765;s=''
    def group(x,y,w,h,label):
        return rect(x,y,w,h,'#f6faf9',faint,9)+txt(x+14,y+22,label,13,teal,700,'start')
    def box(x,y,label,sub,pic):
        return rect(x,y,190,68,'white',teal,7)+icon(x+9,y+17,pic)+txt(x+40,y+26,label,16,ink,700,'start')+txt(x+40,y+48,sub,13,blue,400,'start')
    s+=group(18,112,221,134,'EXTERIOR · RED PoE')+group(254,112,488,407,'SALA TÉCNICA · SERVIDOR LOCAL')+group(18,365,221,154,'CONSERJERÍA')+group(254,537,488,120,'SERVIDOR · CONSULTA LOCAL')+group(18,537,221,200,'FUERA DEL RECINTO')
    s+=box(32,159,'Cuatro cámaras','Video por canal','camera')+box(283,159,'Captura','Cola por canal','chip')+box(536,159,'Analítica','YOLO y seguimiento','chip')
    s+=box(536,291,'Reglas de plaza','Zona, permiso, hueco','rule')+box(536,424,'PostgreSQL','Evento único y revisión','data')+box(283,424,'Django','Aviso y evidencia local','screen')+box(32,424,'Guardia','Confirma o descarta','actor')
    s+=box(536,573,'Sincronizador','Proyección de lectura','data')+box(283,573,'API local','Solo metadatos','shield')+box(32,655,'Admin. remoto','Consulta autenticada','screen')
    for pts,label,x,y in [([(222,193),(283,193)],'RTSP',253,176), ([(473,193),(536,193)],'Frame',504,176), ([(631,227),(631,291)],'Observación',631,258), ([(631,359),(631,424)],'Incidencia',631,390), ([(536,458),(473,458)],'Evento',505,438), ([(283,458),(222,458)],'Alerta',252,438), ([(631,492),(631,573)],'ID y versión',631,528), ([(536,607),(473,607)],'Vista',505,589), ([(283,607),(127,607),(127,655)],'HTTPS · VPN',197,590)]:
        s+=path(pts)+tag(x,y,label)
    return H,s
def topology():
    H=840;s=''
    def area(x,y,w,h,title):
        return rect(x,y,w,h,'#f4f8f7',faint,9)+txt(x+14,y+23,title,14,teal,700,'start')
    def node(x,y,w,name,detail,pic):
        return rect(x,y,w,68,'white',blue,6)+icon(x+9,y+16,pic)+txt(x+41,y+26,name,16,ink,700,'start')+txt(x+41,y+49,detail,14,blue,400,'start')
    s+=area(18,108,445,152,'VLAN CÁMARAS · ACCESO RESTRINGIDO')+area(482,108,260,704,'SERVICIOS LOCALES')
    s+=area(18,289,445,135,'VLAN OPERADORES')+area(18,451,445,293,'INTERNET Y PERÍMETRO DEL RECINTO')
    s+=node(30,163,163,'4 cámaras','IP privadas','camera')+node(262,163,187,'Switch PoE','8 puertos','chip')
    s+=node(506,163,214,'Capturadores','Sesión por canal','chip')+node(506,336,214,'Web local','Django y control de rol','screen')
    s+=node(30,336,232,'Puesto de guardia','Sesión y CSRF','actor')+node(30,503,225,'Equipo remoto','Credencial revocable','screen')
    s+=node(30,646,225,'Gateway VPN','ACL por destino','shield')+node(506,646,214,'API de lectura','Solo metadatos','shield')
    s+=node(506,495,214,'PostgreSQL','Segmento privado','data')
    for pts,lab,x,y in [([(506,181),(449,181)],'',478,174), ([(262,181),(193,181)],'',227,174), ([(193,213),(262,213)],'',227,225), ([(449,213),(506,213)],'',478,225), ([(262,371),(506,371)],'HTTPS 443',384,354), ([(142,571),(142,646)],'VPN · UDP 51820',142,604), ([(255,680),(506,680)],'GET · HTTPS 443',379,664), ([(613,404),(613,495)],'SQL · TCP 5432',612,448), ([(613,646),(613,563)],'Vista permitida',613,602)]:
        s+=path(pts)
        if lab:s+=tag(x,y,lab)
    s+=txt(239,146,'←     SETUP / PLAY · RTSP TCP 554',14,blue,700)+txt(238,252,'Video intercalado TCP     →',14,blue,700)
    s+=txt(34,786,'Sin WAN, la LAN mantiene captura, análisis y conserjería.',15,ink,600,'start')
    s+=txt(34,810,'Puertos propuestos. Validar firmware, ACL y acceso del sitio.',14,blue,400,'start')
    return H,s

def equipment():
    H=850;s=''
    def area(x,y,w,h,title):
        return rect(x,y,w,h,'#f0f6f5',faint,8)+txt(x+14,y+23,title,14,teal,700,'start')
    def device(x,y,w,title,body,pic):
        rows=body.split('|')
        return rect(x,y,w,49+21*len(rows),'white',faint,6)+icon(x+12,y+12,pic)+txt(x+50,y+28,title,16,ink,700,'start')+''.join(txt(x+14,y+56+21*i,z,15,blue,400,'start') for i,z in enumerate(rows))
    s+=area(18,108,724,166,'PERÍMETRO DEL CONDOMINIO')+device(30,147,340,'Cuatro cámaras IP PoE','Hikvision DS-2CD1043G2-LIU.|4 × $45.990 históricos = $183.960.','camera')+device(383,147,346,'Tendido y fijaciones','Cableado por canal: 4 × $12.500.|Fijación y protección: 4 × $20.000.','chip')
    s+=area(18,287,724,361,'SALA TÉCNICA · ALIMENTACIÓN Y SERVICIOS LOCALES')
    s+=device(30,326,340,'Servidor GPU · $950.000','Ubuntu Server 24.04 LTS propuesto.|Captura, YOLO, Django y PostgreSQL.|CPU, GPU, RAM y disco SO por validar.','chip')
    s+=device(383,326,346,'Disco y copia separada','Evidencias: $100.000. Perfil de 4 TB.|Respaldo: $50.000. Medir volumen|y comprobar restauración en otro medio.','data')
    s+=device(30,463,340,'Switch PoE · $80.000','8 puertos y LAN gigabit previstos.|Medir potencia de las cuatro cámaras.','chip')
    s+=device(383,463,346,'UPS y gateway VPN','UPS: $130.000. Alimenta servidor y red.|Gateway: $100.000. Medir autonomía.','shield')
    s+=txt(36,613,'Perfil de diseño: 4 × 2 Mbit/s · 30 días continuos · 3,24 TB con 25 % de margen.',16,ink,600,'start')
    s+=area(18,662,355,145,'CONSERJERÍA')+device(30,698,330,'Puesto del guardia','PC y pantalla reutilizados, por validar.','screen')+area(383,662,359,145,'ACCESO REMOTO')+device(395,698,335,'Equipo del administrador','Portátil reutilizado sujeto a ensayo.','screen')
    s+=txt(380,837,'Kit por instalación: CLP 1.723.960 · Supuestos, D4:D12 y D21.',16,teal,700)
    return H,s
for f in FIGS:
    H,body=bpmn(f) if f['kind']=='bpmn' else solution(f) if f['kind']=='arch' else table_diagram(f)
    if f['id']=='07':H,body=topology()
    if f['id']=='08':H,body=equipment()
    status='Implementado' if f['id'] in ('04a','06a','06b') else 'Propuesto'
    band=rect(0,0,W,5,teal)+txt(22,31,'PARKVISION   /   CAPÍTULO III',14,teal,700,'start')+txt(738,31,'FIGURA '+f['id'].lstrip('0').upper()+'   ·   '+f['section'],14,teal,700,'end')+txt(21,65,f['title'],29,ink,700,'start')+txt(21,90,f['subtitle'],16,blue,400,'start')
    suffix=' · Pendiente de validar en terreno' if status=='Propuesto' else ' · Inspección del código local'
    if f['kind']=='er':suffix+=' · PK: id; FK y cardinalidad en cada relación'
    foot=rect(0,H,W,36,'#e9f1ef')+txt(21,H+24,status+suffix,15,teal,700,'start')+txt(738,H+24,'Chillán  /  PV',14,blue,400,'end')
    svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H+36}" viewBox="0 0 {W} {H+36}" role="img"><title>{esc(f["title"])}</title><desc>{esc(f["foot"])}</desc>'+definitions+rect(0,0,W,H+36,'white')+band+body+foot+'</svg>'
    (OUT/'word'/('fig-'+f['id']+'.svg')).write_text(svg,encoding='utf-8')
# BPMN definitions precede DI diagrams for schema element order.
for x in list(bdoc):
    if x.tag=='{'+DI+'}BPMNDiagram':bdoc.remove(x);bdoc.append(x)
ET.indent(bdoc)
ET.ElementTree(bdoc).write(HERE/'procesos.bpmn',encoding='utf-8',xml_declaration=True)
