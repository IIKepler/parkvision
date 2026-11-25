"""Comprueba la entrega documental, las fuentes y los modelos BPMN."""
from pathlib import Path
from collections import Counter, defaultdict
from lxml import etree as E
from PIL import Image
import hashlib, json, subprocess, sys, zipfile
OUT=Path(__file__).resolve().parents[1];ROOT=OUT.parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
meta=json.loads((OUT/'evidencia/fuentes_manifest.json').read_text(encoding='utf-8'))
errors=[];native=[];formal=[];bn='http://www.omg.org/spec/BPMN/20100524/MODEL'
schema=E.XMLSchema(E.parse(str(OUT/'evidencia/xsd/BPMN20.xsd')))
for p in sorted(OUT.glob('*.bpmn')):
    tree=E.parse(str(p));ok=schema.validate(tree);local=[]
    if not ok:local.append(str(schema.error_log))
    ids=[n.get('id') for n in tree.iter() if n.get('id')]
    if len(set(ids))!=len(ids):local.append('IDs duplicados')
    containers=[n for n in tree.iter() if E.QName(n).localname in {'process','subProcess'}]
    for container in containers:
        nodes={n.get('id'):E.QName(n).localname for n in container if E.QName(n).localname in {'startEvent','endEvent','userTask','serviceTask','subProcess','exclusiveGateway'}}
        flows=[n for n in container if E.QName(n).localname=='sequenceFlow'];inc=Counter();out=Counter();adj=defaultdict(list)
        for edge in flows:
            src,dst=edge.get('sourceRef'),edge.get('targetRef')
            if src not in nodes or dst not in nodes:local.append('Flujo fuera de su contenedor: '+edge.get('id'))
            inc[dst]+=1;out[src]+=1;adj[src].append(dst)
        starts=[k for k,v in nodes.items() if v=='startEvent'];ends=[k for k,v in nodes.items() if v=='endEvent']
        if not starts or not ends:local.append('Sin inicio o fin: '+container.get('id'))
        for key,kind in nodes.items():
            if kind=='startEvent' and inc[key]:local.append('Inicio con entrada: '+key)
            if kind=='endEvent' and out[key]:local.append('Fin con salida: '+key)
            if kind!='endEvent' and not out[key]:local.append('Nodo sin continuación: '+key)
            if kind=='exclusiveGateway' and out[key]<2:local.append('XOR sin ramas suficientes: '+key)
        visited=set();stack=list(starts)
        while stack:
            node=stack.pop()
            if node in visited:continue
            visited.add(node);stack.extend(adj[node])
        if set(nodes)-visited:local.append('Nodos inalcanzables: '+str(sorted(set(nodes)-visited)))
    record={'file':p.name,'sha256':sha(p),'xsd':'pass' if ok else 'fail','containers':len(containers),'subprocesses':len(containers)-1,'structural_errors':local}
    formal.append(record);errors.extend(local)
geo=json.loads((OUT/'evidencia/verificacion_visual_geometria.json').read_text(encoding='utf-8'))
for item in geo:
    if item['outside'] or item['overlaps'] or item.get('outsideBoxes'):errors.append('Defecto geométrico: '+item['figure'])
for i,p in enumerate(sorted(OUT.glob('figura_*.json')),1):
    receipt=json.loads((OUT/f'archify/{i:02d}/visor.finalize.json').read_text(encoding='utf-8'))
    summary=json.loads((OUT/f'archify/{i:02d}/visor.finalize-summary.json').read_text(encoding='utf-8'))
    artifact=OUT/f'archify/{i:02d}/visor.html'
    if not summary['ok'] or summary['specification']['sha256']!=sha(p) or summary['artifact']['sha256']!=sha(artifact):errors.append('Recibo Archify no vigente: '+str(i))
    validation=receipt['stages']['deliver']['receipt']['validation']
    native.append({'figure':i,'diagram_type':'architecture (complementaria)','output':str(artifact),'specification_sha256':sha(p),'artifact_sha256':sha(artifact),'validation':validation,'browser_evidence':summary['gates']['browser-check'],'visual_review':'not_requested','receipt':f'archify/{i:02d}/visor.finalize-summary.json'})
for f in meta['files']:
    if sha(ROOT/f['path'])!=f['sha256']:errors.append('Archivo fuente cambió durante la tarea: '+f['path'])
for d in meta['documents']:
    if sha(OUT/d['copy'])!=d['sha256']:errors.append('Original documental no idéntico: '+d['copy'])
images=[]
for p in sorted(OUT.glob('figura_*.png')):
    with Image.open(p) as image:w,h=image.size
    if w!=4200:errors.append('Ancho de PNG inesperado: '+p.name)
    images.append({'file':p.name,'width':w,'height':h,'sha256':sha(p),'svg_sha256':sha(p.with_suffix('.svg'))})
if len(images)!=9 or len(native)!=9 or len(formal)!=3:errors.append('Cantidad de figuras incompleta')
word=json.loads((OUT/'evidencia/word_paginas.json').read_text(encoding='utf-8'))
if len(word)!=9 or not all(x['width_pt']==792 and x['height_pt']==612 for x in word):errors.append('La prueba Word no tiene nueve páginas carta horizontal')
before=set((OUT/'evidencia/estado_inicial_git.txt').read_text(encoding='utf-8').splitlines())
after=subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain'],text=True)
delta=sorted(set(after.splitlines())-before)
unexpected=[x for x in delta if 'docs/diagramas_archify/' not in x]
if unexpected:errors.append('Cambio Git ajeno a la carpeta documental: '+str(unexpected))
record={'date':'2026-11-20','status':'pass' if not errors else 'fail','errors':errors,'scope':'Rediseño visual según referencia. Las vistas compactas no sustituyen los modelos BPMN ni el detalle técnico.','archify':native,'BPMN':formal,'compact_geometry':{'figures':len(geo),'text_outside':sum(len(x['outside']) for x in geo),'text_overlaps':sum(len(x['overlaps']) for x in geo)},'images':images,'Word':{'pages':len(word),'page_size':'Letter 792×612 pt, horizontal','image_width_cm':25.4,'docx_sha256':sha(OUT/'laminas_carta.docx'),'pdf_sha256':sha(OUT/'laminas_carta.pdf')},'source_files_unchanged':not any('fuente cambió' in x for x in errors),'git_new_paths':delta,'repository':{'original_head':meta['original_head'],'evidence_revision':meta['snapshot_revision']},'perceptual_review':'passed' if '--revision-visual' in sys.argv else 'pending','UML':'Revisión manual; sin validador UML/XMI','rubric':'Criterio de tres procesos/subprocesos aportado por usuario; rúbrica específica no localizada.'}
(OUT/'evidencia/validacion_entrega.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
if errors:
    print(json.dumps({'status':'fail','errors':errors},ensure_ascii=False));sys.exit(1)
bundle=OUT/'evidencia/snapshot_codigo.bundle'
if not bundle.exists():subprocess.run(['git','-C',meta['snapshot_root'],'bundle','create',str(bundle),'--all'],check=True,capture_output=True)
zip_path=OUT/'ParkVision_diagramas_archify.zip'
if '--revision-visual' in sys.argv:
    with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(OUT.rglob('*')):
            if not p.is_file() or p==zip_path:continue
            rel=p.relative_to(OUT)
            if any(x in rel.parts for x in ['__pycache__','word_tmp','word_paginas','version_anterior']):continue
            if p.name in ['word_crop.png','png_crop.png','pdf_crop2.png','jpg_crop.png','pdf_imagen9.png','word_pdfium9.png']:continue
            if 'Rubrica UA2' in p.name:continue
            if p.name.startswith('.archify-') or p.name.startswith('diagnostico_'):continue
            z.write(p,Path('diagramas_archify')/rel)
    with zipfile.ZipFile(zip_path) as z:
        bad=z.testzip()
    if bad:raise RuntimeError('ZIP corrupto: '+bad)
print(json.dumps({'status':'pass','Archify':len(native),'BPMN':len(formal),'PNG':len(images),'Word_pages':len(word),'source_files_unchanged':record['source_files_unchanged'],'perceptual_review':record['perceptual_review'],'package':str(zip_path) if '--revision-visual' in sys.argv else None},ensure_ascii=False))
