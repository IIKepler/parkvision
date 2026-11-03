document.querySelectorAll('[data-password-toggle]').forEach((button) => {
  button.addEventListener('click', () => {
    const field = document.getElementById(button.getAttribute('aria-controls'));
    const visible = field.type === 'password';
    field.type = visible ? 'text' : 'password';
    button.textContent = visible ? 'Ocultar' : 'Mostrar';
    button.setAttribute('aria-pressed', String(visible));
  });
});
const loginErrors = document.querySelector('[data-login-errors]');
if (loginErrors) loginErrors.focus();
const loginPassword = document.querySelector('.access-form input[name="password"]');
const capsWarning = document.querySelector('[data-caps-warning]');
if (loginPassword && capsWarning) {
  const checkCaps = (event) => { capsWarning.hidden = !event.getModifierState('CapsLock'); };
  loginPassword.addEventListener('keydown', checkCaps);
  loginPassword.addEventListener('keyup', checkCaps);
  loginPassword.addEventListener('blur', () => { capsWarning.hidden = true; });
}
document.querySelectorAll('form[data-loading]').forEach((form) => {
  form.addEventListener('submit', () => {
    const button = form.querySelector('[data-loading-label]');
    if (!button) return;
    button.dataset.original = button.textContent;
    button.disabled = true;
    button.textContent = button.dataset.loadingLabel;
    form.setAttribute('aria-busy', 'true');
  });
});
window.addEventListener('pageshow', () => {
  document.querySelectorAll('[data-original]').forEach((button) => {
    button.disabled = false;
    button.textContent = button.dataset.original;
    button.closest('form').removeAttribute('aria-busy');
  });
});
const menu = document.querySelector('.menu-toggle');
const accountPanel = document.querySelector('[data-account-panel]');
const accountToggle = document.querySelector('[data-account-toggle]');
if (accountPanel && accountToggle) {
  accountPanel.addEventListener('toggle', (event) => {
    accountToggle.setAttribute('aria-expanded', String(event.newState === 'open'));
  });
  accountPanel.querySelector('[data-account-close]').addEventListener('click', () => {
    accountPanel.hidePopover();
    accountToggle.focus();
  });
  window.addEventListener('pageshow', () => {
    if (accountPanel.matches(':popover-open')) accountPanel.hidePopover();
    accountToggle.setAttribute('aria-expanded', 'false');
  });
}
if (menu) {
  const closeMenu = () => {
    document.body.classList.remove('menu-open');
    menu.setAttribute('aria-expanded', 'false');
    menu.focus();
  };
  document.querySelector('[data-menu-close]')?.addEventListener('click', closeMenu);
  menu.addEventListener('click', () => {
    const expanded = menu.getAttribute('aria-expanded') !== 'true';
    menu.setAttribute('aria-expanded', String(expanded));
    document.body.classList.toggle('menu-open', expanded);
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && menu.getAttribute('aria-expanded') === 'true') closeMenu();
  });
}
document.querySelectorAll('[data-video-source]').forEach((source) => {
  const video = source.querySelector('video');
  const status = source.querySelector('[data-video-status]');
  const error = source.querySelector('[data-video-error]');
  const update = (label) => { status.textContent = label; };
  video.addEventListener('playing', () => { error.hidden = true; update('Reproduciendo'); });
  video.addEventListener('pause', () => { if (!video.error) update('En pausa'); });
  video.addEventListener('waiting', () => update('Cargando…'));
  video.addEventListener('ended', () => update('Finalizado'));
  video.addEventListener('loadeddata', () => { if (video.paused) update('En pausa'); });
  const failed = () => { error.hidden = false; update('No disponible'); };
  video.addEventListener('error', failed);
  if (video.error) failed();
  else if (video.readyState >= 2) update(video.paused ? 'En pausa' : 'Reproduciendo');
  source.querySelector('[data-video-loop]').addEventListener('change', (event) => {
    video.loop = event.target.checked;
  });
  source.querySelector('[data-video-retry]').addEventListener('click', () => {
    error.hidden = true;
    update('Cargando…');
    video.load();
    video.play().catch(() => { if (!video.error) update('En pausa'); });
  });
});
document.querySelectorAll('[data-video-upload]').forEach((form) => {
  const input = form.querySelector('input[type="file"]');
  const status = form.querySelector('[data-upload-status]');
  input.addEventListener('change', () => {
    const file = input.files[0];
    input.setCustomValidity(file && file.size > 1024 ** 3 ? 'El video supera el límite de 1 GB.' : '');
    status.textContent = file ? `${file.name} · ${(file.size / 1024 ** 2).toFixed(1)} MB` : '';
  });
  form.addEventListener('submit', () => { status.textContent = 'Subiendo video…'; });
});
