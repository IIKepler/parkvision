from pathlib import Path
import hashlib
import json
import xml.etree.ElementTree as ET
from playwright.sync_api import sync_playwright, expect

folder = Path(__file__).resolve().parent
previous = folder.parent/'architecture-parkvision-iconos-20261102-182711'
source = json.loads((previous/'candidate.json').read_text(encoding='utf-8'))
svg = ET.parse(folder/'parkvision-arquitectura.svg').getroot()
groups = list(svg.iter('{http://www.w3.org/2000/svg}g'))
assert {n.get('id') for n in groups if n.get('class') == 'node'} == {n['id'] for n in source['components']}
assert {(n.get('data-from'),n.get('data-to')) for n in groups if n.get('data-from')} == {(n['from'], n['to']) for n in source['connections']}
errors = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome', headless=True)
    page = browser.new_page(viewport={'width':1440,'height':1100}, device_scale_factor=1)
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.goto((folder/'parkvision-arquitectura.html').as_uri())
    assert page.locator('svg .node').count() == 7
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.screenshot(path=folder/'vista-previa.png', full_page=True)
    page.locator('#worker').click()
    expect(page.locator('#detail')).to_contain_text('PyTorch')
    page.locator('#postgres').focus()
    page.keyboard.press('Enter')
    expect(page.locator('#detail')).to_contain_text('PostgreSQL')
    page.locator('#in').click()
    assert page.locator('#sheet').evaluate('(e)=>e.getBoundingClientRect().width') > 1392
    page.locator('#fit').click()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.set_viewport_size({'width':390,'height':844})
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    export = browser.new_page(viewport={'width':1600,'height':1140}, device_scale_factor=2)
    export.goto((folder/'parkvision-arquitectura.html').as_uri())
    export.locator('main svg').screenshot(path=folder/'parkvision-arquitectura.png', timeout=15000)
    browser.close()
assert not errors, errors
receipt = {'status':'pass','source':'Archify candidate from previous version','checks':{'components':7,'relationships':8,'keyboard_details':'pass','zoom_fit':'pass','desktop_mobile_containment':'pass','javascript_errors':errors,'png_export':'pass'},'artifacts':{name:hashlib.sha256((folder/name).read_bytes()).hexdigest() for name in ['parkvision-arquitectura.html','parkvision-arquitectura.svg','parkvision-arquitectura.png']},'note':'Custom SVG presentation; this is browser verification, not a new Archify finalize receipt.'}
(folder/'verificacion.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(receipt,ensure_ascii=False))
