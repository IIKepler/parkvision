"""Render y comprobación en Edge de SVG locales, sin iniciar ParkVision."""
from pathlib import Path
import json
from playwright.sync_api import sync_playwright
from PIL import Image, ImageOps, ImageDraw, ImageFont
OUT=Path(__file__).resolve().parents[1]
CHECK=OUT/'evidencia';CHECK.mkdir(exist_ok=True)
result=[]
with sync_playwright() as p:
    browser=p.chromium.launch(channel='msedge',headless=True)
    page=browser.new_page(viewport={'width':1440,'height':1100},device_scale_factor=35/12)
    for svg in sorted(OUT.glob('figura_*.svg')):
        page.goto(svg.as_uri());page.evaluate('document.fonts.ready');page.wait_for_timeout(80)
        svg_node=page.locator('svg');svg_node.screenshot(path=str(svg.with_suffix('.png')),animations='disabled')
        check=page.evaluate('''() => {
          const svg=document.querySelector('svg'), v=svg.viewBox.baseVal;
          const texts=[...svg.querySelectorAll('text')].map((t,i)=>{let r=t.getBoundingClientRect();return {i,text:t.textContent,x:r.x,y:r.y,w:r.width,h:r.height}});
          const outside=texts.filter(t=>t.x < -1 || t.y < -1 || t.x+t.w > v.width+1 || t.y+t.h > v.height+1);
          const overlaps=[];
          for(let i=0;i<texts.length;i++)for(let j=i+1;j<texts.length;j++){
            let a=texts[i],b=texts[j], dx=Math.min(a.x+a.w,b.x+b.w)-Math.max(a.x,b.x),dy=Math.min(a.y+a.h,b.y+b.h)-Math.max(a.y,b.y);
            if(dx>2 && dy>2)overlaps.push({a:a.text,b:b.text,dx,dy});
          }
          const outsideBoxes=[];
          for(const group of svg.querySelectorAll('g[data-node]')){
            const box=group.querySelector(':scope > rect');if(!box)continue;
            const r=box.getBoundingClientRect();
            for(const t of group.querySelectorAll('text')){
              const b=t.getBoundingClientRect();
              if(b.x<r.x-1||b.y<r.y-1||b.right>r.right+1||b.bottom>r.bottom+1)outsideBoxes.push({node:group.dataset.node,text:t.textContent});
            }
          }
          return {viewBox:{width:v.width,height:v.height},texts:texts.length,outside,overlaps,outsideBoxes,minFont:Math.min(...[...svg.querySelectorAll('text')].map(t=>parseFloat(t.getAttribute('font-size'))))};
        }''')
        check['figure']=svg.stem;result.append(check)
        print(json.dumps({'figure':svg.stem,'outside':len(check['outside']),'overlaps':len(check['overlaps']),'outsideBoxes':check['outsideBoxes']},ensure_ascii=False),flush=True)
    preview=browser.new_page(viewport={'width':720,'height':700},device_scale_factor=1)
    preview.goto((OUT/'figura_02_bpmn_permanencia.html').as_uri())
    preview.evaluate('document.fonts.ready')
    preview.locator('main>svg').screenshot(path=str(CHECK/'previa_permanencia.png'))
    browser.close()
(CHECK/'verificacion_visual_geometria.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
sheet=Image.new('RGB',(1800,1410),'white');draw=ImageDraw.Draw(sheet)
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',22)
for i,p in enumerate(sorted(OUT.glob('figura_*.png'))):
    thumb=ImageOps.contain(Image.open(p).convert('RGB'),(580,420));x=(i%3)*600+(600-thumb.width)//2;y=(i//3)*470+42
    sheet.paste(thumb,(x,y));draw.text(((i%3)*600+18,(i//3)*470+10),'Figura '+str(i+1),font=font,fill='#263f50')
sheet.save(CHECK/'figuras_contacto.png')
