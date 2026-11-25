from pathlib import Path
import importlib.util,json,os,tempfile,sys
from pypdf import PdfReader
import pypdfium2
OUT=Path(__file__).resolve().parents[1];REV=OUT/'revision_bpmn_20261120'
deps=Path(sys.executable).parent.parent
poppler=deps/'native/poppler/Library/bin';os.environ['PATH']=str(poppler)+os.pathsep+os.environ['PATH']
temp=REV/'word_tmp';temp.mkdir(exist_ok=True);tempfile.tempdir=str(temp)
skill=Path('C:/Users/keple/.codex/plugins/cache/openai-primary-runtime/documents/26.1119.11507/skills/documents/render_docx.py')
spec=importlib.util.spec_from_file_location('docx_renderer',skill);renderer=importlib.util.module_from_spec(spec);spec.loader.exec_module(renderer)
pdf=OUT/'figuras_01_03_corregidas.pdf'
renderer.convert_to_pdf=lambda *args,**kwargs:(str(pdf),'Native Word export')
renderer.rasterize(str(OUT/'figuras_01_03_corregidas.docx'),str(REV/'word_paginas'),150,False,False)
reader=PdfReader(pdf);info=[{'page':i+1,'width':float(p.mediabox.width),'height':float(p.mediabox.height),'caption':p.extract_text()} for i,p in enumerate(reader.pages)]
other=REV/'word_pdfium';other.mkdir(exist_ok=True);doc=pypdfium2.PdfDocument(pdf)
for i in range(len(doc)):doc[i].render(scale=2).to_pil().save(other/f'page-{i+1}.png')
doc.close();(REV/'word_paginas.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
assert len(info)==3 and all(p['width']==792 and p['height']==612 for p in info),info
print(json.dumps({'pages':len(info),'Letter_landscape':True,'renderers':['Word','Poppler','PDFium']}))
