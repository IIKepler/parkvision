for (const card of document.querySelectorAll('[data-monitor-channel]')) {
  const form = card.querySelector('form');
  const start = form.querySelector('[value="start"]');
  const stop = form.querySelector('[value="stop"]');
  const field = form.elements.endpoint;
  const canvas = card.querySelector('canvas');
  const empty = card.querySelector('[data-channel-empty]');
  const status = card.querySelector('[data-channel-status]');
  const counts = card.querySelector('[data-channel-counts]');
  const error = card.querySelector('[data-channel-error]');
  // Only viewers that decode the detection bundle request it. The base URL serves a JPEG.
  const frameUrl = new URL(card.dataset.frameUrl, document.baseURI);
  frameUrl.searchParams.set('latest', '1');
  let state = 'empty';
  let revision = card.dataset.revision;
  let editing = false;
  let changedElsewhere = false;
  let timer, expiry, observationExpiry, reader;
  let closed = false;
  let lastCapture = 0;

  function controls() {
    start.disabled = editing || state === 'active' || (!field && state === 'empty') || changedElsewhere;
    stop.disabled = editing || state !== 'active';
    if (field) field.readOnly = editing || state === 'active';
    if (form.elements.vertical) form.elements.vertical.disabled = editing || state === 'active' || changedElsewhere;
  }
  function hide() {
    clearTimeout(expiry);
    clearTimeout(observationExpiry);
    canvas.hidden = true;
    empty.hidden = false;
    counts.textContent = 'Sin observación de detecciones';
    lastCapture = 0;
  }
  function showObservation(observation, sent) {
    clearTimeout(observationExpiry);
    const remaining = observation ? observation.remaining_ms - (performance.now() - sent) : 0;
    if (remaining <= 0) {
      counts.textContent = 'Sin observación de detecciones';
      return false;
    }
    const boxes = observation.boxes;
    const people = boxes.filter(box => box.kind === 'person').length;
    counts.textContent = `Personas: ${people} · Vehículos: ${boxes.length - people}`;
    observationExpiry = setTimeout(() => { counts.textContent = 'Sin observación de detecciones'; }, remaining);
    return true;
  }
  function drawDetections(context, boxes) {
    context.lineWidth = Math.max(2, canvas.width / 450);
    const fontSize = Math.max(14, Math.round(canvas.width / 50));
    context.font = `bold ${fontSize}px sans-serif`;
    for (const box of boxes) {
      const [left, top, right, bottom] = box.xyxy;
      const x = left * canvas.width, y = top * canvas.height;
      context.strokeStyle = context.fillStyle = box.kind === 'person' ? '#66c3ff' : '#ffce62';
      context.strokeRect(x, y, (right - left) * canvas.width, (bottom - top) * canvas.height);
      context.fillText(box.label, x, Math.max(fontSize, y));
    }
  }
  async function refresh() {
    if (closed || editing || reader || document.hidden) return;
    const controller = new AbortController();
    reader = controller;
    const started = performance.now();
    try {
      for await (const [response,sent] of liveResponses(frameUrl,controller)) {
        if (!response.ok || !response.headers.has('X-Camera-State')) throw Error();
        if (editing || controller.signal.aborted) return;
        state = response.headers.get('X-Camera-State');
        const latestRevision = response.headers.get('X-Camera-Revision');
        if (field && latestRevision !== revision) {
          changedElsewhere = true;
          error.textContent = 'La configuración cambió en otra sesión. Recarga para editarla.';
        }
        if (latestRevision !== revision) hide();
        revision = latestRevision;
        controls();
        if (response.status === 204) {
          hide();
          status.textContent = {empty: 'Sin configurar', stopped: 'Desconectada', active: 'Esperando señal'}[state];
        } else {
          const captured = Number(response.headers.get('X-Captured-At'));
          if (captured < lastCapture) continue;
          const payload = await response.blob();
          const metadataSize = Number(response.headers.get('X-Observation-Bytes'));
          const observation = JSON.parse(await payload.slice(0, metadataSize).text());
          if (editing || controller.signal.aborted) return;
          if (response.headers.has('X-Video-Unchanged')) {
            showObservation(observation, sent);
            continue;
          }
          const ref = response.headers.get('X-Mosaic-Frame');
          const jpeg = ref ? window.mosaicFrames.get(ref) : payload.slice(metadataSize, payload.size, 'image/jpeg');
          const picture = await createImageBitmap(jpeg);
          try {
            const remaining = Number(response.headers.get('X-Fresh-Ms')) - (performance.now() - sent);
            if (editing || controller.signal.aborted) return;
            if (remaining <= 0) continue;
            if (canvas.width !== picture.width) canvas.width = picture.width;
            if (canvas.height !== picture.height) canvas.height = picture.height;
            canvas.parentElement.classList.toggle('is-portrait',picture.height > picture.width);
            const context = canvas.getContext('2d');
            context.drawImage(picture, 0, 0);
            if (showObservation(observation, sent) && observation.captured === captured) {
              drawDetections(context, observation.boxes);
            }
            lastCapture = captured;
            canvas.dataset.capturedAt = String(captured);
            canvas.hidden = false;
            empty.hidden = true;
            status.textContent = 'En vivo';
            clearTimeout(expiry);
            expiry = setTimeout(() => { hide(); status.textContent = 'Esperando señal'; }, remaining);
          } finally {
            picture.close();
          }
        }
      }
    } catch {
      if (!editing && !closed && !document.hidden) {
        if (!lastCapture) status.textContent = 'Sin conexión';
      }
    } finally {
      reader = null;
      clearTimeout(timer);
      if (!closed && !editing && !document.hidden) {
        const delay = state === 'active' ? 150 : 1500;
        timer = setTimeout(refresh, Math.max(0,delay-(performance.now()-started)));
      }
    }
  }
  form.addEventListener('submit', async event => {
    event.preventDefault();
    if (editing) return;
    const action = event.submitter?.value || 'start';
    const data = new FormData(form);
    data.set('action', action);
    data.set('revision', revision);
    if (action === 'stop') data.delete('endpoint');
    if (action === 'start' && form.elements.vertical) data.set('vertical',form.elements.vertical.checked?'1':'0');
    editing = true;
    clearTimeout(timer);
    reader?.abort();
    controls();
    error.textContent = '';
    try {
      const response = await fetch(form.getAttribute('action'), {
        method: 'POST', body: data, signal: AbortSignal.timeout(8000)
      });
      if (!response.headers.get('Content-Type')?.includes('application/json')) {
        throw Error('No se pudo cambiar la conexión. Recarga la página y vuelve a intentar.');
      }
      const result = await response.json();
      if (!response.ok) throw Error(result.error);
      revision = String(result.revision);
      state = result.active ? 'active' : 'stopped';
      hide();
      status.textContent = result.active ? 'Conectando…' : 'Desconectada';
    } catch (failure) {
      error.textContent = failure.message || 'No se pudo completar la acción.';
    } finally {
      editing = false;
      controls();
      refresh();
    }
  });
  refresh();
  document.addEventListener('visibilitychange', () => {
    clearTimeout(timer);
    if (document.hidden) reader?.abort();
    else refresh();
  });
  window.addEventListener('pagehide', () => {
    closed = true;
    clearTimeout(timer);
    clearTimeout(expiry);
    clearTimeout(observationExpiry);
    reader?.abort();
  });
}
