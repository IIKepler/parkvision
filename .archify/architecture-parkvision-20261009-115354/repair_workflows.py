import json
from pathlib import Path
root=Path(__file__).resolve().parent
for slug, node_id, lane_id, label in [
    ('06-camaras','play','playback','Reproducción en navegador'),
    ('07-eliminar-camara','file','cleanup','Limpieza tras confirmar la transacción'),
    ('08-arranque','stop','cleanup','Cierre de procesos propios'),
    ('09-zonas-reglas','alert','results','Persistencia de resultados'),
]:
    p=root/slug/'candidate.json'
    d=json.loads(p.read_text(encoding='utf-8'))
    d['lanes'].append({'id':lane_id,'label':label})
    n=next(n for n in d['nodes'] if n['id']==node_id)
    n['lane']=lane_id
    n['col']=4
    p.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
