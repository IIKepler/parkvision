from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image, ImageOps, ImageDraw
import json
OUT=Path(__file__).resolve().parents[1];REV=OUT/'revision_bpmn_20261120'
checks=[]
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport={'width':1800,'height':1500},device_scale_factor=7/3)
    paths=[OUT/(stem+ext+'.svg') for stem in ['figura_01_bpmn_supervision','figura_02_bpmn_permanencia','figura_03_bpmn_fallas'] for ext in ['','_subprocesos']]
    for path in paths:
        page.goto(path.as_uri());page.evaluate('document.fonts.ready')
        page.locator('svg').screenshot(path=str(path.with_suffix('.png')))
        result=page.evaluate('''() => {
          const svg=document.querySelector('svg'),v=svg.viewBox.baseVal;
          const texts=[...svg.querySelectorAll('text')].map(t=>{const r=t.getBoundingClientRect();return {text:t.textContent,x:r.x,y:r.y,w:r.width,h:r.height}});
          const outside=texts.filter(t=>t.x<0||t.y<0||t.x+t.w>v.width+1||t.y+t.h>v.height+1);
          const overlaps=[];for(let i=0;i<texts.length;i++)for(let j=i+1;j<texts.length;j++){const a=texts[i],b=texts[j];if(Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x)>2&&Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y)>2)overlaps.push([a.text,b.text]);}
          const boxOverflow=[];for(const g of svg.querySelectorAll('g[data-node]')){if(!['serviceTask','userTask','manualTask','subProcess'].includes(g.dataset.kind))continue;const box=g.querySelector('rect');if(!box)continue;const r=box.getBoundingClientRect();for(const t of g.querySelectorAll('text')){const b=t.getBoundingClientRect();if(b.x<r.x-1||b.y<r.y-1||b.right>r.right+1||b.bottom>r.bottom+1)boxOverflow.push({node:g.dataset.node,text:t.textContent});}}
          return {outside,overlaps,boxOverflow,viewBox:[v.width,v.height]};
        }''')
        result['file']=path.name;checks.append(result);print(json.dumps(result,ensure_ascii=False),flush=True)
    # Screen preview of the three actual primary artifacts.
    page=browser.new_page(viewport={'width':1800,'height':1500},device_scale_factor=1)
    for i,stem in enumerate(['figura_01_bpmn_supervision','figura_02_bpmn_permanencia','figura_03_bpmn_fallas'],1):
        page.set_viewport_size({'width':1800,'height':1500});page.goto((OUT/(stem+'.html')).as_uri());page.evaluate('document.fonts.ready')
        page.locator('main>svg').screenshot(path=str(REV/f'vista_figura_{i}.png'))
    browser.close()
(REV/'geometria.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
sheet=Image.new('RGB',(1800,1450),'white');draw=ImageDraw.Draw(sheet)
for i,path in enumerate(paths[::2]):
    im=ImageOps.contain(Image.open(path.with_suffix('.png')),(880,700));x=(i%2)*900+(900-im.width)//2;y=(i//2)*725
    sheet.paste(im,(x,y))
sheet.save(REV/'contacto.png')
