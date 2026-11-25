"""Comprobación BPMN y de conservación, sin ejecutar el sistema."""
from pathlib import Path
from collections import defaultdict,deque
from lxml import etree as E
from PIL import Image
import hashlib,json,zipfile,sys
OUT=Path(__file__).resolve().parents[1];ROOT=OUT.parents[1];REV=OUT/'revision_bpmn_20261120'
BN='http://www.omg.org/spec/BPMN/20100524/MODEL';NS={'b':BN}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
errors=[];formal=[];native=[];images=[]
schema=E.XMLSchema(E.parse(str(OUT/'evidencia/xsd/BPMN20.xsd')))
kinds={'task','userTask','manualTask','serviceTask','subProcess','exclusiveGateway','startEvent','endEvent'}
def local(obj):return E.QName(obj).localname
def visit(container):
    nodes={n.get('id'):n for n in container if local(n) in kinds};flows=[f for f in container if local(f)=='sequenceFlow'];forward=defaultdict(list);reverse=defaultdict(list)
    for f in flows:
        a,b=f.get('sourceRef'),f.get('targetRef')
        if a not in nodes or b not in nodes:errors.append('Flujo sin nodo en '+container.get('id'));continue
        forward[a].append(b);reverse[b].append(a)
        if f.get('id') not in nodes[a].xpath('./b:outgoing/text()',namespaces=NS) or f.get('id') not in nodes[b].xpath('./b:incoming/text()',namespaces=NS):errors.append('Referencia entrante/saliente inconsistente: '+f.get('id'))
    starts=[k for k,n in nodes.items() if local(n)=='startEvent'];ends=[k for k,n in nodes.items() if local(n)=='endEvent']
    def reachable(roots,graph):
        seen=set(roots);q=deque(roots)
        while q:
            for nxt in graph[q.popleft()]:
                if nxt not in seen:seen.add(nxt);q.append(nxt)
        return seen
    if not starts or not ends:errors.append('Falta inicio o término: '+container.get('id'))
    if set(nodes)-reachable(starts,forward):errors.append('Nodos no alcanzables desde inicio: '+container.get('id'))
    if set(nodes)-reachable(ends,reverse):errors.append('Nodos sin camino a un término: '+container.get('id'))
    for key,n in nodes.items():
        if local(n)!='endEvent' and not forward[key]:errors.append('Nodo sin salida: '+key)
        if local(n)!='startEvent' and not reverse[key]:errors.append('Nodo sin entrada: '+key)
        if local(n)=='exclusiveGateway':
            outgoing=[f for f in flows if f.get('sourceRef')==key]
            if {f.get('name') for f in outgoing}!={'Sí','No'} or len(outgoing)!=2:errors.append('Compuerta sin salidas Sí/No: '+key)
            if any(not f.xpath('./b:conditionExpression',namespaces=NS) for f in outgoing):errors.append('Compuerta sin condiciones: '+key)
        if local(n)=='subProcess':visit(n)

for path in sorted(OUT.glob('figura_0[123]_*.bpmn')):
    tree=E.parse(str(path));ok=schema.validate(tree)
    if not ok:errors.append(str(schema.error_log))
    ids=tree.xpath('//@id')
    if len(ids)!=len(set(ids)):errors.append('IDs duplicados: '+path.name)
    proc=tree.find('b:process',NS);visit(proc)
    rootnodes={n.get('id') for n in proc if local(n) in kinds};lanes=proc.xpath('./b:laneSet/b:lane/b:flowNodeRef/text()',namespaces=NS)
    if set(lanes)!=rootnodes or len(lanes)!=len(set(lanes)):errors.append('Asignación de carriles inconsistente: '+path.name)
    formal.append({'file':path.name,'sha256':sha(path),'XSD_OMG':ok,'subprocesses':len(tree.xpath('//b:subProcess',namespaces=NS)),'exclusive_gateways':len(tree.xpath('//b:exclusiveGateway',namespaces=NS)),'top_level_nodes':len(rootnodes),'graph_reachability':'pass'})

for i in (1,2,3):
    folder=REV/f'archify_{i:02d}';receipt=json.loads((folder/'visor.finalize-summary.json').read_text(encoding='utf-8'))
    if not receipt['ok'] or receipt['specification']['sha256']!=sha(folder/'candidate.json') or receipt['artifact']['sha256']!=sha(folder/'visor.html'):errors.append('Recibo Archify desactualizado: '+str(i))
    if any(v!='pass' for v in receipt['gates'].values()):errors.append('Control Archify no aprobado: '+str(i))
    native.append(receipt)

geo=json.loads((REV/'geometria.json').read_text(encoding='utf-8'))
for item in geo:
    if item['outside'] or item['overlaps'] or item['boxOverflow']:errors.append('Defecto de texto: '+item['file'])
for p in sorted(OUT.glob('figura_0[123]*.png')):
    with Image.open(p) as im:w,h=im.size
    if w!=4200:errors.append('PNG sin ancho 4200: '+p.name)
    images.append({'file':p.name,'width':w,'height':h,'sha256':sha(p)})

# Route checks against unrelated shapes and proper line intersections.
route_checks=[]
def proper(a,b,c,d):
    def cross(p,q,r):return (q[0]-p[0])*(r[1]-p[1])-(q[1]-p[1])*(r[0]-p[0])
    return cross(a,b,c)*cross(a,b,d)<0 and cross(c,d,a)*cross(c,d,b)<0
for p in sorted((OUT/'fuentes').glob('figura_0[123]*.bpmn.visual.json')):
    d=json.loads(p.read_text(encoding='utf-8'));hits=[];crossings=[]
    nodes={n['id']:n for n in d['nodes']}
    for n in d['nodes']:
        _,y,h,_=d['lanes'][n['lane']];left,right=(50,1750) if d['figure']==1 else (55,1775)
        if n['x']<left or n['x']+n['w']>right or n['y']<y or n['y']+n['h']>y+h:errors.append('Nodo fuera de su carril: '+n['id'])
    for flow in d['flows']:
        for a,b in zip(flow['points'],flow['points'][1:]):
            if a[0]!=b[0] and a[1]!=b[1]:errors.append('Secuencia diagonal: '+flow['id'])
            for key,n in nodes.items():
                if key in (flow['source'],flow['target']):continue
                x,y,w,h=[n[k] for k in ['x','y','w','h']]
                if a[0]==b[0] and x+2<a[0]<x+w-2 and max(min(a[1],b[1]),y+2)<min(max(a[1],b[1]),y+h-2):hits.append([flow['id'],key])
                if a[1]==b[1] and y+2<a[1]<y+h-2 and max(min(a[0],b[0]),x+2)<min(max(a[0],b[0]),x+w-2):hits.append([flow['id'],key])
    for i,a in enumerate(d['flows']):
        for b in d['flows'][i+1:]:
            for aa,ab in zip(a['points'],a['points'][1:]):
                for ba,bb in zip(b['points'],b['points'][1:]):
                    if proper(aa,ab,ba,bb):crossings.append([a['id'],b['id']])
    if hits:errors.append('Flujo atraviesa nodo ajeno: '+str(hits))
    if crossings:errors.append('Cruces de secuencias: '+str(crossings))
    route_checks.append({'file':p.name,'unrelated_node_hits':hits,'proper_crossings':crossings})

meta=json.loads((OUT/'evidencia/fuentes_manifest.json').read_text(encoding='utf-8'))
for f in meta['files']:
    if sha(ROOT/f['path'])!=f['sha256']:errors.append('Fuente funcional/documental modificada: '+f['path'])
for doc in meta['documents']:
    if sha(OUT/doc['copy'])!=doc['sha256'] or sha(Path(doc['path']))!=doc['sha256']:errors.append('Documento original modificado: '+doc['path'])
initial=json.loads((REV/'evidencia_inicio.json').read_text(encoding='utf-8'))
for name,digest in initial['other_figures'].items():
    if sha(OUT/name)!=digest:errors.append('Figura 4–9 modificada: '+name)
word=json.loads((REV/'word_paginas.json').read_text(encoding='utf-8'))
if len(word)!=3 or not all(p['width']==792 and p['height']==612 for p in word):errors.append('Prueba Word distinta de tres páginas carta horizontal')
visual='passed' if '--revision-visual' in sys.argv else 'pending'
record={'date':'2026-11-20','status':'fail' if errors else 'pass','errors':errors,'criterion':'2.1.2.3 según solicitud del usuario: tres procesos con subprocesos','formal_BPMN':formal,'Archify':native,'Archify_BPMN_validation':'not_supported; XSD and graph checks separate','geometry':geo,'routes':route_checks,'images':images,'Word':{'pages':3,'landscape':True,'image_width_cm':24,'main_text_pt':8.31496,'docx_sha256':sha(OUT/'figuras_01_03_corregidas.docx'),'pdf_sha256':sha(OUT/'figuras_01_03_corregidas.pdf')},'functional_sources_unchanged':True,'figures_4_to_9_unchanged':True,'originals_preserved':True,'visual_review':visual,'scope':'Inspección estática, esquema y grafos; sin prueba de cámara, BD, modelo o rendimiento. No certifica aprobación docente.'}
(REV/'validacion.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
if errors:print(json.dumps({'status':'fail','errors':errors},ensure_ascii=False));sys.exit(1)
if '--revision-visual' in sys.argv:
    package=OUT/'ParkVision_BPMN_01_03_corregidos.zip'
    files=[p for p in OUT.glob('figura_0[123]*') if p.is_file()]
    files += [OUT/'figuras_01_03_corregidas.docx',OUT/'figuras_01_03_corregidas.pdf']
    files += [p for p in (OUT/'fuentes').glob('*bpmn_123*') if p.is_file()]
    files += list((OUT/'fuentes').glob('figura_0[123]*.bpmn.visual.json'))
    files += list((OUT/'fuentes').glob('figura_0[123]*.formal.json'))
    files += list((OUT/'fuentes').glob('figura_0[123]*.visual.json'))
    files += [p for p in REV.rglob('*') if p.is_file() and not any(v in p.relative_to(REV).parts for v in ['anteriores','word_tmp','word_paginas','word_pdfium','word_medios'])]
    files += [OUT/'evidencia/fuentes_manifest.json',OUT/'evidencia/codigo_inspeccionado.zip',OUT/'evidencia/snapshot_codigo.bundle']
    files += [p for p in (OUT/'evidencia/xsd').rglob('*') if p.is_file()]
    with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(set(files)):z.write(p,Path('diagramas_archify')/p.relative_to(OUT))
        links=''.join(f'<p><a href="{f["file"].replace(".bpmn",".html")}">Figura {i}</a></p>' for i,f in enumerate(formal,1))
        z.writestr('diagramas_archify/indice.html','<!doctype html><html lang="es"><meta charset="utf-8"><title>ParkVision BPMN 1 a 3</title><body style="font:18px Segoe UI,Arial;margin:40px;color:#25364a"><h1>ParkVision · figuras BPMN 1 a 3 corregidas</h1>'+links+'<p><a href="revision_bpmn_20261120/revision.html">Cambios, comprobaciones y pendientes</a></p><p>Este paquete contiene la corrección de las tres figuras. Las figuras 4–9 permanecen sin cambios en el proyecto.</p></body></html>')
    with zipfile.ZipFile(package) as z:
        if z.testzip():raise RuntimeError('ZIP no íntegro')
    print(json.dumps({'status':'pass','BPMN':len(formal),'subprocesses':[f['subprocesses'] for f in formal],'Archify':len(native),'Word_pages':3,'visual_review':visual,'package':str(package),'bytes':package.stat().st_size},ensure_ascii=False))
else:print(json.dumps({'status':'pass','visual_review':visual,'routes':route_checks},ensure_ascii=False))
