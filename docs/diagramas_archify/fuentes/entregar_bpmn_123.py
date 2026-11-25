"""Registro de cambios y prueba de inserción Word de las tres figuras."""
from pathlib import Path
from html import escape
import json
from docx import Document
from docx.shared import Inches,Cm,Pt,RGBColor
from docx.enum.section import WD_ORIENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from PIL import Image
from corregir_bpmn_123 import STEMS,TITLES
OUT=Path(__file__).resolve().parents[1];REV=OUT/'revision_bpmn_20261120'
doc=Document();sec=doc.sections[0];sec.orientation=WD_ORIENT.LANDSCAPE;sec.page_width=Inches(11);sec.page_height=Inches(8.5)
sec.top_margin=sec.bottom_margin=Inches(.3);sec.left_margin=sec.right_margin=Inches(.5)
style=doc.styles['Normal'];style.font.name='Arial';style.font.size=Pt(9);style.font.color.rgb=RGBColor(0,0,0)
style.paragraph_format.line_spacing=1;style.paragraph_format.space_after=Pt(0)
doc.settings.element.append(OxmlElement('w:doNotAutoCompressPictures'))
doc.core_properties.title='Figuras BPMN corregidas de ParkVision'
media=REV/'word_medios';media.mkdir(exist_ok=True)
captions=[]
for i,(stem,title) in enumerate(zip(STEMS,TITLES),1):
    if i>1:doc.add_page_break()
    para=doc.add_paragraph();para.alignment=WD_ALIGN_PARAGRAPH.CENTER;para.paragraph_format.keep_with_next=True
    Image.open(OUT/(stem+'.png')).convert('RGB').save(media/(stem+'.jpg'),quality=100,subsampling=0)
    image=para.add_run().add_picture(str(media/(stem+'.jpg')),width=Cm(24))
    caption=f'Figura {i}. {title}. Fuente: elaboración propia a partir del código de ParkVision y BPMN 2.0.2. '
    caption+='El soporte del tercer carril es propuesto.' if i==3 else 'Los subprocesos [+] se detallan en el modelo y el visor.'
    image._inline.docPr.set('descr',caption);captions.append(caption)
    p=doc.add_paragraph(caption);p.paragraph_format.space_before=Pt(3)
doc.save(OUT/'figuras_01_03_corregidas.docx')
(REV/'pies_figura.txt').write_text('\n\n'.join(captions),encoding='utf-8')
changes=[
('1','Se recuperó el azul grisáceo del informe. Se separaron Administrador, Aplicación, Procesador local y Guardia; se añadieron inicio, fin de iteración, decisiones de disponibilidad/vigencia/avisos y los subprocesos Evaluar ocupación y Revisar alertas.','La prueba de fuente utiliza probe como paso operativo previo; start crea LiveSession sin exigir una prueba previa. YOLO26s es el peso configurado por defecto; no se ha comprobado aquí su carga real.'),
('2','Se conservaron las dos secciones verdes. Se añadieron decisiones Sí/No para vigencia, ocupación, plazo y aviso pendiente. Se incorporaron Confirmar ocupación y Revisar vencimiento como subprocesos reales. El hueco alcanza la evaluación del plazo y un aviso ya reconocido puede continuar sin nueva revisión automática.','El criterio es ahora ≥ inicio + límite. Confirmación positiva: 2 s; estimación libre: 3 s; vigencia: 0 ≤ edad < 3 s y coherencia de imagen/resultado. El reconocimiento no cierra LiveStay.'),
('3','Se conservaron las tres secciones verdes, con soporte delimitado por borde discontinuo. Se añadieron diagnóstico, decisiones de captura recuperable/fallo fatal/recuperación/soporte y verificación antes del cierre propuesto.','El transporte vivo reintenta con timeout HTTP 3 s y espera 1 s. Un capturador muerto o error/timeout fatal de inferencia detiene y exige reinicio; una espera temporal no es fatal por sí sola. No se incorpora software de tickets ni SLA.')]
sources=[
('operations/live_state.py:14, 77–101, 149–230','Vigencia, coherencia de secuencias, confirmaciones 2/3 s, apertura/cierre de estancias, huecos y vencimientos durante incertidumbre.'),
('operations/live_worker.py:97–179, 205–216, 289–390','El trabajador publica resultados, persiste reglas, marca obsolescencia y detiene tras muerte de captura/inferencia, error o umbrales 30/90 s.'),
('operations/live_transport.py:23–45, 86–167','HTTP MJPEG en IPv4 privada; timeout 3 s, espera 1 s y subproceso infer → LocalDetector.'),
('operations/live_views.py:154–211, 297–311','Permisos de configuración, probe/start, creación de LiveSession, detener y reconocimiento.'),
('operations/notification_reviews.py:58–108','Confirmar/descartar, motivo, control de versión, primer reconocimiento y AuditEvent.details.'),
('operations/models.py:459–551','LiveCamera única, LiveSession, LiveStay y LiveExpiry único por estancia.'),
('config/settings.py:110; operations/vision.py:29–61','Peso yolo26s.pt por defecto y carga de detector local; una variable de entorno puede cambiar el peso.'),
('ParkVision_Desarrollo_Implementacion_REVISION_INTEGRAL.docx, 3.1–3.1.3','Último informe disponible en Descargas, fecha de modificación 19-11-2026; se contrastaron sus párrafos y las tres imágenes insertadas.'),
('figura_09_arquitectura.svg','Coherencia con una fuente local, captura/YOLO fuera de Django, PostgreSQL y revisión humana. Esta figura no se modificó.')]
body=['<h1>Corrección BPMN de las figuras 1 2 y 3</h1><p>Se conserva la identidad visual de cada figura y se incorporan eventos, compuertas exclusivas, flujos y dos subprocesos por proceso principal. Se documenta la cobertura del criterio 2.1.2.3 aportado en la solicitud: tres procesos principales con sus respectivos subprocesos. No se afirma aceptación docente ni validación contra una rúbrica completa no aportada.</p>',
'<p><a href="../indice.html">Galería general</a> · <a href="../figuras_01_03_corregidas.docx">Tres láminas en Word</a> · <a href="../figuras_01_03_corregidas.pdf">Tres láminas en PDF</a> · <a href="../ParkVision_BPMN_01_03_corregidos.zip">Paquete de esta corrección</a> · <a href="validacion.json">Registro de validación</a>.</p>',
'<h2>Cambios por figura</h2><table><tr><th>Figura</th><th>Corrección</th><th>Condición de alcance</th></tr>']
for n,change,scope in changes:body.append('<tr><td><a href="../'+STEMS[int(n)-1]+'.html">'+n+'</a></td><td>'+escape(change)+'</td><td>'+escape(scope)+'</td></tr>')
body+=['</table><h2>Contenido y edición</h2><p>Cada figura entrega PNG de 4.200 px, SVG, HTML de lectura, JSON workflow de Archify y modelo .bpmn con semántica BPMN y coordenadas DI. Los subprocesos no son los carriles: cada actividad [+] contiene inicio, actividades y término en el archivo BPMN, además de una lámina de detalle y una sección desplegable del HTML. El generador reproducible es <a href="../fuentes/corregir_bpmn_123.py">corregir_bpmn_123.py</a>; el inventario de cada modelo se conserva en fuentes/*.bpmn.visual.json.</p>',
'<p>Archify instalado no ofrece renderer ni validador de BPMN 2.0.2. Por eso sus JSON/visores workflow son complementarios y sus recibos no prueban conformidad BPMN. La figura principal usa notación BPMN formal y el archivo .bpmn se comprueba por separado con el XSD oficial de OMG, recorridos de grafo y revisión manual. La interfaz fija del visor nativo puede mostrar controles en inglés; las figuras están en español.</p>',
'<h2>Responsabilidades y lectura del proceso</h2><p>Se modela un proceso organizativo por figura, con carriles internos; todos sus conectores son flujos de secuencia continuos. No hay piscinas externas ni flujos de mensaje simulados. En la primera figura se mantienen las tres responsabilidades de configuración, aplicación y procesamiento, y se incorpora explícitamente el cuarto carril del guardia. En permanencia, Presentar aviso corresponde al panel Django y Registrar reconocimiento a la acción enviada por el guardia; la persistencia la realiza Django. En fallas, las verificaciones, intervención y cierre del tercer carril son un procedimiento humano propuesto. Su borde discontinuo delimita alcance; no convierte los flujos de secuencia en mensajes.</p>',
'<p>El fin de iteración de supervisión y los finales Seguir observando/Seguir monitoreo no detienen la sesión activa: representan la conclusión de esa evaluación. Una nueva iteración continúa la captura/observación. El fin Verificación pendiente tampoco declara resuelta la incidencia. El cierre propuesto solo se alcanza tras la salida Sí de Recuperación efectiva.</p>',
'<p>El subproceso de confirmación aplica reglas alternativas: presencia sostenida durante 2 s permite ocupado; ausencia válida durante 3 s permite libre estimado; sin confirmación se espera. Una imagen de vista previa reciente no reemplaza una inferencia válida. Las estancias y su reloj permanecen inciertos durante un hueco y puede generarse un vencimiento sin probar identidad continua.</p>',
'<h2>Comprobación y legibilidad</h2><p>Los tres visores Archify pasan finalize con sus controles de validación, entrega, comprobación estricta y navegador. Esta prueba es distinta de la comprobación XSD y la revisión visual de los SVG principales. Se verifican inicio y término, alcance de todas las tareas, salidas Sí/No de cada compuerta, referencias válidas, pertenencia a carriles y contenido de cada subproceso. La validación de esquema no certifica por sí sola la semántica ni la operación en terreno.</p>',
'<p>Se prepararon tres páginas Word carta horizontal con las figuras a 24 cm, sin alterar su proporción: las actividades de 22 unidades equivalen aproximadamente a 8,31 pt y los textos auxiliares de 20 a 7,56 pt. Se revisa su conversión a PDF y sus páginas rasterizadas. Para el informe, usar una página horizontal por figura; insertar a ancho de texto de una página vertical reduce demasiado la tipografía. Los detalles [+] se consultan en el visor o se insertan aparte.</p>',
'<h2>Evidencia del repositorio y del informe</h2><table><tr><th>Fuente inspeccionada</th><th>Qué sustenta</th></tr>']
for path,claim in sources:body.append('<tr><td>'+escape(path)+'</td><td>'+escape(claim)+'</td></tr>')
body+=['</table><p>Se compararon de nuevo los bytes actuales con los 122 archivos del snapshot documental anterior y con el informe de origen. La revisión es estática: no ejecuta ParkVision, no conecta cámaras ni PostgreSQL y no mide tiempos o precisión. La identidad del snapshot es distinta del HEAD del repositorio; los recibos Archify usan ese snapshot verificable en modo local-only.</p>',
'<h2>Diferencias pendientes entre informe y código</h2><ul><li>El informe trata parte de la revisión humana como futura; la copia actual ya permite confirmar o descartar avisos y registrar la decisión en AuditEvent.</li><li>La prueba de disponibilidad previa al inicio es un procedimiento operativo apoyado en probe; el endpoint start no la impone como precondición.</li><li>El aviso puede vencer durante un hueco de observación; debe mantenerse la advertencia de continuidad incierta y evitar atribuir identidad o salida al reconocimiento.</li><li>El soporte con responsable, registro de intervención, verificación y cierre sigue siendo un procedimiento propuesto. No se ha implementado un módulo de tickets, SLA, supervisión 24/7 ni notificaciones externas.</li><li>Cuatro cámaras IP simultáneas, RTSP/ONVIF y el servidor dedicado de producción siguen pendientes. El código actual limita LiveCamera a una cámara Android MJPEG.</li><li>La carga efectiva de YOLO26s, la recuperación real y la aceptación por personal del recinto requieren ensayos; esta entrega no los sustituye.</li></ul>',
'<h2>Conservación y alcance</h2><p>Los originales del informe permanecen en originales/. Las versiones inmediatamente anteriores de los tres SVG, PNG, HTML, JSON y BPMN, además del Word/PDF anteriores, se conservan en revision_bpmn_20261120/anteriores/. Las figuras 4–9 y el código funcional no se modifican. Las láminas Word/PDF de la primera entrega siguen disponibles como versiones anteriores; para estas tres figuras deben utilizarse los nuevos archivos figuras_01_03_corregidas.</p>',
'<p><a href="https://www.omg.org/spec/BPMN/2.0.2/">OMG BPMN 2.0.2</a>: referencia de notación y esquemas ya conservados en evidencia/xsd. No se consultaron servicios externos para deducir hechos del proyecto.</p>']
css='body{font:17px/1.55 Segoe UI,Arial;color:#25364a;max-width:1300px;margin:36px auto;padding:0 24px}h1{font-size:30px}h2{font-size:24px;margin-top:32px}table{border-collapse:collapse;width:100%;font-size:15px}td,th{border:1px solid #d2dce4;padding:13px;text-align:left;vertical-align:top}th{background:#edf3f7}a{color:#1b6075}li{margin:9px 0}'
(REV/'revision.html').write_text('<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Corrección BPMN ParkVision</title><style>'+css+'</style>'+''.join(body)+'</html>',encoding='utf-8')
# The earlier review remains historical; identify the current replacement clearly.
report=OUT/'entrega_revision.html';html=report.read_text(encoding='utf-8')
banner='<p id="correccion-bpmn-123"><strong>Actualización de figuras 1–3:</strong> <a href="revision_bpmn_20261120/revision.html">corrección formal BPMN y comprobaciones vigentes</a>. El formato compacto y los recibos anteriores descritos aquí no son la validación de las figuras 1–3 actuales.</p>'
if 'id="correccion-bpmn-123"' not in html:html=html.replace('<h1>',banner+'<h1>',1)
report.write_text(html,encoding='utf-8')
index=OUT/'indice.html';html=index.read_text(encoding='utf-8')
html=html.replace('Láminas tamaño carta','Láminas de la entrega anterior').replace('Láminas Word','Word de la entrega anterior')
index.write_text(html,encoding='utf-8')
print(json.dumps({'Word':'figuras_01_03_corregidas.docx','review':str(REV/'revision.html'),'image_width_cm':24,'activity_text_pt':22*24/2.54*72/1800},ensure_ascii=False))
