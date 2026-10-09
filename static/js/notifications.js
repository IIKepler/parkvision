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
    root.querySelector('[data-alert-count]').textContent = data.total;
    toggle.querySelector('[data-alert-badge]').textContent = data.total > 99 ? '99+' : data.total;
    toggle.setAttribute('aria-label', `Avisos, ${data.total} pendientes`);
    toggle.dataset.pending = String(data.total > 0);
    status.textContent = data.total ? `${data.total} ${data.total === 1 ? 'alerta pendiente' : 'alertas pendientes'}` : 'Sin alertas pendientes';
    const fresh = data.items.filter(item => !seen.has(item.id));
    if (initialized && fresh.length) {
      if (!root.matches(':popover-open')) root.showPopover({source: toggle});
      document.querySelector('[data-alert-announcement]').textContent = `${fresh.length} nuevas alertas. ${fresh[0].title}. ${fresh[0].reason}`;
      if (fresh.some(item => item.sound)) tone();
    }
    data.items.forEach(item => seen.add(item.id)); remember(); initialized = true;
    const next = JSON.stringify(data.items);
    if (next === signature) return;
    // Keep keyboard focus stable on unchanged polling responses.
    const focused = items.contains(document.activeElement) ? document.activeElement.dataset.alertLink : null;
    signature = next;
    const fragment = document.createDocumentFragment();
    data.items.slice(0, 3).forEach(item => {
      const article = element('article', '', 'notification-item');
      article.append(element('h3', item.title), element('p', [item.source, item.zone].filter(Boolean).join(' · '), 'notification-source'));
      article.append(element('p', item.reason));
      const time = element('time', new Date(item.created_at).toLocaleString('es-CL'));
      time.dateTime = item.created_at;
      article.append(time, element('p', item.detail, 'notification-detail'));
      const link = element('a', 'Revisar alerta', 'secondary');
      link.href = item.url; link.dataset.alertLink = item.id;
      article.append(link); fragment.append(article);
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
  window.addEventListener('online', poll);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) poll(); });
  poll();
})();
