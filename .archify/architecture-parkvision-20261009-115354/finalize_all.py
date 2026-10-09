import concurrent.futures
import json
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding='utf-8')

OUT=Path(__file__).resolve().parent
ROOT=OUT.parent.parent
CLI='C:/Users/keple/.agents/skills/archify/bin/archify.mjs'
catalog=json.loads((OUT/'catalog.json').read_text(encoding='utf-8'))
targets=set(sys.argv[1:])
def run(item):
    slug=item['slug']
    folder=OUT/slug
    args=['node',CLI,'finalize',item['type'],str(folder/'candidate.json'),str(folder/(slug+'.html')),
          '--repo-root',str(OUT/'evidence-repo'),'--quality','showcase','--json']
    if (folder/(slug+'.browser-check.json')).exists():
        n=1
        while (folder/f'review-{n}').exists():
            n+=1
        args+=['--out-dir',str(folder/f'review-{n}')]
    p=subprocess.run(args,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    (folder/'last-command.log').write_text(p.stdout+'\n'+p.stderr,encoding='utf-8')
    try:
        r=json.loads(p.stdout)
        result={'slug':slug,'exit':p.returncode,'status':r.get('status'),'gates':r.get('gates'),
                'diagnostics':r.get('diagnostics'), 'recommendations':{k:v for k,v in r.items() if k.endswith('Recommendation')}}
    except Exception:
        result={'slug':slug,'exit':p.returncode,'output':(p.stdout+p.stderr)[-3000:]}
    print(json.dumps(result,ensure_ascii=False),flush=True)
    return result
items=[i for i in catalog if not targets or i['slug'] in targets]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    results=list(pool.map(run,items))
(OUT/'last-batch-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
sys.exit(any(r['exit'] for r in results))
