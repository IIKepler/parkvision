document.querySelectorAll('[data-analysis-panel]').forEach((panel) => {
  const label = panel.querySelector('[data-analysis-label]');
  const meta = panel.querySelector('[data-analysis-meta]');
  const progress = panel.querySelector('[data-analysis-progress]');
  const error = panel.querySelector('[data-analysis-error]');
  const start = panel.querySelector('[data-analysis-action="start"]');
  const cancel = panel.querySelector('[data-analysis-action="cancel"]');
  const toggle = panel.querySelector('[data-detections-toggle]');
  const count = panel.querySelector('[data-detection-count]');
  const source = panel.closest('[data-video-source]');
  const video = source?.querySelector('video');
  const stage = source?.querySelector('[data-video-stage]');
  const canvas = source?.querySelector('canvas');
  const diagnostic = source?.matches('[data-parking-monitor]') ? panel.closest('details') : null;
  const ctx = canvas?.getContext('2d');
  const windows = new Map();
  let job = null, timer, controller, pendingWindow = null, lastDrawing = '', animation = null;
  let submitting = false, statusBusy = false, revision = 0;

  const clear = (text = '') => {
    if (ctx) { ctx.clearRect(0, 0, canvas.width, canvas.height); canvas.dataset.boxCount = '0'; }
    if (count) count.textContent = text;
    lastDrawing = '';
  };
  const reset = () => {
    controller?.abort(); controller = null; pendingWindow = null;
    windows.clear(); clear();
  };
  const fetchWindow = async (key) => {
    if (pendingWindow === key) return;
    controller?.abort();
    const request = new AbortController();
    controller = request; pendingWindow = key;
    const jobId = job.id;
    try {
      const response = await fetch(`${job.frames_url}?start_ms=${key}`, {signal: request.signal, cache: 'no-store'});
      if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) throw new Error();
      const data = await response.json();
      if (request.signal.aborted || job?.id !== jobId) return;
      windows.set(key, data.frames);
      if (windows.size > 4) windows.delete(windows.keys().next().value);
      pendingWindow = null;
      draw();
    } catch (failure) {
      if (request.signal.aborted || job?.id !== jobId) return;
      if (failure.name !== 'AbortError') {
        clear('Detecciones no disponibles');
        // Evita repetir solicitudes por cada fotograma durante un fallo de red.
        windows.set(key, null);
        setTimeout(() => { windows.delete(key); draw(); }, 5000);
      }
    } finally {
      if (controller === request) { controller = null; pendingWindow = null; }
    }
  };

  function draw() {
    if (!video || !ctx) return;
    if (!toggle.checked || (diagnostic && !diagnostic.open) || job?.status !== 'completed' || video.error || video.readyState < 2 || video.seeking) {
      clear(); return;
    }
    const ms = video.currentTime * 1000;
    const key = Math.floor(ms / 10000) * 10000;
    if (!windows.has(key)) { clear('Cargando detecciones…'); fetchWindow(key); return; }
    const frames = windows.get(key);
    if (!frames) { clear('Detecciones no disponibles'); return; }
    const frame = frames.findLast((item) => item.timestamp_ms <= ms + 1);
    if (!frame || ms - frame.timestamp_ms > 1750 / job.sample_fps || ms > job.duration_ms) {
      clear('Sin muestra en este instante'); return;
    }
    const width = stage.clientWidth, height = stage.clientHeight;
    const signature = `${job.id}:${frame.timestamp_ms}:${width}:${height}`;
    if (signature === lastDrawing) return;
    const scale = window.devicePixelRatio || 1;
    canvas.width = Math.round(width * scale); canvas.height = Math.round(height * scale);
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    ctx.clearRect(0, 0, width, height);
    const fit = Math.min(width / video.videoWidth, height / video.videoHeight);
    const mediaWidth = video.videoWidth * fit, mediaHeight = video.videoHeight * fit;
    const left = (width - mediaWidth) / 2, top = (height - mediaHeight) / 2;
    ctx.lineWidth = 2;
    ctx.font = '12px "Segoe UI", sans-serif';
    for (const box of frame.boxes) {
      const [x1, y1, x2, y2] = box.xyxy;
      const x = left + x1 * mediaWidth, y = top + y1 * mediaHeight;
      const text = `${box.label} ${Math.round(box.confidence * 100)}%`;
      const textWidth = ctx.measureText(text).width + 10;
      const textX = Math.max(0, Math.min(x, width - textWidth));
      const textY = Math.max(0, y - 21);
      ctx.strokeStyle = '#63efb9';
      ctx.strokeRect(x, y, (x2 - x1) * mediaWidth, (y2 - y1) * mediaHeight);
      ctx.fillStyle = '#092e23'; ctx.fillRect(textX, textY, textWidth, 20);
      ctx.fillStyle = '#ffffff'; ctx.fillText(text, textX + 5, textY + 14);
    }
    count.textContent = `${frame.boxes.length} vehículo${frame.boxes.length === 1 ? '' : 's'} detectado${frame.boxes.length === 1 ? '' : 's'}`;
    canvas.dataset.boxCount = String(frame.boxes.length);
    canvas.dataset.timestampMs = String(frame.timestamp_ms);
    lastDrawing = signature;
  }

  const update = (data) => {
    const previous = job;
    job = data.analysis;
    if (previous?.id !== job?.id || previous?.status !== job?.status) reset();
    const active = job && ['queued', 'running'].includes(job.status);
    label.textContent = job ? `${job.label}${job.status === 'running' ? ` · ${job.progress}%` : ''}` : 'Sin analizar';
    label.className = `badge ${job?.status === 'completed' ? 'success' : active ? 'warning' : 'neutral'}`;
    progress.hidden = !active; progress.value = job?.progress || 0;
    meta.textContent = job?.status === 'queued' && data.live_priority ? 'Cámara en vivo activa: este MP4 espera en la cola. Detén la cámara para analizar archivos.' : active && data.worker_online === false ? 'Procesador YOLO detenido o sin respuesta. Análisis en espera; no requiere Internet.' :
      job?.status === 'completed' ? `${job.samples} fotogramas analizados · ${job.model}` : '';
    error.hidden = !job?.error; error.textContent = job?.error || '';
    if (start) {
      start.hidden = !!active;
      start.querySelector('button').textContent = job ? 'Volver a analizar' : 'Analizar video';
    }
    if (cancel) cancel.hidden = !active;
    if (toggle) toggle.disabled = job?.status !== 'completed';
    draw();
  };

  async function refresh() {
    clearTimeout(timer);
    if (statusBusy) return;
    if (document.hidden) { timer = setTimeout(refresh, 5000); return; }
    statusBusy = true;
    const currentRevision = revision;
    try {
      const response = await fetch(panel.dataset.statusUrl, {cache: 'no-store'});
      if (!response.ok || !response.headers.get('content-type')?.includes('application/json')) throw new Error();
      const data = await response.json();
      if (currentRevision === revision) update(data);
    } catch (_) {
      if (currentRevision === revision) {
        job = null; reset(); label.textContent = 'Análisis no disponible';
        error.hidden = false; error.textContent = 'No se pudo consultar el análisis. Comprueba la conexión o inicia sesión nuevamente.';
      }
    } finally {
      statusBusy = false;
      timer = setTimeout(refresh, job && ['queued', 'running'].includes(job.status) ? 2000 : 10000);
    }
  }

  panel.querySelectorAll('[data-analysis-action]').forEach((form) => {
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      if (submitting) return;
      submitting = true;
      revision += 1;
      const buttons = panel.querySelectorAll('[data-analysis-action] button');
      buttons.forEach(button => { button.disabled = true; });
      try {
        const response = await fetch(form.action, {method: 'POST', body: new FormData(form), headers: {'Accept': 'application/json'}});
        if (!response.headers.get('content-type')?.includes('application/json')) throw new Error('La sesión expiró. Vuelve a iniciar sesión.');
        const data = await response.json();
        if (!response.ok) throw new Error(data.message || 'No se pudo solicitar el análisis.');
        update(data); await refresh();
      } catch (failure) { error.textContent = failure.message; error.hidden = false; }
      finally { buttons.forEach(button => { button.disabled = false; }); submitting = false; }
    });
  });

  if (video) {
    const tick = () => {
      draw(); animation = null;
      if (!video.paused && !document.hidden) animation = requestAnimationFrame(tick);
    };
    const startDrawing = () => { if (animation === null) tick(); };
    ['play', 'loadeddata', 'seeked', 'timeupdate'].forEach((event) => video.addEventListener(event, startDrawing));
    ['pause', 'seeking', 'error', 'emptied'].forEach((event) => video.addEventListener(event, () => { lastDrawing = ''; draw(); }));
    toggle.addEventListener('change', () => { lastDrawing = ''; draw(); });
    diagnostic?.addEventListener('toggle', () => { lastDrawing = ''; draw(); });
    new ResizeObserver(() => { lastDrawing = ''; draw(); }).observe(stage);
    source.querySelector('[data-video-fullscreen]').addEventListener('click', async () => {
      try {
        if (document.fullscreenElement === stage) await document.exitFullscreen();
        else await stage.requestFullscreen();
      } catch (_) { error.textContent = 'El navegador no permite pantalla completa.'; error.hidden = false; }
    });
    document.addEventListener('visibilitychange', () => { if (!document.hidden) startDrawing(); });
  }
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
  window.addEventListener('pageshow', refresh);
  window.addEventListener('pagehide', () => { clearTimeout(timer); controller?.abort(); if (animation !== null) cancelAnimationFrame(animation); animation = null; });
  refresh();
});
