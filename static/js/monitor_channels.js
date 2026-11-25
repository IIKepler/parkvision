for (const card of document.querySelectorAll('[data-monitor-channel]')) {
  const form = card.querySelector('form');
  const start = form.querySelector('[value="start"]');
  const stop = form.querySelector('[value="stop"]');
  const field = form.elements.endpoint;
  const canvas = card.querySelector('canvas');
  const empty = card.querySelector('[data-channel-empty]');
  const status = card.querySelector('[data-channel-status]');
  const error = card.querySelector('[data-channel-error]');
  let state = 'empty';
  let revision = card.dataset.revision;
  let editing = false;
  let changedElsewhere = false;
  let timer, expiry, reader;
  let closed = false;

  function controls() {
    start.disabled = editing || state === 'active' || (!field && state === 'empty') || changedElsewhere;
    stop.disabled = editing || state !== 'active';
    if (field) field.readOnly = editing || state === 'active';
  }
  function hide() {
    clearTimeout(expiry);
    canvas.hidden = true;
    empty.hidden = false;
  }
  async function refresh() {
    if (closed || editing || reader) return;
    const controller = new AbortController();
    reader = controller;
    const timeout = setTimeout(() => controller.abort(), 3500);
    const sent = performance.now();
    try {
      const response = await fetch(card.dataset.frameUrl, {signal: controller.signal, cache: 'no-store'});
      if (!response.ok || !response.headers.has('X-Camera-State')) throw Error();
      if (editing || controller.signal.aborted) return;
      state = response.headers.get('X-Camera-State');
      const latestRevision = response.headers.get('X-Camera-Revision');
      if (field && latestRevision !== revision) {
        changedElsewhere = true;
        error.textContent = 'La configuración cambió en otra sesión. Recarga para editarla.';
      }
      revision = latestRevision;
      controls();
      if (response.status === 204) {
        hide();
        status.textContent = {empty: 'Sin configurar', stopped: 'Desconectada', active: 'Esperando señal'}[state];
      } else {
        const picture = await createImageBitmap(await response.blob());
        try {
          const remaining = Number(response.headers.get('X-Fresh-Ms')) - (performance.now() - sent);
          if (editing || controller.signal.aborted || remaining <= 0) return;
          if (canvas.width !== picture.width) canvas.width = picture.width;
          if (canvas.height !== picture.height) canvas.height = picture.height;
          canvas.getContext('2d').drawImage(picture, 0, 0);
          canvas.hidden = false;
          empty.hidden = true;
          status.textContent = 'En vivo';
          clearTimeout(expiry);
          expiry = setTimeout(() => { hide(); status.textContent = 'Esperando señal'; }, remaining);
        } finally {
          picture.close();
        }
      }
    } catch {
      if (!editing && !closed) {
        hide();
        status.textContent = 'Sin conexión';
      }
    } finally {
      clearTimeout(timeout);
      reader = null;
      clearTimeout(timer);
      if (!closed && !editing) timer = setTimeout(refresh, state === 'active' && !document.hidden ? 150 : 1500);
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
  window.addEventListener('pagehide', () => {
    closed = true;
    clearTimeout(timer);
    clearTimeout(expiry);
    reader?.abort();
  });
}
