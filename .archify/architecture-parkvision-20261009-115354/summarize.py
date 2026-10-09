import json
import sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
root=Path(__file__).resolve().parent
for item in json.loads((root/'catalog.json').read_text(encoding='utf-8')):
    s=item['slug']
    p=root/s/(s+'.finalize-summary.json')
    if p.exists():
        d=json.loads(p.read_text(encoding='utf-8'))
        print(json.dumps({'slug':s,'status':d.get('status'),'gates':d.get('gates'),'diagnostics':d.get('diagnostics'),'recommendations':{k:v for k,v in d.items() if k.endswith('Recommendation')}},ensure_ascii=False))
    else:
        print(json.dumps({'slug':s,'status':'missing'}))
