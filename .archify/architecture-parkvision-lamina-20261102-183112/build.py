"""Create a technical SVG presentation from the verified Archify component map."""
from pathlib import Path
from copy import deepcopy
import json
import html
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
PREVIOUS = ROOT.parent / 'architecture-parkvision-iconos-20261102-182711'
source = json.loads((PREVIOUS / 'candidate.json').read_text(encoding='utf-8'))
old_svg = ET.parse(PREVIOUS / 'parkvision-arquitectura.svg').getroot()
NS = '{http://www.w3.org/2000/svg}'
ET.register_namespace('', 'http://www.w3.org/2000/svg')

def brand(name, x, y, size):
    group = next(n for n in old_svg.iter() if n.get('data-brand-mark') == name)
    paths = []
    for child in group:
        if child.tag == NS + 'path':
            copied = deepcopy(child)
            copied.attrib.pop('transform', None)
            paths.append(ET.tostring(copied, encoding='unicode'))
    return f'<g transform="translate({x} {y}) scale({size / 24})">{"".join(paths)}</g>'

def text(x, y, value, cls='small', anchor='middle'):
    return f'<text x="{x}" y="{y}" class="{cls}" text-anchor="{anchor}">{html.escape(value)}</text>'

def route(start, end, d, label, x, y, dashed=False):
    return (f'<g data-from="{start}" data-to="{end}"><path class="route" '
            f'd="{d}" {"stroke-dasharray=\"8 6\"" if dashed else ""}/>'
            + text(x, y, label, 'edge') + '</g>')

def node(id, content):
    component = next(n for n in source['components'] if n['id'] == id)
    title = component['label'].split(' ', 1)[1]
    return f'<g class="node" id="{id}" tabindex="0" role="button" aria-label="{html.escape(title)}"><title>{html.escape(component["sublabel"])}</title>{content}</g>'

defs = '''<defs>
<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0 1L9 5L0 9" fill="none" stroke="#475569" stroke-width="1.7"/></marker>
<symbol id="server" viewBox="0 0 120 110"><path d="M20 12L88 12L105 28L105 103L20 103Z" fill="#f6ceb0" stroke="#b96e36" stroke-width="3"/><path d="M88 12V28H105M20 28H105" fill="none" stroke="#b96e36" stroke-width="3"/><g fill="#fff6eb" stroke="#b96e36" stroke-width="2"><rect x="32" y="40" width="61" height="15" rx="2"/><rect x="32" y="63" width="61" height="15" rx="2"/></g><circle cx="83" cy="89" r="4" fill="#589d76"/></symbol>
<symbol id="disk" viewBox="0 0 120 110"><path d="M15 24V87C15 108 105 108 105 87V24" fill="#ddd6f3" stroke="#7d68a7" stroke-width="3"/><ellipse cx="60" cy="24" rx="45" ry="17" fill="#eee9fa" stroke="#7d68a7" stroke-width="3"/><path d="M15 54C15 76 105 76 105 54M15 78C15 100 105 100 105 78" fill="none" stroke="#7d68a7" stroke-width="2"/></symbol>
<symbol id="document" viewBox="0 0 100 120"><path d="M15 8H65L88 31V112H15Z" fill="#f3eee9" stroke="#a78367" stroke-width="3"/><path d="M65 8V31H88" fill="#eadaca" stroke="#a78367" stroke-width="3"/><path d="M29 47H74M29 58H74M29 69H61" stroke="#a78367" stroke-width="3"/><rect x="24" y="83" width="55" height="20" rx="3" fill="#b56348"/><text x="51" y="98" text-anchor="middle" font-family="Arial" font-size="14" font-weight="bold" fill="white">PDF</text></symbol>
<symbol id="film" viewBox="0 0 120 110"><rect x="12" y="12" width="96" height="84" rx="5" fill="#d9edf0" stroke="#428a94" stroke-width="3"/><path d="M30 12V96M90 12V96M12 32H30M12 53H30M12 75H30M90 32H108M90 53H108M90 75H108" stroke="#428a94" stroke-width="3"/><path d="M49 36L75 54L49 73Z" fill="#428a94"/></symbol>
<symbol id="monitor" viewBox="0 0 150 120"><rect x="10" y="10" width="130" height="82" rx="6" fill="#e1eef5" stroke="#47778d" stroke-width="3"/><path d="M10 78H140M65 92V107M85 92V107M44 109H106" fill="none" stroke="#47778d" stroke-width="4"/><circle cx="75" cy="39" r="11" fill="#92b9cb"/><path d="M50 69C50 44 100 44 100 69" fill="#92b9cb"/></symbol>
<symbol id="model" viewBox="0 0 120 110"><rect x="27" y="22" width="68" height="68" rx="7" fill="#dcebd8" stroke="#678c5b" stroke-width="3"/><path d="M40 8V22M60 8V22M80 8V22M40 90V104M60 90V104M80 90V104M13 36H27M13 56H27M13 76H27M95 36H109M95 56H109M95 76H109M44 40L76 44L49 72L44 40L78 73L76 44" fill="none" stroke="#678c5b" stroke-width="2.5"/><g fill="#fff" stroke="#678c5b" stroke-width="2"><circle cx="44" cy="40" r="5"/><circle cx="76" cy="44" r="5"/><circle cx="49" cy="72" r="5"/><circle cx="78" cy="73" r="5"/></g></symbol>
</defs>'''

parts = ['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1140" role="img" aria-labelledby="title description">
<title id="title">ParkVision IA — Arquitectura local</title><desc id="description">Diagrama técnico con equipos, logos y conexiones. Navegador, aplicación Django, MP4 privados, PostgreSQL, procesador YOLO, pesos locales e informe PDF.</desc>
<style>text{font-family:Arial,Helvetica,sans-serif;fill:#243746}.heading{font-size:30px;font-weight:700}.name{font-size:22px;font-weight:700}.small{font-size:16px;fill:#526575}.group-label{font-size:17px;font-weight:700;letter-spacing:1px}.edge{font-size:16px;fill:#425766;paint-order:stroke;stroke:#fff;stroke-width:8px;stroke-linejoin:round}.route{fill:none;stroke:#475569;stroke-width:2.4;marker-end:url(#arrow);stroke-linejoin:round}.node{cursor:pointer;outline:none}.node:hover,.node:focus{filter:drop-shadow(0 0 5px #8bbbc9)}.node:focus{outline:2px dashed #377d8a;outline-offset:8px}</style>
<rect width="1600" height="1140" fill="white"/>''', defs,
text(60, 53, 'ParkVision IA', 'heading', 'start'), text(60, 82, 'Arquitectura local · Diagrama de componentes', 'small', 'start'),
text(1540, 55, 'ESTADO DEL CÓDIGO · 02 NOV 2026', 'small', 'end'),
'<path d="M60 108H1540" stroke="#dbe4e8"/>',
'<rect x="555" y="145" width="970" height="880" rx="3" fill="#fcfcfb" stroke="#c9d1d4" stroke-width="1.6"/>',
'<rect x="575" y="164" width="12" height="12" fill="#85a75c"/>', text(601, 176, 'EQUIPO LOCAL · APLICACIÓN, DATOS Y VISIÓN', 'group-label', 'start'),
'<rect x="1120" y="475" width="365" height="265" rx="3" fill="#fffaf4" stroke="#d1b89e" stroke-dasharray="6 5"/>',
text(1140, 726, 'PROCESO INDEPENDIENTE', 'small', 'start'),
route('browser','web','M325 280H665','HTTP local',480,264),
route('web','media','M815 280H1200','Carga / lectura privada',1005,264),
route('web','postgres','M740 380V535','ORM / transacciones',840,454),
route('worker','postgres','M1195 595H825','Cola y resultados',1008,577,True),
route('worker','media','M1300 535V405','Lee MP4',1350,454),
route('worker','weights','M1300 750V820','Carga pesos',1364,790),
route('web','pdf','M665 318H470V600H315','Genera PDF',470,461),
route('pdf','browser','M235 535V410','Descarga',285,455),
node('browser','<use href="#monitor" x="160" y="220" width="150" height="120"/>'+text(235,365,'Guardia / Administrador','name')+text(235,391,'Navegador web')),
node('web',brand('django',675,221,90)+'<use href="#server" x="776" y="240" width="54" height="52"/>'+text(740,344,'Django + Uvicorn','name')+text(740,370,'Sesión · roles · CSRF · WhiteNoise')),
node('media','<use href="#film" x="1240" y="217" width="120" height="110"/>'+text(1300,351,'Videos MP4 privados','name')+text(1300,378,'Archivos locales · acceso autorizado')),
node('postgres','<use href="#disk" x="665" y="533" width="150" height="138"/>'+brand('postgresql',722,551,42)+text(740,703,'PostgreSQL','name')+text(740,730,'Datos · cola · detecciones · alertas')),
node('worker','<use href="#server" x="1205" y="535" width="110" height="101"/>'+brand('pytorch',1333,558,57)+text(1300,666,'Procesador YOLO','name')+text(1300,693,'OpenCV · PyTorch · ByteTrack')),
node('pdf','<use href="#document" x="185" y="535" width="100" height="120"/>'+text(235,692,'Informe PDF','name')+text(235,719,'ReportLab · descarga autorizada')),
node('weights','<use href="#model" x="1240" y="825" width="120" height="110"/>'+text(1300,962,'Modelo local .pt','name')+text(1300,990,'Pesos preparados explícitamente')),
text(600,880,'Operación del sistema','name','start'),text(600,911,'Monitoreo · zonas · ocupación · visitas','small','start'),text(600,938,'Alertas · permisos · reportes','small','start'),
'<path d="M60 1055H1540" stroke="#dbe4e8"/>',text(60,1088,'Las flechas indican quién inicia la operación. El PDF es una salida del proceso web, no otro servidor.','small','start'),text(60,1115,'Procesamiento local con MP4. La conexión a cámaras en vivo continúa como propuesta.','small','start'), '</svg>']
svg = ''.join(parts)
ET.fromstring(svg)
(ROOT/'parkvision-arquitectura.svg').write_text(svg, encoding='utf-8')
page = '''<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ParkVision · Arquitectura técnica</title><style>
body{margin:0;background:#edf1f4;color:#243746;font-family:Arial,sans-serif}header{padding:14px 24px;display:flex;gap:14px;align-items:center;flex-wrap:wrap;background:white;border-bottom:1px solid #cdd8dd}header strong{margin-right:auto}button,a{font:inherit;color:#24546b;background:white;border:1px solid #acbec7;border-radius:5px;padding:9px 13px;cursor:pointer;text-decoration:none}button:focus-visible,a:focus-visible{outline:3px solid #438ba4;outline-offset:2px}main{padding:24px;overflow:auto}#sheet{min-width:760px;max-width:1600px;margin:auto;background:white;box-shadow:0 3px 20px #21344315}svg{display:block;width:100%;height:auto}#detail{padding:20px 28px;background:#f8fafb;border-top:1px solid #dbe4e8;line-height:1.6}#detail:empty{display:none}@media print{header,#detail{display:none}main{padding:0}#sheet{min-width:0;max-width:none;box-shadow:none}body{background:white}@page{size:A3 landscape;margin:10mm}}</style>
<header><strong>ParkVision · Arquitectura técnica</strong><button id="out" aria-label="Alejar">−</button><button id="fit">Ajustar</button><button id="in" aria-label="Acercar">+</button><a href="parkvision-arquitectura.svg" download>Descargar SVG</a><a href="parkvision-arquitectura.png" download>Descargar PNG</a><button id="print">Imprimir / PDF</button></header><main><div id="sheet">''' + svg + '''<div id="detail" role="status" aria-live="polite"></div></div></main><script>
const info=INFO; let zoom=1;const sheet=document.getElementById('sheet');function resize(){sheet.style.width=zoom===1?'':(Math.min(innerWidth-48,1600)*zoom)+'px';sheet.style.maxWidth=zoom===1?'1600px':'none'}document.getElementById('in').onclick=()=>{zoom=Math.min(2.5,zoom+.25);resize()};document.getElementById('out').onclick=()=>{zoom=Math.max(.75,zoom-.25);resize()};document.getElementById('fit').onclick=()=>{zoom=1;resize()};document.getElementById('print').onclick=()=>print();for(const n of document.querySelectorAll('.node')){const show=()=>{document.getElementById('detail').textContent=info[n.id]};n.onclick=show;n.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();show()}}}addEventListener('resize',resize);
</script></html>'''
info = {c['id']: c['label'].split(' ',1)[1] + ' — ' + c['sublabel'] + '. ' + c['tag'] for c in source['components']}
page = page.replace('INFO', json.dumps(info, ensure_ascii=False))
(ROOT/'parkvision-arquitectura.html').write_text(page, encoding='utf-8')
assert len(ET.fromstring(svg).findall('.//'+NS+'g[@data-from]')) == len(source['connections'])
print('Generated SVG and HTML: 7 components, 8 preserved relationships.')
