(() => {
  const form = document.querySelector('[data-review-history]');
  if (!form) return;
  form.addEventListener('submit', async event => {
    event.preventDefault();
    const button = form.querySelector('button');
    const status = form.querySelector('[data-review-result]');
    button.disabled = true;
    try {
      const response = await fetch(form.action, {method:'POST', credentials:'same-origin', body:new FormData(form), headers:{Accept:'application/json'}});
      if (response.redirected) throw new Error('Vuelve a iniciar sesión.');
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || 'No se pudo guardar.');
      location.reload();
    } catch (error) {status.textContent = error.message;}
    finally {button.disabled = false;}
  });
})();
