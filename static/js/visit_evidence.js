window.initVisitEvidence = (container = document) => {
  const root = container.querySelector('[data-entry-evidence]');
  if (!root) return () => {};
  const video = root.querySelector('video'), canvas = root.querySelector('canvas');
  const box = JSON.parse(root.querySelector('#entry-box').textContent);
  const timestamp = Number(root.dataset.time) / 1000;
  const draw = () => {
    const bounds = canvas.getBoundingClientRect(), ratio = window.devicePixelRatio || 1;
    canvas.width = Math.round(bounds.width * ratio);
    canvas.height = Math.round(bounds.height * ratio);
    const ctx = canvas.getContext('2d');
    ctx.scale(ratio, ratio);
    // This is evidence for one sample, not a live tracking overlay.
    if (!video.paused || Math.abs(video.currentTime - timestamp) > 0.05 || !video.videoWidth) return;
    const scale = Math.min(bounds.width / video.videoWidth, bounds.height / video.videoHeight);
    const width = video.videoWidth * scale, height = video.videoHeight * scale;
    const left = (bounds.width - width) / 2, top = (bounds.height - height) / 2;
    const x = left + box[0] * width, y = top + box[1] * height;
    const w = (box[2] - box[0]) * width, h = (box[3] - box[1]) * height;
    ctx.strokeStyle = '#111111'; ctx.lineWidth = 6; ctx.strokeRect(x, y, w, h);
    ctx.strokeStyle = '#f3d45e'; ctx.lineWidth = 3; ctx.strokeRect(x, y, w, h);
  };
  video.addEventListener('loadedmetadata', () => { video.currentTime = timestamp; });
  for (const event of ['seeked', 'timeupdate', 'play', 'pause', 'loadeddata']) video.addEventListener(event, draw);
  video.addEventListener('error', () => { root.querySelector('[data-evidence-error]').hidden = false; });
  const observer = new ResizeObserver(draw);
  observer.observe(canvas);
  if (video.readyState >= 1) video.currentTime = timestamp;
  return () => { observer.disconnect(); video.pause(); };
};
window.initVisitEvidence();
