import json
from pathlib import Path
root=Path(__file__).resolve().parent
def load(s):
    p=root/s/'candidate.json'
    return p,json.loads(p.read_text(encoding='utf-8'))
def save(p,d):
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
for slug in ['10-secuencia-yolo','11-secuencia-avisos','12-secuencia-reportes']:
    p,d=load(slug)
    for m in list(d['messages']):
        if m['from']==m['to']:
            i=d['messages'].index(m)
            d['messages'][i-1]['note']=m['label']
            d['messages'].remove(m)
    save(p,d)
p,d=load('13-estados-analisis')
t=next(t for t in d['transitions'] if t['id']=='queued-cancelled')
t.update(route='left-channel',channelX=12,fromSide='left',toSide='left')
save(p,d)
for slug in ['15-flujo-datos','16-entrenamiento']:
    p,d=load(slug)
    d['meta']['viewBox']=[1080,520]
    for n in d['nodes']:
        n['width']=140
    if slug=='15-flujo-datos':
        for n in d['nodes']:
            if n['id'] in ['evaluate','alerts']:
                n['row']=1
            if n['id']=='overlay':
                n['row']=0
        for f in d['flows']:
            if f['id']=='mp4-infer':
                f.update(fromSide='right',toSide='left',route='straight')
            if f['id']=='weights-infer':
                f.update(fromSide='right',toSide='bottom')
            if f['id']=='alerts-overlay':
                f.update(fromSide='top',toSide='bottom',labelDx=-65)
    else:
        for f in d['flows']:
            if f['id'] in ['dataset-inspect','run-results']:
                f['labelDy']=-28
    save(p,d)
