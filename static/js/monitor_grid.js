(() => {
  const tiles = [...document.querySelectorAll('.monitor-tile')], totals = document.querySelector('[data-grid-totals]');
  function update() {
    const groups = new Map();
    tiles.forEach(tile => {
      const value = tile.monitorSnapshot;
      if (!value) return;
      const group = groups.get(value.origin) || {free:0, occupied:0, unknown:0};
      for (const key of ['free','occupied','unknown']) group[key] += value[key];
      groups.set(value.origin, group);
    });
    if (totals) totals.textContent = [...groups].map(([origin,c]) => `${origin === 'manual' ? 'Prueba manual' : 'Detección MP4'}: ${c.free} libres · ${c.occupied} ocupados · ${c.unknown} sin observación`).join(' | ') || 'Sin zonas observadas';
  }
  document.addEventListener('parking-snapshot', update);
  tiles.forEach(tile => {
    const button = tile.querySelector('[data-tile-expand]'), detail = tile.querySelector('.tile-detail');
    tile.querySelector('video').controls=false;
    let muted=[];
    function toggle(open) {
      tile.classList.toggle('is-expanded',open);detail.hidden=!open;tile.querySelector('video').controls=open;button.setAttribute('aria-expanded',String(open));button.textContent=open?'Cerrar detalle':'Ampliar / detalle';
      if(open){tile.setAttribute('role','dialog');tile.setAttribute('aria-modal','true');tile.setAttribute('aria-label',tile.querySelector('h2').textContent);let branch=tile;while(branch.parentElement&&branch!==document.body){for(const sibling of branch.parentElement.children){if(sibling!==branch&&sibling instanceof HTMLElement){muted.push([sibling,sibling.inert]);sibling.inert=true;}}branch=branch.parentElement;}button.focus();}
      else{tile.removeAttribute('role');tile.removeAttribute('aria-modal');tile.removeAttribute('aria-label');muted.forEach(([el,previous])=>el.inert=previous);muted=[];button.focus();}
    }
    button.addEventListener('click',()=>toggle(!tile.classList.contains('is-expanded')));
    tile.addEventListener('keydown',e=>{if(!tile.classList.contains('is-expanded'))return;if(e.key==='Escape'){e.preventDefault();toggle(false);}if(e.key==='Tab'){const controls=[...tile.querySelectorAll('button,a,input,select,summary,video')].filter(el=>!el.disabled&&el.getClientRects().length);const first=controls[0],last=controls.at(-1);if(e.shiftKey&&document.activeElement===first){e.preventDefault();last.focus();}else if(!e.shiftKey&&document.activeElement===last){e.preventDefault();first.focus();}}});
  });
  document.querySelectorAll('[data-grid-page]').forEach(link=>link.addEventListener('click',async event=>{
    event.preventDefault();
    const results = await Promise.all(tiles.map(tile=>tile.flushMonitoring?.() ?? true));
    if(results.every(Boolean)) location.assign(link.href);
  }));
})();
