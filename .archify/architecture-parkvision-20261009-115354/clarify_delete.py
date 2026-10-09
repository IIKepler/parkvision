import json
from pathlib import Path
p=Path(__file__).resolve().parent/'07-eliminar-camara'/'candidate.json'
d=json.loads(p.read_text(encoding='utf-8'))
next(n for n in d['nodes'] if n['id']=='source')['sublabel']='Análisis y cajas; auditar'
p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
