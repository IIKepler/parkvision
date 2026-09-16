(() => {
  const preference = window.matchMedia('(prefers-color-scheme: dark)');
  const readTheme = () => {
    try {
      const value = localStorage.getItem('parkvision-theme');
      return ['dark', 'light'].includes(value) ? value : null;
    } catch (_) {
      return null;
    }
  };
  const apply = (theme) => {
    document.documentElement.dataset.theme = theme;
    document.querySelectorAll('[data-theme-toggle]').forEach((button) => {
      const dark = theme === 'dark';
      button.textContent = dark ? '☀' : '☾';
      button.setAttribute('aria-pressed', String(dark));
      button.setAttribute('aria-label', dark ? 'Activar modo claro' : 'Activar modo oscuro');
      button.title = dark ? 'Activar modo claro' : 'Activar modo oscuro';
    });
  };
  apply(readTheme() || (preference.matches ? 'dark' : 'light'));
  document.addEventListener('DOMContentLoaded', () => {
    apply(document.documentElement.dataset.theme);
    document.querySelectorAll('[data-theme-toggle]').forEach((button) => {
      button.addEventListener('click', () => {
        const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
        apply(theme);
        try { localStorage.setItem('parkvision-theme', theme); } catch (_) { /* Private browser storage. */ }
      });
    });
  });
  preference.addEventListener('change', () => {
    if (!readTheme()) apply(preference.matches ? 'dark' : 'light');
  });
  window.addEventListener('storage', (event) => {
    if (event.key === 'parkvision-theme') apply(readTheme() || (preference.matches ? 'dark' : 'light'));
  });
})();
