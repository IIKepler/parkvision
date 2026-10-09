(() => {
  const storageKey = 'parkvision-theme-schedule';
  let temporaryTheme = null;
  let timer;
  const nextChange = (now) => {
    const next = new Date(now);
    const hour = now.getHours();
    next.setHours(hour < 9 ? 9 : hour < 21 ? 21 : 33, 0, 0, 0);
    return next.getTime();
  };
  const readTheme = (now) => {
    try {
      temporaryTheme = JSON.parse(localStorage.getItem(storageKey));
    } catch (_) {
      // Keep the current page's manual choice when browser storage is blocked.
    }
    const value = temporaryTheme;
    return value && ['dark', 'light'].includes(value.theme)
      && Number.isFinite(value.until) && value.until > now.getTime()
      && value.until === nextChange(now) ? value.theme : null;
  };
  const apply = (theme) => {
    document.documentElement.dataset.theme = theme;
    document.querySelectorAll('[data-theme-toggle]').forEach((button) => {
      const dark = theme === 'dark';
      const icon = button.querySelector('[data-theme-icon]');
      const label = button.querySelector('[data-theme-text]');
      if (icon && label) {
        icon.textContent = dark ? '☀' : '☾';
        label.textContent = dark ? 'Modo claro' : 'Modo oscuro';
      } else {
        button.textContent = dark ? '☀' : '☾';
      }
      button.setAttribute('aria-pressed', String(dark));
      button.setAttribute('aria-label', dark ? 'Activar modo claro' : 'Activar modo oscuro');
      button.title = dark ? 'Activar modo claro' : 'Activar modo oscuro';
    });
    document.querySelector('meta[name="theme-color"]')?.setAttribute(
      'content', theme === 'dark' ? '#161b1e' : '#f3f6f9'
    );
  };
  const synchronize = () => {
    const now = new Date();
    apply(readTheme(now) || (now.getHours() >= 9 && now.getHours() < 21 ? 'light' : 'dark'));
    clearTimeout(timer);
    // Recheck the clock after sleep or clock/time-zone changes, without reloading the page.
    timer = setTimeout(synchronize, Math.min(nextChange(now) - now.getTime(), 60000));
  };
  synchronize();
  document.addEventListener('DOMContentLoaded', () => {
    apply(document.documentElement.dataset.theme);
    document.querySelectorAll('[data-theme-toggle]').forEach((button) => {
      button.addEventListener('click', () => {
        const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
        temporaryTheme = {theme, until: nextChange(new Date())};
        try { localStorage.setItem(storageKey, JSON.stringify(temporaryTheme)); } catch (_) { /* Private browser storage. */ }
        synchronize();
      });
    });
  });
  window.addEventListener('focus', synchronize);
  window.addEventListener('pageshow', synchronize);
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden) synchronize();
  });
  window.addEventListener('storage', (event) => {
    if (event.key === storageKey || event.key === null) synchronize();
  });
})();
