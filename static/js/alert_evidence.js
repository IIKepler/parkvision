document.querySelectorAll('[data-evidence-video]').forEach(root => {
  const video = root.querySelector('video'), status = root.querySelector('[data-evidence-status]');
  video.addEventListener('loadedmetadata', () => {
    const time = Number(root.dataset.seconds);
    if (Number.isFinite(time) && time >= 0 && time <= video.duration) video.currentTime = time;
    else status.textContent = 'El instante solicitado no está disponible en este video.';
  });
  video.addEventListener('seeked', () => { status.textContent = 'Grabación original · ' + video.currentTime.toFixed(3) + ' s'; });
  video.addEventListener('error', () => { status.textContent = 'Video no disponible. No es posible completar la comparación visual.'; });
});
