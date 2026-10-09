document.querySelectorAll('[data-zone-editor], [data-zone-preview]').forEach((root) => {
  const video = root.querySelector('video'), canvas = root.querySelector('canvas');
  const ctx = canvas.getContext('2d'), stage = video.parentElement;
  const editing = root.hasAttribute('data-zone-editor');
  const fields = editing ? ['x','y','width','height'].map(key => root.querySelector('#id_' + key)) : [];
  const bounds = () => editing ? fields.map(input => Number(input.value)) : JSON.parse(document.getElementById('zone-bounds').textContent);
  const geometry = () => {
    const w = stage.clientWidth, h = stage.clientHeight;
    const fit = Math.min(w / (video.videoWidth || 16), h / (video.videoHeight || 9));
    const mw = (video.videoWidth || 16) * fit, mh = (video.videoHeight || 9) * fit;
    return {w,h,mw,mh,left:(w-mw)/2,top:(h-mh)/2};
  };
  const draw = () => {
    const g = geometry(), ratio = devicePixelRatio || 1;
    canvas.width = g.w * ratio; canvas.height = g.h * ratio;
    ctx.setTransform(ratio,0,0,ratio,0,0);
    const [x,y,w,h] = bounds();
    ctx.fillStyle = '#38d4ab30'; ctx.strokeStyle = '#70f0c5'; ctx.lineWidth = 3;
    ctx.fillRect(g.left+x*g.mw/100,g.top+y*g.mh/100,w*g.mw/100,h*g.mh/100);
    ctx.strokeRect(g.left+x*g.mw/100,g.top+y*g.mh/100,w*g.mw/100,h*g.mh/100);
  };
  new ResizeObserver(draw).observe(stage);
  video.addEventListener('loadedmetadata', () => {
    draw();
    if (!editing) video.currentTime = Number(root.dataset.start);
    else root.querySelector('[data-zone-seek]').max = video.duration || 1;
  });
  if (!editing) return;
  const rule = root.querySelector('#id_rule');
  const threshold = root.querySelector('#id_threshold_seconds');
  let presenceThreshold = threshold.value;
  const syncRule = () => {
    const fixed = {restricted_person: '5', restricted_vehicle: '30'}[rule.value];
    if (fixed) {
      if (!threshold.readOnly) presenceThreshold = threshold.value;
      threshold.value = fixed;
    } else if (threshold.readOnly) {
      threshold.value = presenceThreshold;
    }
    threshold.readOnly = Boolean(fixed);
  };
  rule.addEventListener('change', syncRule);
  syncRule();
  fields.forEach(input => input.addEventListener('input', draw));
  const source = root.querySelector('#id_source');
  source.addEventListener('change', () => {
    if (!source.value) return;
    video.src = '/camaras/' + encodeURIComponent(source.value) + '/video/';
    root.querySelector('[data-zone-video-error]').hidden = true;
  });
  if (!source.value && source.options.length > 1) source.value = source.options[1].value;
  video.addEventListener('error', () => { root.querySelector('[data-zone-video-error]').hidden = false; });
  const play = root.querySelector('[data-zone-play]');
  play.addEventListener('click', () => {
    if (video.paused) video.play().catch(() => { root.querySelector('[data-zone-video-error]').hidden = false; });
    else video.pause();
  });
  video.addEventListener('play', () => { play.textContent = 'Ⅱ'; });
  video.addEventListener('pause', () => { play.textContent = '▶'; });
  const seek = root.querySelector('[data-zone-seek]');
  video.addEventListener('timeupdate', () => {
    seek.value = video.currentTime;
    root.querySelector('[data-zone-time]').textContent = video.currentTime.toFixed(1) + ' s';
  });
  seek.addEventListener('input', () => { video.pause(); video.currentTime = Number(seek.value); });
  let origin = null;
  const point = (event) => {
    const rect = canvas.getBoundingClientRect(), g = geometry();
    return [Math.max(0,Math.min(100,(event.clientX-rect.left-g.left)/g.mw*100)),
            Math.max(0,Math.min(100,(event.clientY-rect.top-g.top)/g.mh*100))];
  };
  canvas.addEventListener('pointerdown', event => {
    if (video.readyState < 2) return;
    video.pause(); origin = point(event); canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener('pointermove', event => {
    if (!origin) return;
    const end = point(event);
    const values = [Math.min(origin[0],end[0]),Math.min(origin[1],end[1]),Math.abs(end[0]-origin[0]),Math.abs(end[1]-origin[1])];
    fields.forEach((input,index) => { input.value = (Math.floor(values[index]*10)/10).toFixed(1); });
    draw();
  });
  ['pointerup','pointercancel'].forEach(name => canvas.addEventListener(name, () => { origin = null; }));
  draw();
});
document.querySelectorAll('[data-zone-row]').forEach(row => {
  let timer;
  const refresh = async () => {
    if (!document.hidden) {
      try {
        const response = await fetch(row.dataset.statusUrl, {cache:'no-store'});
        if (!response.ok) throw new Error();
        const data = await response.json();
        row.querySelector('[data-zone-label]').textContent = data.label;
        row.querySelector('[data-zone-detail]').textContent = data.detail;
      } catch (_) { row.querySelector('[data-zone-detail]').textContent = 'Estado no disponible'; }
    }
    timer = setTimeout(refresh,5000);
  };
  timer = setTimeout(refresh,2000);
  window.addEventListener('pagehide', () => clearTimeout(timer));
});
