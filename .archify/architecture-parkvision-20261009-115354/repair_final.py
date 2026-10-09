import json
import shutil
from pathlib import Path
root=Path(__file__).resolve().parent
for slug in ['10-secuencia-yolo','12-secuencia-reportes']:
    p=root/slug/'candidate.json'
    shutil.copyfile(p,root/slug/'before-width-review.json')
    d=json.loads(p.read_text(encoding='utf-8'))
    d['meta']['column_fit']='spread'
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
p=root/'15-flujo-datos'/'candidate.json'
d=json.loads(p.read_text(encoding='utf-8'))
for f in d['flows']:
    if f['id']=='weights-infer':
        f.update(fromSide='right',toSide='bottom',via=[[207.5,385],[207.5,220],[315,220]])
    if f['id']=='frames-evaluate':
        f.update(fromSide='bottom',toSide='top',via=[[530,225],[745,225]])
    if f['id']=='frames-overlay':
        f.update(fromSide='right',toSide='left',route='straight')
    if f['id']=='infer-frames':
        f['labelDy']=-28
p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
