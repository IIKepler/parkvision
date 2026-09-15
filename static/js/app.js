document.querySelectorAll('[data-password-toggle]').forEach((button) => {
  button.addEventListener('click', () => {
    const field = document.getElementById(button.getAttribute('aria-controls'));
    const visible = field.type === 'password';
    field.type = visible ? 'text' : 'password';
    button.textContent = visible ? 'Ocultar' : 'Mostrar';
    button.setAttribute('aria-pressed', String(visible));
  });
});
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
if (menu) {
  menu.addEventListener('click', () => {
    const expanded = menu.getAttribute('aria-expanded') !== 'true';
    menu.setAttribute('aria-expanded', String(expanded));
    document.body.classList.toggle('menu-open', expanded);
  });
  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') {
      document.body.classList.remove('menu-open');
      menu.setAttribute('aria-expanded', 'false');
    }
  });
}
const themeToggle = document.querySelector('[data-theme-toggle]');
const savedTheme = localStorage.getItem('parkvision-theme');
const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
const initialTheme = savedTheme || (prefersDark ? 'dark' : 'light');
const applyTheme = (theme) => {
  document.body.setAttribute('data-theme', theme);
  if (themeToggle) {
    themeToggle.textContent = theme === 'dark' ? '☀ Claro' : '☾ Oscuro';
    themeToggle.setAttribute('aria-pressed', String(theme === 'dark'));
  }
  localStorage.setItem('parkvision-theme', theme);
};
applyTheme(initialTheme);
if (themeToggle) {
  themeToggle.addEventListener('click', () => {
    const current = document.body.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    applyTheme(current);
  });
}
