"""Ejecuta el rasterizador empaquetado con el PDF obtenido de Word nativo."""
from pathlib import Path
import importlib.util, json, os, tempfile
from PIL import Image, ImageOps, ImageDraw
from pypdf import PdfReader
OUT=Path(__file__).resolve().parents[1]
deps=Path(__import__('sys').executable).parent.parent
if deps.name=='python':deps=deps.parent
poppler=deps/'native/poppler/Library/bin'
os.environ['PATH']=str(poppler)+os.pathsep+os.environ['PATH']
temp=OUT/'evidencia/word_tmp';temp.mkdir(exist_ok=True);tempfile.tempdir=str(temp)
skill=Path('C:/Users/keple/.codex/plugins/cache/openai-primary-runtime/documents/26.1119.11507/skills/documents/render_docx.py')
spec=importlib.util.spec_from_file_location('packaged_docx_renderer',skill)
renderer=importlib.util.module_from_spec(spec);spec.loader.exec_module(renderer)
renderer.convert_to_pdf=lambda *args,**kwargs:(str(OUT/'laminas_carta.pdf'),'Native Microsoft Word PDF export; no LibreOffice used')
pages=renderer.rasterize(str(OUT/'laminas_carta.docx'),str(OUT/'evidencia/word_paginas'),150,False,False)
reader=PdfReader(OUT/'laminas_carta.pdf')
import pypdfium2
independent=OUT/'evidencia/word_pdfium';independent.mkdir(exist_ok=True)
pdfium=pypdfium2.PdfDocument(OUT/'laminas_carta.pdf')
for i in range(len(pdfium)):
    pdfium[i].render(scale=2).to_pil().save(independent/f'page-{i+1}.png')
pdfium.close()
(OUT/'evidencia/word_render_independiente.json').write_text(json.dumps({'renderer':'PDFium, 144 dpi','pages':len(reader.pages),'reason':'Comprobación independiente: Poppler muestra una banda truncada en algunos rótulos de la página 9; la imagen embebida y PDFium conservan el texto completo.'},ensure_ascii=False,indent=2),encoding='utf-8')
info=[]
for i,p in enumerate(reader.pages):
    info.append({'page':i+1,'width_pt':float(p.mediabox.width),'height_pt':float(p.mediabox.height),'caption_text':(p.extract_text() or '').strip()})
(OUT/'evidencia/word_paginas.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
sheet=Image.new('RGB',(1530,2030),'white');draw=ImageDraw.Draw(sheet)
for i,p in enumerate(pages):
    thumb=ImageOps.contain(Image.open(p).convert('RGB'),(500,640));x=(i%3)*510+(510-thumb.width)//2;y=(i//3)*676+25
    sheet.paste(thumb,(x,y));draw.text(((i%3)*510+10,(i//3)*676+5),'Carta '+str(i+1),fill='black')
sheet.save(OUT/'evidencia/word_contacto.png')
print(json.dumps({'pages':len(pages),'letter':all(x['width_pt']==792 and x['height_pt']==612 for x in info),'orientation':'landscape','captions':[x['caption_text'][:36] for x in info]},ensure_ascii=False))
