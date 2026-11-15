document.querySelectorAll('[data-parking-monitor]').forEach(root => {
  const video = root.querySelector('video'), canvas = root.querySelector('.parking-overlay');
  const ctx = canvas.getContext('2d'), spaces = root.querySelector('[data-parking-spaces]');
  const find = name => root.querySelector(`[data-parking-${name}]`);
  const token = root.querySelector('[name=csrfmiddlewaretoken]').value;
  const labels = {unknown:'◇ Sin observación', occupied:'■ Ocupado', free:'● Libre estimado'};
  let run = null, zones = [], busy = false, actionBusy = false, inspection = true, internalSeek = false, disposed = false;
  let lastDrawing = '', alertSignature = '', pending = Promise.resolve();
  let starting = false, allowPlay = false, reviewFallback = false;
  const setText = (element, value) => { if (element && element.textContent !== value) element.textContent = value; };
  const setFlag = (element, property, value) => { if (element && element[property] !== value) element[property] = value; };
  const time = ms => {
    const s = Math.max(0, Math.floor(ms / 1000));
    return [Math.floor(s / 3600), Math.floor(s / 60) % 60, s % 60].map(v => String(v).padStart(2, '0')).join(':');
  };
  const node = (tag, text, cls) => { const el = document.createElement(tag); el.textContent = text; if (cls) el.className = cls; return el; };
  function draw() {
    const w = video.clientWidth, h = video.clientHeight, ratio = devicePixelRatio || 1;
    const signature = JSON.stringify([w, h, ratio, video.videoWidth, video.videoHeight, inspection,
      zones.map(z => [z.id, z.name, z.vertices, run?.states[String(z.id)]?.state])]);
    if (signature === lastDrawing) return;
    lastDrawing = signature;
    const width = Math.round(w * ratio), height = Math.round(h * ratio);
    if (canvas.width !== width) canvas.width = width;
    if (canvas.height !== height) canvas.height = height;
    ctx.setTransform(ratio, 0, 0, ratio, 0, 0);
    ctx.clearRect(0, 0, w, h);
    if (!video.videoWidth) return;
    const fit = Math.min(w / video.videoWidth, h / video.videoHeight);
    const mw = fit * video.videoWidth, mh = fit * video.videoHeight;
    const x = (w - mw) / 2, y = (h - mh) / 2;
    zones.forEach(zone => {
      const state = inspection ? 'unknown' : run?.states[String(zone.id)]?.state || 'unknown';
      if (state === 'unknown') return;
      const color = {free:'#37ef9b', occupied:'#ff6669'}[state];
      const points = zone.vertices.map(([px, py]) => [x + px / 100 * mw, y + py / 100 * mh]);
      ctx.beginPath(); points.forEach(([px, py], i) => i ? ctx.lineTo(px, py) : ctx.moveTo(px, py)); ctx.closePath();
      ctx.fillStyle = {free:'#37ef9b2b', occupied:'#ff666936'}[state]; ctx.fill();
      ctx.strokeStyle = color; ctx.lineWidth = 2.5; ctx.stroke();
      const compact = root.classList.contains('monitor-tile') && !root.classList.contains('is-expanded');
      const text = compact ? `${zone.name.length>12?zone.name.slice(0,11)+'…':zone.name} ${state==='free'?'●':'■'}` : `${zone.name} · ${inspection ? 'Revisión' : labels[state]}`;
      ctx.font = 'bold 13px Segoe UI';
      const tw = Math.min(w, ctx.measureText(text).width + 12);
      const tx = Math.min(w - tw, Math.max(0, points[0][0])), ty = Math.max(0, points[0][1] - 24);
      ctx.fillStyle = '#102035'; ctx.fillRect(tx, ty, tw, 24); ctx.fillStyle = color; ctx.fillText(text, tx + 6, ty + 17, tw - 10);
    });
  }
  function render() {
    setText(find('origin'), run ? `${run.mode === 'manual' ? 'PRUEBA MANUAL' : 'Detección MP4'} · Sesión #${run.id}` : 'MP4 · Sin sesión');
    setText(find('clock'), time(run?.clock_ms || 0));
    setText(find('position'), `Video en ${time(video.currentTime * 1000)}`);
    setText(find('description'), run ? (run.mode === 'manual' ? `Prueba manual · velocidad ×${run.speed}.` : 'Monitoreo automático: usa el análisis guardado del video.') : 'Actívalo para revisar espacios y controlar tiempos de visita.');
    setText(find('play'), video.paused ? '▶ Reproducir' : 'Ⅱ Pausar');
    setFlag(find('play'), 'disabled', actionBusy);
    setText(find('resume'), !run ? 'Iniciar monitoreo' : inspection ? 'Continuar monitoreo guardado' : video.paused ? 'Continuar monitoreo' : 'Monitoreo en curso');
    setFlag(find('resume'), 'disabled', actionBusy);
    setFlag(find('create'), 'disabled', actionBusy);
    setFlag(root.querySelector('[data-video-loop]'), 'disabled', run?.mode !== 'manual');
    setText(find('notice'), !run ? 'Puedes reproducir el video. El control de visitas todavía no está activo.' : inspection ? 'Estás revisando la grabación. El tiempo monitoreado está detenido. Continuar monitoreo vuelve al punto guardado.' : (video.paused ? 'En pausa. El tiempo monitoreado está detenido.' : 'Monitoreo activo. El tiempo avanza con el video.'));
    const unknown = zones.filter(z => inspection || !run || run.states[String(z.id)]?.state === 'unknown').length;
    setText(find('observation'), unknown ? `${unknown} espacio${unknown === 1 ? '' : 's'} sin evaluar: sin contorno. Consulta la lista.` : 'Espacios evaluados: contornos verdes o rojos.');
    const existing = new Map([...spaces.children].filter(el => el.dataset.zone).map(el => [Number(el.dataset.zone), el]));
    if (zones.length) spaces.querySelector('[data-empty]')?.remove();
    zones.forEach(zone => {
      let card = existing.get(zone.id);
      if (!card) {
        card = node('article', '', 'parking-space'); card.dataset.zone = zone.id;
        card.append(node('h3', zone.name), node('p', '', 'space-state'), node('p', '', 'space-kind'), node('strong', '', 'space-timer'));
        const controls = node('div', '', 'space-actions');
        [['occupied','Simular entrada'], ['free','Simular salida'], ['unknown','Sin observación']].forEach(([state, label]) => {
          const b = node('button', label, 'secondary'); b.type = 'button';
          b.addEventListener('click', () => command({action:'occupancy', zone:zone.id, state})); controls.append(b);
        }); card.append(controls); spaces.append(card);
      }
      existing.delete(zone.id);
      const value = run?.states[String(zone.id)] || {state:'unknown', started:null};
      if (card.dataset.state !== value.state) card.dataset.state = value.state;
      setText(card.querySelector('.space-state'), labels[value.state]);
      setText(card.querySelector('.space-kind'), zone.visitor ? `Visitas · límite ${time(zone.limit * 1000)}` : 'Sin clasificación de visitas');
      const elapsed = value.started === null ? null : (run.clock_ms - value.started);
      setText(card.querySelector('.space-timer'), elapsed === null ? 'Sin permanencia activa' : `${zone.visitor && elapsed >= zone.limit * 1000 ? '⚠ Plazo alcanzado · ' : ''}Tiempo ${time(elapsed)}${value.state === 'unknown' ? ' · requiere revisión' : ''}`);
      setFlag(card.querySelector('.space-actions'), 'hidden', run?.mode !== 'manual');
      card.querySelectorAll('button').forEach(b => setFlag(b, 'disabled', actionBusy));
    });
    existing.forEach(el => el.remove());
    if (!zones.length && !spaces.querySelector('[data-empty]')) {
      const empty = node('p', 'Esta cámara no tiene espacios configurados. Usa Zonas para dibujarlos; no todas las vistas muestran estacionamientos.'); empty.dataset.empty = ''; spaces.append(empty);
    }
    const activeAlerts = (run?.alerts || []).filter(a => !a.acknowledged);
    const nextAlertSignature = JSON.stringify(activeAlerts);
    if (nextAlertSignature !== alertSignature) {
      alertSignature = nextAlertSignature;
      const alerts = find('alerts'); alerts.replaceChildren();
      activeAlerts.forEach(a => {
      const box = node('div', '', 'message warning'); box.append(node('strong', `⚠ ${a.zone}: plazo de visita alcanzado. `));
      const link = node('a', 'Revisar y reconocer alerta'); link.href = `/alertas/estacionamientos/${a.id}/evidencia/`; box.append(link); alerts.append(box);
      });
    }
    const count = {free:0, occupied:0, unknown:0, origin:run?.mode === 'manual' ? 'manual' : 'mp4'};
    zones.forEach(z => { const state = inspection ? 'unknown' : run?.states[String(z.id)]?.state || 'unknown'; count[state]++; });
    root.monitorSnapshot = count;
    setText(root.querySelector('[data-tile-summary]'), `${count.free} libres · ${count.occupied} ocupados · ${count.unknown} sin observación`);
    root.dispatchEvent(new Event('parking-snapshot', {bubbles:true}));
    draw();
  }
  async function refresh() {
    const response = await fetch(root.dataset.stateUrl, {cache:'no-store'});
    if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) throw Error('No se pudo consultar la sesión. Comprueba el acceso.');
    const data = await response.json(); run = data.run; zones = run?.zones || data.zones; render();
  }
  function command(data) {
    if (busy && data.action === 'tick') return Promise.resolve(false);
    const execute = async () => {
    busy = true; actionBusy = data.action !== 'tick';
    if (actionBusy) { find('error').hidden = true; setText(find('save'), data.action === 'create' ? 'Creando sesión…' : 'Guardando cambio…'); render(); }
    let success = false;
    try {
      const response = await fetch(root.dataset.controlUrl, {method:'POST', headers:{'Content-Type':'application/json', 'X-CSRFToken':token}, body:JSON.stringify({id:run?.id, version:run?.version, ...data})});
      const result = response.headers.get('content-type')?.includes('application/json') ? await response.json() : {};
      if (!response.ok) { reviewFallback = data.action === 'ensure' && (response.status === 400 || result.review_only === true); video.pause(); inspection = true; await refresh(); throw Error(result.error || 'La sesión no se pudo guardar.'); }
      run = result.run; zones = run.zones;
      success = true;
    } catch (error) { video.pause(); inspection = true; find('error').textContent = error.message; find('error').hidden = false; }
    finally { busy = false; if (actionBusy) setText(find('save'), success ? 'Sesión guardada.' : 'No se pudo guardar el cambio.'); actionBusy = false; render(); }
    return success;
    };
    pending = pending.then(execute, execute);
    return pending;
  }
  function positionSaved() {
    internalSeek = true; video.currentTime = (run?.cursor_ms || 0) / 1000;
    inspection = false;
    if (Math.abs(video.currentTime - (run?.cursor_ms || 0) / 1000) < .01 && !video.seeking) internalSeek = false;
  }
  find('create').addEventListener('click', async () => {
    video.pause();
    const success = await command({action:'create', mode:root.querySelector('[data-parking-mode], #parking-mode').value, speed:Number(root.querySelector('[data-parking-scale], #parking-scale').value)});
    if (!success) return;
    positionSaved(); root.querySelector('[data-video-loop]').checked = run.mode === 'manual'; video.loop = run.mode === 'manual'; render();
  });
  async function playVideo() {
    try { allowPlay = true; await video.play(); }
    catch (_) { find('error').textContent = 'No se pudo reproducir el video. Pulsa Recargar video e inténtalo de nuevo.'; find('error').hidden = false; }
    finally { allowPlay = false; }
    render();
  }
  async function activate() {
    if (starting) return;
    starting = true; video.pause();
    try {
      await ready;
      if (find('review-only')?.checked) { inspection = true; await playVideo(); return; }
      reviewFallback = false;
      if (!await command({action:'ensure'})) { if (reviewFallback) { inspection = true; await playVideo(); } return; }
      positionSaved(); await playVideo();
    } catch (error) { find('error').textContent=error.message;find('error').hidden=false; }
    finally { starting = false; }
  }
  find('play').addEventListener('click', () => { if (video.paused) activate(); else video.pause(); });
  find('manual-resume')?.addEventListener('click', async () => {
    if (run?.mode !== 'manual') { find('error').hidden=false;find('error').textContent='No hay una prueba manual guardada.';return; }
    positionSaved(); await playVideo();
  });
  find('review-only')?.addEventListener('change', () => { video.pause();inspection=true;render(); });
  find('resume')?.addEventListener('click', async () => {
    video.pause();
    if (!run && !await command({action:'create', mode:'detection', speed:1})) return;
    positionSaved(); await playVideo();
  });
  const mode = root.querySelector('[data-parking-mode], #parking-mode');
  const updateOptions = () => { find('manual-options').hidden = mode.value !== 'manual'; };
  mode.addEventListener('change', updateOptions); updateOptions();
  video.addEventListener('seeking', () => {
    const naturalLoop = !video.paused && video.loop && run?.mode === 'manual' &&
      run.cursor_ms >= video.duration * 1000 - 2000 && video.currentTime < 2;
    if (!internalSeek && !naturalLoop) { inspection = true; video.pause(); render(); }
  });
  video.addEventListener('seeked', () => { internalSeek = false; render(); });
  video.addEventListener('play', () => { if (!allowPlay && inspection && !starting) activate(); else render(); });
  video.addEventListener('pause', render);
  video.addEventListener('loadeddata', render);
  new ResizeObserver(draw).observe(video);
  const timer = setInterval(() => {
    if (disposed || busy) return;
    if (!inspection && run && !video.seeking && video.readyState >= 2) {
      const cursor = Math.min(Math.round(video.currentTime * 1000), Math.round(video.duration * 1000));
      if (cursor !== run.cursor_ms) command({action:'tick', cursor_ms:cursor});
    }
    render();
  }, 500);
  window.addEventListener('pagehide', () => { disposed = true; clearInterval(timer); });
  root.flushMonitoring = async () => {
    video.pause(); await pending;
    if (inspection || !run || video.seeking || video.readyState < 2) return true;
    return command({action:'tick', cursor_ms:Math.min(Math.round(video.currentTime*1000),Math.round(video.duration*1000))});
  };
  const ready = refresh().catch(error => { find('error').textContent = error.message; find('error').hidden = false; throw error; });
  ready.catch(() => {});
});
