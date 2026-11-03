document.querySelectorAll('[data-zone-editor], [data-zone-preview]').forEach((root) => {
  const video = root.querySelector('video'), canvas = root.querySelector('canvas');
  const ctx = canvas.getContext('2d'), stage = video.parentElement;
  const editing = root.hasAttribute('data-zone-editor');
  const fields = editing ? ['x','y','width','height'].map(key => root.querySelector('#id_' + key)) : [];
  const bounds = () => editing ? fields.map(input => Number(input.value)) : JSON.parse(document.getElementById('zone-bounds').textContent);
  const verticesInput = editing ? root.querySelector('#id_vertices') : null;
  let points = [], closed = false, drag = null;
  try {
    const value = JSON.parse(editing ? verticesInput.value || 'null' : document.getElementById('zone-vertices')?.textContent || 'null');
    if (Array.isArray(value) && value.length <= 20 && value.every(p => Array.isArray(p) && p.length === 2 && p.every(v => Number.isFinite(v) && v >= 0 && v <= 100))) {
      points = value; closed = points.length >= 3;
    }
  } catch (_) { /* Invalid submitted JSON is reported by the server. */ }
  const polygonMode = () => editing ? root.querySelector('[name="shape"]:checked')?.value === 'polygon' : points.length >= 3;
  const geometry = () => {
    const w = stage.clientWidth, h = stage.clientHeight;
    const fit = Math.min(w / (video.videoWidth || 16), h / (video.videoHeight || 9));
    const mw = (video.videoWidth || 16) * fit, mh = (video.videoHeight || 9) * fit;
    return {w,h,mw,mh,left:(w-mw)/2,top:(h-mh)/2};
  };
  const draw = () => {
    const g = geometry(), ratio = devicePixelRatio || 1;
    canvas.width = g.w * ratio; canvas.height = g.h * ratio;
    ctx.setTransform(ratio,0,0,ratio,0,0);
    ctx.fillStyle = '#38d4ab30'; ctx.strokeStyle = '#70f0c5'; ctx.lineWidth = 3;
    canvas.dataset.shape = polygonMode() ? 'polygon' : 'rectangle';
    canvas.dataset.pointCount = polygonMode() ? points.length : 4;
    if (polygonMode()) {
      ctx.beginPath();
      points.forEach(([x,y], i) => {
        const px = g.left+x*g.mw/100, py = g.top+y*g.mh/100;
        if (i) ctx.lineTo(px,py); else ctx.moveTo(px,py);
      });
      if (closed) { ctx.closePath(); ctx.fill(); }
      ctx.stroke();
      if (editing) points.forEach(([x,y], i) => {
        const px = g.left+x*g.mw/100, py = g.top+y*g.mh/100;
        ctx.beginPath(); ctx.arc(px,py,9,0,Math.PI*2);
        ctx.fillStyle = '#112b22'; ctx.fill(); ctx.stroke();
        ctx.fillStyle = '#fff'; ctx.font = 'bold 14px Arial'; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
        ctx.fillText(String(i+1),px,py);
      });
    } else {
      const [x,y,w,h] = bounds();
      ctx.fillRect(g.left+x*g.mw/100,g.top+y*g.mh/100,w*g.mw/100,h*g.mh/100);
      ctx.strokeRect(g.left+x*g.mw/100,g.top+y*g.mh/100,w*g.mw/100,h*g.mh/100);
    }
  };
  new ResizeObserver(draw).observe(stage);
  video.addEventListener('loadedmetadata', () => {
    draw();
    if (!editing) video.currentTime = Number(root.dataset.start);
    else root.querySelector('[data-zone-seek]').max = video.duration || 1;
  });
  if (!editing) return;
  const tools = root.querySelector('[data-polygon-tools]');
  const error = root.querySelector('[data-polygon-error]');
  const close = root.querySelector('[data-polygon-close]');
  const undo = root.querySelector('[data-polygon-undo]');
  const reset = root.querySelector('[data-polygon-reset]');
  const pointList = root.querySelector('[data-point-list]');
  const add = root.querySelector('[data-point-add]');
  const fresh = [root.querySelector('#new-point-x'), root.querySelector('#new-point-y')];
  const showError = message => { error.textContent = message; error.hidden = false; };
  const round = value => Math.round(value * 10) / 10;
  const sync = () => {
    const polygon = polygonMode();
    verticesInput.value = JSON.stringify(polygon ? points : null);
    tools.hidden = !polygon;
    root.querySelectorAll('[data-rectangle-field]').forEach(wrapper => { wrapper.hidden = polygon; });
    fields.forEach(input => { input.required = !polygon; });
    if (polygon && points.length) {
      const xs = points.map(p => p[0]), ys = points.map(p => p[1]);
      [Math.min(...xs), Math.min(...ys), Math.max(...xs)-Math.min(...xs), Math.max(...ys)-Math.min(...ys)]
        .forEach((value,i) => { fields[i].value = round(value); });
    }
    close.disabled = closed || points.length < 3;
    undo.disabled = closed || points.length === 0;
    reset.disabled = points.length === 0;
    add.disabled = !polygon || points.length >= 20;
    fresh.forEach(input => { input.disabled = !polygon; });
    root.querySelector('[data-polygon-status]').textContent = `${closed ? 'Contorno cerrado' : 'Trazado abierto'} · ${points.length}/20 puntos`;
    draw();
  };
  const renderPoints = () => {
    pointList.replaceChildren();
    points.forEach((point,i) => {
      const row = root.querySelector('[data-point-template]').content.firstElementChild.cloneNode(true);
      row.querySelector('[data-point-number]').textContent = i+1;
      ['x','y'].forEach((axis,j) => {
        const input = row.querySelector(`[data-point-${axis}]`);
        input.value = point[j];
        input.setAttribute('aria-label', `Punto ${i+1}, ${axis.toUpperCase()} (%)`);
        input.required = true;
        input.addEventListener('input', () => {
          if (!input.checkValidity()) return;
          points[i][j] = input.valueAsNumber;
          error.hidden = true; sync();
        });
      });
      const remove = row.querySelector('[data-point-remove]');
      remove.title = `Eliminar punto ${i+1}`; remove.setAttribute('aria-label', remove.title);
      remove.addEventListener('click', () => {
        points.splice(i,1); if (points.length < 3) closed = false;
        error.hidden = true; renderPoints(); sync();
        (pointList.children[Math.min(i,points.length-1)]?.querySelector('input') || fresh[0]).focus();
      });
      pointList.append(row);
    });
  };
  const closePolygon = () => {
    if (points.length < 3) return;
    closed = true; error.hidden = true; sync();
  };
  close.addEventListener('click', closePolygon);
  undo.addEventListener('click', () => { points.pop(); error.hidden = true; renderPoints(); sync(); });
  reset.addEventListener('click', () => { points = []; closed = false; error.hidden = true; renderPoints(); sync(); });
  add.addEventListener('click', () => {
    if (fresh.some(input => input.value === '' || !input.reportValidity())) return;
    if (points.length >= 20) return;
    points.push(fresh.map(input => input.valueAsNumber)); closed = false;
    error.hidden = true; renderPoints(); sync();
  });
  root.querySelectorAll('[name="shape"]').forEach(input => input.addEventListener('change', () => {
    drag = null; error.hidden = true;
    if (!polygonMode()) fields.forEach((field,i) => { if (!Number.isFinite(Number(field.value)) || (i > 1 && Number(field.value) < 1)) field.value = i > 1 ? 30 : 10; });
    renderPoints(); sync();
    pointList.querySelectorAll('input').forEach(field => { field.disabled = !polygonMode(); });
  }));
  root.addEventListener('submit', event => {
    if (polygonMode() && (!closed || points.length < 3)) {
      event.preventDefault(); showError('La figura debe estar cerrada y tener al menos 3 puntos.');
      error.tabIndex = -1; error.focus();
    }
  });
  const rule = root.querySelector('#id_rule');
  const threshold = root.querySelector('#id_threshold_seconds');
  let presenceThreshold = threshold.value;
  const syncRule = () => {
    const fixed = {restricted_person: '5', restricted_vehicle: '30'}[rule.value];
    if (fixed) {
      if (!threshold.readOnly) presenceThreshold = threshold.value;
      threshold.value = fixed;
    } else if (threshold.readOnly) {
      threshold.value = presenceThreshold;
    }
    threshold.readOnly = Boolean(fixed);
  };
  rule.addEventListener('change', syncRule);
  syncRule();
  fields.forEach(input => input.addEventListener('input', draw));
  const source = root.querySelector('#id_source');
  source.addEventListener('change', () => {
    if (!source.value) return;
    points = []; closed = false; drag = null;
    [10,10,30,30].forEach((value,i) => { fields[i].value = value; });
    error.hidden = true; renderPoints(); sync();
    video.src = '/camaras/' + encodeURIComponent(source.value) + '/video/';
    root.querySelector('[data-zone-video-error]').hidden = true;
  });
  if (!source.value && source.options.length > 1) source.value = source.options[1].value;
  video.addEventListener('error', () => { root.querySelector('[data-zone-video-error]').hidden = false; });
  const play = root.querySelector('[data-zone-play]');
  play.addEventListener('click', () => {
    if (video.paused) video.play().catch(() => { root.querySelector('[data-zone-video-error]').hidden = false; });
    else video.pause();
  });
  video.addEventListener('play', () => { play.textContent = 'Ⅱ'; });
  video.addEventListener('pause', () => { play.textContent = '▶'; });
  const seek = root.querySelector('[data-zone-seek]');
  video.addEventListener('timeupdate', () => {
    seek.value = video.currentTime;
    root.querySelector('[data-zone-time]').textContent = video.currentTime.toFixed(1) + ' s';
  });
  seek.addEventListener('input', () => { video.pause(); video.currentTime = Number(seek.value); });
  const point = (event, clamp = false) => {
    const rect = canvas.getBoundingClientRect(), g = geometry();
    const x = (event.clientX-rect.left-g.left)/g.mw*100, y = (event.clientY-rect.top-g.top)/g.mh*100;
    if (!clamp && (x < 0 || x > 100 || y < 0 || y > 100)) return null;
    return [round(Math.max(0,Math.min(100,x))),round(Math.max(0,Math.min(100,y)))];
  };
  canvas.addEventListener('pointerdown', event => {
    if (event.button !== 0 || !event.isPrimary || video.readyState < 2) return;
    const position = point(event);
    if (!position) return;
    video.pause(); error.hidden = true;
    if (polygonMode()) {
      const g = geometry();
      const near = points.findIndex(p => Math.hypot((p[0]-position[0])*g.mw/100,(p[1]-position[1])*g.mh/100) <= 20);
      if (!closed && near === 0 && points.length >= 3) { closePolygon(); return; }
      if (near >= 0) drag = {id:event.pointerId,index:near,original:[...points[near]]};
      else if (!closed && points.length < 20) { points.push(position); renderPoints(); sync(); return; }
      else return;
    } else drag = {id:event.pointerId,origin:position,original:bounds()};
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener('pointermove', event => {
    if (!drag || drag.id !== event.pointerId) return;
    const end = point(event,true);
    if (polygonMode()) {
      points[drag.index] = end;
      const row = pointList.children[drag.index];
      if (row) { row.querySelector('[data-point-x]').value = end[0]; row.querySelector('[data-point-y]').value = end[1]; }
    } else {
      const origin = drag.origin;
      const values = [Math.min(origin[0],end[0]),Math.min(origin[1],end[1]),Math.abs(end[0]-origin[0]),Math.abs(end[1]-origin[1])];
      fields.forEach((input,index) => { input.value = round(values[index]); });
    }
    sync();
  });
  canvas.addEventListener('pointercancel', event => {
    if (!drag || drag.id !== event.pointerId) return;
    if (polygonMode()) points[drag.index] = drag.original;
    else fields.forEach((input,i) => { input.value = drag.original[i]; });
    drag = null; renderPoints(); sync();
  });
  canvas.addEventListener('pointerup', () => { drag = null; });
  canvas.addEventListener('lostpointercapture', () => { drag = null; });
  renderPoints(); sync();
});
document.querySelectorAll('[data-zone-row]').forEach(row => {
  let timer;
  const refresh = async () => {
    if (!document.hidden) {
      try {
        const response = await fetch(row.dataset.statusUrl, {cache:'no-store'});
        if (!response.ok) throw new Error();
        const data = await response.json();
        row.querySelector('[data-zone-label]').textContent = data.label;
        row.querySelector('[data-zone-detail]').textContent = data.detail;
      } catch (_) { row.querySelector('[data-zone-detail]').textContent = 'Estado no disponible'; }
    }
    timer = setTimeout(refresh,5000);
  };
  timer = setTimeout(refresh,2000);
  window.addEventListener('pagehide', () => clearTimeout(timer));
});

// Selection only applies to the currently displayed page; no hidden cross-page state.
(() => {
  const form = document.getElementById('zone-bulk-form');
  if (!form) return;
  const boxes = [...document.querySelectorAll('[data-zone-select]')];
  const all = form.querySelector('[data-zone-select-all]');
  const clear = form.querySelector('[data-zone-selection-clear]');
  const submit = form.querySelector('[data-zone-selection-submit]');
  const update = () => {
    const count = boxes.filter(box => box.checked).length;
    form.querySelector('[data-zone-selection-count]').textContent = count ? `${count} zona${count === 1 ? '' : 's'} seleccionada${count === 1 ? '' : 's'}` : 'Ninguna zona seleccionada';
    submit.disabled = !count;
    submit.textContent = count ? `Eliminar ${count} seleccionada${count === 1 ? '' : 's'}` : 'Eliminar seleccionadas';
    clear.hidden = !count;
    all.checked = !!count && count === boxes.length;
    all.indeterminate = count > 0 && count < boxes.length;
    boxes.forEach(box => box.closest('[data-zone-row]').classList.toggle('zone-selected', box.checked));
  };
  boxes.forEach(box => box.addEventListener('change', update));
  all.addEventListener('change', () => { boxes.forEach(box => { box.checked = all.checked; }); update(); });
  clear.addEventListener('click', () => { boxes.forEach(box => { box.checked = false; }); update(); });
  window.addEventListener('pageshow', update);
  update();
})();
