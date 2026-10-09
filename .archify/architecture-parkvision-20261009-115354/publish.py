import hashlib
import html
import json
import sys
import zipfile
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).resolve().parent
catalog=json.loads((ROOT/'catalog.json').read_text(encoding='utf-8'))
manifest=json.loads((ROOT/'source-manifest.json').read_text(encoding='utf-8'))
types={'architecture':'Arquitectura','workflow':'Flujo de trabajo','sequence':'Secuencia','lifecycle':'Estados','dataflow':'Flujo de datos'}
receipts=[]
for item in catalog:
    slug=item['slug']
    folder=ROOT/slug
    log=folder/'last-command.log'
    if log.exists():
        r=json.JSONDecoder().raw_decode(log.read_text(encoding='utf-8').lstrip())[0]
    else:
        r=json.loads((folder/(slug+'.finalize-summary.json')).read_text(encoding='utf-8'))
    assert r['ok'] and r['status']=='pass',slug
    assert set(r['gates'].values())=={'pass'},slug
    for key,path in [('specification',folder/'candidate.json'),('artifact',folder/(slug+'.html'))]:
        assert hashlib.sha256(path.read_bytes()).hexdigest()==r[key]['sha256'],(slug,key)
    b=json.loads(Path(r['evidence']['browserCheckReceipt']).read_text(encoding='utf-8'))
    assert b['status']=='pass',slug
    item['receipt']=r['evidence']['receipt']
    item['browser']=r['evidence']['browserCheckReceipt']
    receipts.append({'slug':slug,'diagram_type':item['type'],'title':item['title'],
        'output':r['artifact']['path'],'specification_sha256':r['specification']['sha256'],
        'artifact_sha256':r['artifact']['sha256'],'gates':r['gates'],
        'browser_evidence':'passed','visual_review':'not_requested',
        'receipt':r['evidence']['receipt'],'browser_receipt':r['evidence']['browserCheckReceipt'],
        'quality':'showcase','diagnostics':r['diagnostics']})
(ROOT/'validation-receipts.json').write_text(json.dumps(receipts,ensure_ascii=False,indent=2),encoding='utf-8')
cards=[]
for i,item in enumerate(catalog,1):
    slug=item['slug']
    cards.append(f'''<article data-type="{item['type']}" data-search="{html.escape(item['title'].casefold())}">
      <span class="kind">{types[item['type']]}</span><span class="number">{i:02}</span>
      <h2><a href="{slug}/{slug}.html">{html.escape(item['title'])}</a></h2>
      <div class="links"><a class="open" href="{slug}/{slug}.html">Abrir diagrama ↗</a>
      <a href="{slug}/candidate.json">JSON editable</a></div></article>''')
document='''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>ParkVision IA · Colección de diagramas</title><style>
:root{color-scheme:light dark;--bg:#f3f6f5;--card:#fff;--ink:#152c2b;--muted:#54706d;--line:#d7e5e1;--accent:#087d68}
@media(prefers-color-scheme:dark){:root{--bg:#0d181a;--card:#142428;--ink:#e9f4f1;--muted:#adc3bd;--line:#2d4446;--accent:#68d9bc}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.6 system-ui,Segoe UI,sans-serif}
main{max-width:1180px;margin:auto;padding:48px 28px}header{max-width:880px;margin-bottom:32px}.eyebrow{color:var(--accent);font-size:13px;text-transform:uppercase;letter-spacing:.12em;font-weight:700}
h1{font-size:clamp(30px,4vw,48px);line-height:1.15;margin:12px 0 20px;letter-spacing:-.035em}p{color:var(--muted)}
a{color:var(--accent);text-underline-offset:4px}.summary{border:1px solid var(--line);border-radius:12px;padding:14px 20px;background:var(--card);margin:24px 0}
.toolbar{display:flex;gap:12px;flex-wrap:wrap;margin:24px 0}input,select{font:inherit;padding:10px 14px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink)}input{flex:1;min-width:200px}select{min-width:210px}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:16px}article{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:24px;position:relative}article h2{font-size:21px;line-height:1.3;margin:18px 0 24px;min-height:54px}article h2 a{color:var(--ink);text-decoration:none}article h2 a:hover{text-decoration:underline}
.kind{font-size:12px;font-weight:700;color:var(--accent)}.number{position:absolute;right:24px;top:22px;color:var(--muted);font:14px ui-monospace,monospace}.links{display:flex;gap:16px;flex-wrap:wrap;font-size:13px}.open{font-weight:700}
details{margin-top:32px;padding:20px;border:1px solid var(--line);border-radius:12px}summary{cursor:pointer;font-weight:700}code{overflow-wrap:anywhere;font-size:13px}footer{font-size:13px;color:var(--muted);margin-top:30px}[hidden]{display:none!important}:focus-visible{outline:3px solid var(--accent);outline-offset:4px}
</style></head><body><main><header><div class="eyebrow">ParkVision IA · Código local · 9 de octubre de 2026</div>
<h1>El proyecto, en 16 diagramas</h1><p>Arquitectura, despliegue, modelo de datos y los recorridos de acceso, cámaras, YOLO, zonas, alertas y reportes. Cada diagrama es un HTML independiente con tema claro/oscuro, exploración y exportación de imágenes.</p></header>
<div class="summary"><strong>16 de 16 con validación automática aprobada.</strong> Referencias del código, esquema, composición y navegador verificados. No se realizó revisión visual manual.</div>
<div class="toolbar"><input id="search" type="search" aria-label="Buscar diagramas" placeholder="Buscar: YOLO, cámaras, datos…"><select id="type" aria-label="Filtrar por tipo"><option value="all">Todos los tipos</option><option value="architecture">Arquitectura</option><option value="workflow">Flujos de trabajo</option><option value="sequence">Secuencias</option><option value="lifecycle">Estados</option><option value="dataflow">Flujos de datos</option></select></div>
<p id="count" aria-live="polite">16 diagramas</p><section class="grid" aria-label="Diagramas">'''+''.join(cards)+'''</section>
<details><summary>Alcance, fuentes y validación</summary><p>Los diagramas representan el código actual del proyecto. Compose describe una configuración disponible, sin un servicio de inferencia declarado. El entrenamiento es una herramienta opcional; no se presenta como un modelo entrenado ni validado en terreno. RTSP, reservas y ocupación real siguen pendientes.</p>
<p>Las referencias se comprobaron contra una copia local del código, incluyendo los cambios sin commit. La copia no contiene .env, videos, pesos, bases ni logs. Las referencias están en modo local; el commit de evidencia no se publicó.</p><p>Commit original: <code>'''+manifest['original_revision']+'''</code><br>Copia de evidencia: <code>'''+manifest['snapshot_revision']+'''</code></p>
<p><a href="validation-receipts.json">Recibos y hashes de los 16 diagramas</a> · <a href="source-manifest.json">Manifiesto de fuentes</a> · <a href="README.md">Guía de la colección</a></p></details>
<footer>Generado con Archify 3.0.1. Los controles automáticos no equivalen a una validación de precisión de YOLO o del estacionamiento en terreno.</footer></main>
<script>const q=document.querySelector('#search'),type=document.querySelector('#type'),cards=[...document.querySelectorAll('article')];function filter(){let n=0;for(const c of cards){const ok=(type.value==='all'||type.value===c.dataset.type)&&c.dataset.search.includes(q.value.trim().toLocaleLowerCase('es'));c.hidden=!ok;if(ok)n++}document.querySelector('#count').textContent=n+' diagramas'}q.addEventListener('input',filter);type.addEventListener('change',filter)</script></body></html>'''
(ROOT/'index.html').write_text(document,encoding='utf-8')
readme=['# Diagramas de ParkVision IA','', 'Abre `index.html` para explorar la colección. Los HTML funcionan de forma independiente y contienen SVG y los controles de Archify. Puedes exportar imágenes desde cada visor.','',
 '16 diagramas en los cinco modos: arquitectura, workflow, sequence, lifecycle y dataflow.','',
 '## Validación','',
 'Todos los diagramas tienen gates validate, deliver, check y browser-check aprobados con perfil showcase, sin errores ni advertencias. La validación de artefactos incluye los nueve controles de showcase. No se realizó revisión visual manual. Los avisos de recorrido largo que figuren en recibos son recomendaciones, no fallos.','',
 'El navegador automático midió claro a 1440×900, 1600×1000, 1920×1080 y 2048×1320, y oscuro en los extremos, junto con el estado de lectura estática.','',
 '`validation-receipts.json` conserva el SHA-256 de cada candidate.json y HTML, y la ruta del recibo completo y del control de navegador. Las identidades de esos archivos se comprobaron de nuevo al construir este índice.','',
 '## Fuentes','',
 'Se creó evidence-repo con una lista explícita de código y documentación; sin secretos ni datos operativos. El proyecto original y su historial no se modificaron para crear esta copia.','',
 f"Commit original: `{manifest['original_revision']}`. Copia local de evidencia: `{manifest['snapshot_revision']}`. Esta copia no fue publicada.",'',
 'Los candidate.json corresponden a los diagramas finales. generate.py conserva la autoría inicial; los scripts de reparación documentan ajustes de composición. Para modificar un diagrama, edita su candidate.json y utiliza finalize con --repo-root evidence-repo y --quality showcase. Al cambiar un HTML con evidencia previa, usa un nuevo --out-dir.','',
 '## Inventario','', '| Diagrama | Tipo | HTML | JSON |', '|---|---|---|---|']
for item in catalog:
    s=item['slug']
    readme.append(f"| {item['title']} | {item['type']} | [{s}.html]({s}/{s}.html) | [candidate.json]({s}/candidate.json) |")
readme+=['','## Límites','', 'Compose solo declara web y db. El entrenamiento opcional no se ejecutó para hacer estos diagramas. No se añaden RTSP, biometría, reservas o ocupación en vivo. Las capacidades futuras no se representan como implementadas.','', 'El índice es una página de navegación; la validación Archify corresponde a los 16 HTML de diagramas.']
(ROOT/'README.md').write_text('\n'.join(readme)+'\n',encoding='utf-8')
bundle=ROOT/'parkvision-diagramas.zip'
with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED) as z:
    for name in ['index.html','README.md','catalog.json','source-manifest.json','validation-receipts.json']:
        z.write(ROOT/name,name)
    for item in catalog:
        s=item['slug']
        for p in (ROOT/s).rglob('*'):
            if p.is_file() and p.suffix in ['.html','.json']:
                z.write(p,p.relative_to(ROOT).as_posix())
print(json.dumps({'diagrams':len(receipts),'status':'all-pass','index':str(ROOT/'index.html'),'zip':str(bundle)},ensure_ascii=False))
