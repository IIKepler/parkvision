(() => {
  const root = document.querySelector('[data-simulation]');
  if (!root) return;
  const video = root.querySelector('video'), clock = root.querySelector('[data-simulation-clock]');
  const status = root.querySelector('[data-simulation-status]');
  const error = document.querySelector('[data-simulation-error]');
  const panels = document.querySelector('[data-visit-panels]');
  const seek = root.querySelector('[name=target_ms]');
  const token = document.querySelector('[name=csrfmiddlewaretoken]').value;
  const dialog = document.querySelector('[data-visit-modal]');
  const dialogContent = dialog?.querySelector('[data-visit-modal-content]');
  let returnFocus, disposeEvidence = () => {}, saving = false;
  let busy = false, timer, version = null, lastHtml = '', refreshPanels = false;
  const format = ms => {
    const seconds = Math.floor(ms / 1000);
    return [Math.floor(seconds / 3600), Math.floor(seconds / 60) % 60, seconds % 60].map(v => String(v).padStart(2, '0')).join(':');
  };
  seek?.addEventListener('input', () => { root.querySelector('[data-seek-time]').textContent = format(Number(seek.value)); });
  video.addEventListener('error', () => { root.querySelector('[data-video-error]').hidden = false; });
  const poll = async () => {
    if (busy || saving || dialog?.open) return;
    busy = true; clearTimeout(timer);
    const controller = new AbortController(), timeout = setTimeout(() => controller.abort(), 10000);
    try {
      const response = await fetch(root.dataset.stateUrl + location.search, {
        method: 'POST', credentials: 'same-origin', cache: 'no-store', signal: controller.signal,
        headers: {'X-CSRFToken': token, 'Accept': 'application/json'}
      });
      if (!response.ok || response.redirected) throw new Error('Sin conexión o sesión disponible. Reloj sin actualizar.');
      const data = await response.json();
      error.hidden = true;
      clock.textContent = data.clock.split('.')[0];
      status.textContent = data.archived ? 'Archivada' : data.position_ms >= data.duration_ms ? 'Fin de observación' : data.running ? 'En reproducción' : 'En pausa';
      const toggle = root.querySelector('[data-clock-toggle]');
      if (toggle) {
        toggle.value = data.running ? 'pause' : 'play';
        toggle.textContent = data.running ? 'Pausar reloj' : 'Iniciar reloj';
      }
      document.querySelectorAll('[data-clock-control] [name=version]').forEach(input => { input.value = data.version; });
      if (seek && document.activeElement !== seek) {
        seek.min = data.position_ms;
        seek.value = Math.max(Number(seek.value), data.position_ms);
        root.querySelector('[data-seek-time]').textContent = format(Number(seek.value));
      }
      if (video.readyState >= 1 && (data.running || version !== data.version)) {
        const tolerance = version !== data.version ? 30 : 1000;
        if (Math.abs(video.currentTime * 1000 - data.position_ms) > tolerance) video.currentTime = data.position_ms / 1000;
        if (data.running) video.play().catch(() => {}); else video.pause();
      }
      version = data.version;
      // Do not discard a focused link while a guard navigates the list with the keyboard.
      const focusInPanels = panels.contains(document.activeElement);
      if ((refreshPanels || !focusInPanels) && data.html !== lastHtml) {
        const expanded = [...panels.querySelectorAll('details[open][data-keep-open]')].map(e => e.dataset.keepOpen);
        panels.innerHTML = data.html;
        panels.querySelectorAll('details[data-keep-open]').forEach(e => { e.open = expanded.includes(e.dataset.keepOpen); });
        lastHtml = data.html;
        if (refreshPanels && focusInPanels) panels.querySelector('[data-show-entries]')?.focus();
      }
      refreshPanels = false;
      if (data.archived) root.querySelectorAll('[data-clock-control] button').forEach(button => { button.disabled = true; });
    } catch (failure) {
      error.textContent = failure.message || 'No se pudo actualizar la simulación.';
      error.hidden = false;
    } finally {
      clearTimeout(timeout); busy = false; timer = setTimeout(poll, 2000);
    }
  };
  document.addEventListener('visibilitychange', () => { if (!document.hidden) poll(); });
  window.addEventListener('online', poll);
  video.addEventListener('loadedmetadata', () => { version = null; poll(); });
  poll();

  const failureMessage = message => {
    error.textContent = message; error.hidden = false;
  };
  const closeDialog = () => {
    disposeEvidence(); disposeEvidence = () => {};
    if (dialogContent) dialogContent.replaceChildren();
    if (returnFocus?.isConnected) returnFocus.focus();
    else panels.querySelector('[data-show-entries]')?.focus();
    poll();
  };
  dialog?.addEventListener('close', closeDialog);
  dialog?.addEventListener('cancel', event => { if (saving) event.preventDefault(); });
  document.addEventListener('click', async event => {
    if (event.target.closest('[data-show-entries]')) {
      const entries = panels.querySelector('[data-entry-options]');
      if (entries) { entries.open = true; entries.querySelector('summary').focus(); entries.scrollIntoView({block:'nearest'}); }
      return;
    }
    if (dialog?.open && event.target.closest('[data-visit-modal-close], [data-visit-modal-cancel]')) {
      event.preventDefault(); if (!saving) dialog.close(); return;
    }
    const link = event.target.closest('a[data-visit-dialog]');
    if (!link || !dialog || dialog.open || saving || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault(); returnFocus = link; saving = true;
    const url = new URL(link.href); url.searchParams.set('panel', '1');
    try {
      const response = await fetch(url, {credentials:'same-origin', cache:'no-store'});
      if (!response.ok || response.redirected) throw new Error('No se pudo abrir la visita. Actualiza la sesión e inténtalo nuevamente.');
      dialogContent.innerHTML = await response.text();
      video.pause();
      dialog.showModal();
      disposeEvidence = window.initVisitEvidence?.(dialogContent) || (() => {});
      dialogContent.querySelector('[data-visit-panel-title]')?.focus();
    } catch (failure) { failureMessage(failure.message); }
    finally { saving = false; }
  });
  document.addEventListener('submit', async event => {
    const form = event.target;
    const modalForm = dialog?.open && form.matches('[data-visit-form]');
    if (!modalForm && !form.matches('[data-clock-control]')) return;
    event.preventDefault();
    if (saving) return;
    saving = true;
    // Let an in-flight refresh finish updating the version before submitting a command.
    const deadline = Date.now() + 11000;
    while (busy && Date.now() < deadline) await new Promise(resolve => setTimeout(resolve, 30));
    if (busy) { saving = false; failureMessage('No se pudo actualizar el reloj. Revisa la conexión e inténtalo nuevamente.'); return; }
    const data = new FormData(form);
    if (event.submitter?.name) data.set(event.submitter.name, event.submitter.value);
    const buttons = [...form.querySelectorAll('button')];
    buttons.forEach(button => { button.disabled = true; });
    try {
      const response = await fetch(form.getAttribute('action') || location.href, {method:'POST', credentials:'same-origin', cache:'no-store', body:data, headers:{'Accept':'application/json'}});
      if (response.redirected) throw new Error('La sesión cambió. Actualiza la página antes de continuar.');
      if (response.headers.get('content-type')?.includes('application/json')) {
        const result = await response.json();
        if (!response.ok || !result.saved) throw new Error(result.error || 'No se pudo guardar.');
        if (modalForm) { refreshPanels = true; dialog.close(); }
        // Archiving changes which controls are available; use the canonical contextual page.
        else if (data.get('action') === 'archive') { location.reload(); return; }
      } else if (modalForm && response.ok) {
        disposeEvidence(); dialogContent.innerHTML = await response.text();
        disposeEvidence = window.initVisitEvidence?.(dialogContent) || (() => {});
        dialogContent.querySelector('.errorlist, [data-visit-panel-title]')?.focus();
      } else throw new Error('No se pudo guardar. Revisa los datos e inténtalo nuevamente.');
    } catch (failure) {
      failureMessage(failure.message || 'No se pudo confirmar el cambio. Revisa la visita antes de repetirlo.');
      if (modalForm) {
        const notice = document.createElement('p'); notice.className = 'message error'; notice.setAttribute('role','alert'); notice.textContent = failure.message;
        dialogContent.prepend(notice);
      }
    } finally {
      buttons.forEach(button => { button.disabled = false; }); saving = false; poll();
    }
  });
})();
