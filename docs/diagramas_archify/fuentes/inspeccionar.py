"""Extrae fuentes documentales sin modificar los documentos originales."""
from pathlib import Path
import hashlib, json, shutil, subprocess, zipfile
from xml.etree import ElementTree as ET

ROOT=Path(__file__).resolve().parents[3]
OUT=ROOT/'docs/diagramas_archify'
E=OUT/'evidencia'; E.mkdir(exist_ok=True)
O=OUT/'originales'; O.mkdir(exist_ok=True)
W={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
downloads=Path('C:/Users/keple/Downloads')
names=['ParkVision_Desarrollo_Implementacion_REVISION_INTEGRAL.docx','Desarrollo e Implementación Proyecto de Título REVISION.docx','Instrucciones Evaluacion + Rubrica UA2.docx','Instrucciones Evaluacion + Rubrica UA2 (1).docx']
manifest=[]
for name in names:
    p=downloads/name
    if not p.exists(): continue
    target=O/name; shutil.copy2(p,target)
    with zipfile.ZipFile(p) as z:
        d=ET.fromstring(z.read('word/document.xml'))
        pars=[''.join(t.itertext()) for t in d.findall('.//w:p',W)]
        (E/(p.stem+'.txt')).write_text('\n'.join(f'{i:04d} {t}' for i,t in enumerate(pars) if t.strip()),encoding='utf-8')
        if 'word/comments.xml' in z.namelist():
            c=ET.fromstring(z.read('word/comments.xml'))
            rows=[{'id':x.get('{'+W['w']+'}id'),'text':' '.join(''.join(t.itertext()) for t in x.findall('.//w:p',W))} for x in c]
            (E/(p.stem+'.comentarios.json')).write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
        if name==names[0]:
            media=O/'informe_media';media.mkdir(exist_ok=True)
            for f in z.namelist():
                if f.startswith('word/media/'):(media/Path(f).name).write_bytes(z.read(f))
            rels=ET.fromstring(z.read('word/_rels/document.xml.rels'))
            rel={x.get('Id'):x.get('Target') for x in rels}
            figures=[]
            for i,pn in enumerate(d.findall('.//w:p',W)):
                embeds=[x.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed') for x in pn.findall('.//{http://schemas.openxmlformats.org/drawingml/2006/main}blip')]
                if embeds:figures.append({'paragraph':i,'media':[rel.get(x) for x in embeds]})
            (E/'imagenes_informe.json').write_text(json.dumps(figures,ensure_ascii=False,indent=2),encoding='utf-8')
    manifest.append({'path':str(p),'copy':str(target.relative_to(OUT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
for name in ['bpmn_ocupacion.png','bpmn_permanencia.png','bpmn_falla.png','uml_casos.png','uml_componentes.png','er.png','topologia.png','infraestructura.png','arquitectura.png']:
    p=Path('D:/ProyectoTituloActualizado')/name
    if p.exists():shutil.copy2(p,O/name)
files=[]
for directory in ['operations','accounts','config']:
    files.extend(p for p in (ROOT/directory).rglob('*.py') if '__pycache__' not in p.parts)
files.extend(ROOT/n for n in ['compose.yaml','Dockerfile','requirements.txt','requirements-vision.txt','AGENTS.md'])
files.extend(ROOT/'docs'/n for n in ['README.md','ALCANCE.md','ESTADO_PROYECTO.md','VALIDACION.md','MONITOREO_MOSAICO_VIVO.md','VISITAS_OPERATIVAS.md','MAPA_ESTACIONAMIENTO.md','ARQUITECTURA.md'] if (ROOT/'docs'/n).exists())
files.extend(ROOT/'templates/operations'/n for n in ['live_monitor.html','live_map.html','live_plazas.html','operational_visits.html'])
files.extend(ROOT/'static/js'/n for n in ['live_monitor.js','live_map.js','notifications.js'])
snapshot=Path('D:/tmp/parkvision-archify-evidence-20261120')
snapshot.mkdir(parents=True,exist_ok=True)
hashes=[]
for p in files:
    rel=p.relative_to(ROOT); target=snapshot/rel;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,target)
    hashes.append({'path':rel.as_posix(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
head=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
status=subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain'],text=True)
(E/'estado_inicial_git.txt').write_text(status,encoding='utf-8')
if not (snapshot/'.git').exists():
    def git(*args):return subprocess.check_output(['git','-C',str(snapshot),*args],text=True).strip()
    git('init','--quiet');git('config','user.name','ParkVision Documentation Snapshot');git('config','user.email','documentation@localhost');git('remote','add','origin','https://github.com/IIKepler/parkvision.git');git('add','--all');git('commit','--quiet','-m','Evidence snapshot of working tree for diagrams 2026-11-20')
snaphead=subprocess.check_output(['git','-C',str(snapshot),'rev-parse','HEAD'],text=True).strip()
record={'date':'2026-11-20','repository':str(ROOT),'origin':'https://github.com/IIKepler/parkvision.git','original_head':head,'working_tree_dirty':True,'snapshot_root':str(snapshot),'snapshot_revision':snaphead,'files':hashes,'documents':manifest,'scope':'Inspección estática; sin ejecución del sistema ni conexión a cámaras o BD.'}
(E/'fuentes_manifest.json').write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
with zipfile.ZipFile(E/'codigo_inspeccionado.zip','w',zipfile.ZIP_DEFLATED) as z:
    for p in files:z.write(p,p.relative_to(ROOT).as_posix())
print(json.dumps({'output':str(OUT),'documents':len(manifest),'source_files':len(files),'snapshot':snaphead},ensure_ascii=False))
