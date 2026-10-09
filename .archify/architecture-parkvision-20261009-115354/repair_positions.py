import json
from pathlib import Path
root=Path(__file__).resolve().parent
for slug, shift in [('03-compose',120),('04-modelo-operativo',80)]:
    path=root/slug/'candidate.json'
    data=json.loads(path.read_text(encoding='utf-8'))
    for node in data['components']:
        node['pos'][1]+=shift
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
