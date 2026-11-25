(() => {
  const root = document.querySelector('[data-notifications]');
  if (!root) return;
  const toggle = document.querySelector('[data-notification-toggle]');
  root.addEventListener('toggle', (event) => {
    toggle.setAttribute('aria-expanded', String(event.newState === 'open'));
  });
  root.querySelector('[data-notification-close]').addEventListener('click', () => {
    root.hidePopover();
    toggle.focus();
  });
  const items = root.querySelector('[data-alert-items]');
  const status = root.querySelector('[data-alert-status]');
  const sound = root.querySelector('[data-alert-sound]');
  const soundStatus = root.querySelector('[data-sound-status]');
  const key = `parkvision-notified-${root.dataset.user}`;
  const soundKey = `parkvision-sound-${root.dataset.user}`;
  let seen = new Set(), audio, busy = false, timer, initialized = false, signature = '';
  let selectedId = null, reviewing = false, lastData = null;
  try { seen = new Set(JSON.parse(sessionStorage.getItem(key) || '[]')); } catch (_) { /* Optional storage. */ }
  try { sound.checked = localStorage.getItem(soundKey) === 'true'; } catch (_) { /* Optional storage. */ }
  const remember = () => {
    try { sessionStorage.setItem(key, JSON.stringify([...seen].slice(-300))); } catch (_) { /* Optional storage. */ }
  };
  const tone = () => {
    if (!sound.checked || !audio || audio.state !== 'running') return;
    const oscillator = audio.createOscillator(), gain = audio.createGain();
    oscillator.connect(gain); gain.connect(audio.destination);
    oscillator.frequency.value = 660;
    gain.gain.setValueAtTime(0, audio.currentTime);
    gain.gain.linearRampToValueAtTime(0.12, audio.currentTime + 0.02);
    gain.gain.exponentialRampToValueAtTime(0.001, audio.currentTime + 0.45);
    oscillator.start(); oscillator.stop(audio.currentTime + 0.46);
    oscillator.onended = () => { oscillator.disconnect(); gain.disconnect(); };
  };
  const enableAudio = async () => {
    if (!sound.checked) return;
    try {
      audio ||= new (window.AudioContext || window.webkitAudioContext)();
      soundStatus.textContent = audio.state === 'running' ? 'Sonido activo' : 'Sonido pendiente de activación';
      await audio.resume();
      if (audio.state !== 'running') throw new Error('Audio blocked');
      soundStatus.textContent = 'Sonido activo';
    } catch (_) {
      soundStatus.textContent = 'Sonido pendiente de activación';
    }
  };
  sound.addEventListener('change', async () => {
    try { localStorage.setItem(soundKey, String(sound.checked)); } catch (_) { /* Optional storage. */ }
    await enableAudio();
    if (!sound.checked) soundStatus.textContent = 'Sonido desactivado';
    tone();
  });
  document.addEventListener('pointerdown', enableAudio, {once: true});
  document.addEventListener('keydown', enableAudio, {once: true});
  enableAudio();
  const element = (tag, text, className) => {
    const node = document.createElement(tag); node.textContent = text;
    if (className) node.className = className;
    return node;
  };
  const render = (data) => {
    lastData = data;
    toggle.querySelector('[data-alert-badge]').textContent = data.total > 99 ? '99+' : data.total;
    toggle.setAttribute('aria-label', `Avisos, ${data.total} pendientes`);
    toggle.dataset.pending = String(data.total > 0);
    status.textContent = data.total ? `${data.total} ${data.total === 1 ? 'alerta pendiente' : 'alertas pendientes'}` : 'Sin alertas pendientes';
    if (reviewing) return;
    const fresh = data.items.filter(item => !seen.has(item.id));
    if (initialized && fresh.length) {
      if (!root.matches(':popover-open')) root.showPopover({source: toggle});
      document.querySelector('[data-alert-announcement]').textContent = `${fresh.length} nuevas alertas. ${fresh[0].title}. ${fresh[0].reason}`;
      if (fresh.some(item => item.sound)) tone();
    }
    data.items.forEach(item => seen.add(item.id)); remember(); initialized = true;
    const selected = data.items.find(item => item.id === selectedId) || data.items[0];
    selectedId = selected?.id || null;
    const next = JSON.stringify(selected || null);
    if (next === signature) return;
    // Keep keyboard focus stable on unchanged polling responses.
    const focused = items.contains(document.activeElement) ? document.activeElement.dataset.alertLink : null;
    signature = next;
    const fragment = document.createDocumentFragment();
    (selected ? [selected] : []).forEach(item => {
      const article = element('article', '', 'notification-item');
      const manualVisit = item.id.startsWith('operational-');
      article.append(element('h3', item.title));
      if (!manualVisit) {
        article.append(element('p', [item.source, item.zone].filter(Boolean).join(' · '), 'notification-source'));
        article.append(element('p', item.reason));
      }
      const time = element('time', new Date(item.created_at).toLocaleString('es-CL'));
      time.dateTime = item.created_at;
      if (manualVisit) {
        const date = element('p', '');
        date.append(time); article.append(date);
      } else {
        article.append(time, element('p', item.detail, 'notification-detail'));
      }
      const link = element('a', 'Ver evidencia', 'secondary');
      link.href = item.url; link.dataset.alertLink = item.id;
      const form = element('form', '', 'notification-review');
      const note = element('textarea', '');
      note.name = 'note'; note.maxLength = 500; note.rows = 2;
      note.placeholder = 'Motivo breve para descartar';
      note.setAttribute('aria-label', 'Motivo de la revisión');
      const result = element('p', '', 'notification-status');
      result.setAttribute('role', 'status');
      const actions = element('div', '', 'notification-actions');
      for (const [value, title] of [['confirmed', 'Confirmar'], ['dismissed', 'Descartar']]) {
        const button = element('button', title, value === 'confirmed' ? 'primary' : 'secondary');
        button.type = 'submit'; button.value = value;
        actions.append(button);
      }
      note.addEventListener('focus', () => { reviewing = true; });
      form.append(note, actions, result);
      form.addEventListener('submit', async event => {
        event.preventDefault();
        const decision = event.submitter?.value;
        if (!decision) return;
        if (decision === 'dismissed' && !note.value.trim()) {
          result.textContent = 'Escribe un motivo breve para descartar.';
          note.focus(); return;
        }
        reviewing = true;
        actions.querySelectorAll('button').forEach(button => {button.disabled = true;});
        const body = new FormData();
        body.set('decision', decision); body.set('note', note.value);
        body.set('version', String(item.review_version));
        try {
          const response = await fetch(item.review_url, {
            method:'POST', credentials:'same-origin', body,
            headers:{'X-CSRFToken':root.querySelector('[name=csrfmiddlewaretoken]').value, Accept:'application/json'}
          });
          if (response.redirected) throw new Error('Vuelve a iniciar sesión.');
          const saved = await response.json();
          if (!response.ok) throw new Error(saved.error || 'No se pudo guardar la revisión.');
          selectedId = null; signature = ''; reviewing = false;
          items.replaceChildren();
          await poll();
        } catch (error) {
          result.textContent = error.message;
          actions.querySelectorAll('button').forEach(button => {button.disabled = false;});
        }
      });
      const history = element('a', 'Historial de revisión');
      history.href = item.history_url;
      article.append(link, form, history); fragment.append(article);
    });
    items.replaceChildren(fragment);
    if (focused) [...items.querySelectorAll('[data-alert-link]')].find(link => link.dataset.alertLink === focused)?.focus();
  };
  const poll = async () => {
    if (busy) return;
    busy = true;
    clearTimeout(timer);
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 10000);
    try {
      const response = await fetch(root.dataset.feed, {
        method: 'POST', credentials: 'same-origin', cache: 'no-store', signal: controller.signal,
        headers: {'X-CSRFToken': root.querySelector('[name=csrfmiddlewaretoken]').value, 'Accept': 'application/json'}
      });
      if (response.redirected || response.status === 403) {
        items.replaceChildren(); status.textContent = 'Sesión no disponible. Vuelve a iniciar sesión.';
        return;
      }
      if (!response.ok) throw new Error('Unavailable');
      render(await response.json());
    } catch (_) {
      status.textContent = 'Sin conexión con las alertas. Últimos avisos sin actualizar.';
    } finally {
      clearTimeout(timeout); busy = false; timer = setTimeout(poll, 5000);
    }
  };
  root.addEventListener('toggle', event => {
    if (event.newState === 'closed') {
      reviewing = false;
      if (lastData) render(lastData);
    }
  });
  window.addEventListener('online', poll);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) poll(); });
  poll();
})();
