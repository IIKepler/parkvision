(() => {
  const label = document.querySelector('[data-browser-engine]');
  if (!label) return;
  const tab = Array.from(crypto.getRandomValues(new Uint8Array(16)), b=>b.toString(16).padStart(2,'0')).join('');
  const mosaic = !!document.querySelector('[data-live-monitor]');
  const frames = new Map();
  let bytes = 0, retryAt = 0;
  if (mosaic) window.mosaicFrames = {
    headers: () => performance.now() >= retryAt ? {'X-Mosaic-Tab':tab} : {},
    get(key) {
      const blob = frames.get(key);
      if (blob) return blob;
      // Reopen this stream without references after eviction or a session change.
      retryAt = performance.now() + 12000;
      throw Error('Recuperando imagen de la cámara…');
    }
  };
  function remember(key, jpeg) {
    if (frames.has(key)) {
      const existing = frames.get(key);
      frames.delete(key);
      frames.set(key,existing);
      return;
    }
    frames.set(key,new Blob([jpeg],{type:'image/jpeg'}));
    bytes += jpeg.byteLength;
    while (frames.size > 12 || bytes > 16*1024*1024) {
      const oldest = frames.keys().next().value;
      bytes -= frames.get(oldest).size;
      frames.delete(oldest);
    }
  }
  let worker, ready = false, timer, version = 0, reply, owned = false, lastFrame = 0, busy = false;
  const status = text => { if (label.textContent !== text) label.textContent = text; };
  const send = payload => fetch(label.dataset.browserEngine, {
    method:'POST', headers:{'Content-Type':'application/json','X-CSRFToken':label.dataset.token},
    body:JSON.stringify({tab, mosaic, ...payload}), redirect:'error', cache:'no-store',
    keepalive:!!payload.release, signal:AbortSignal.timeout(8000)
  });
  function later(ms) {
    clearTimeout(timer);
    if (!document.hidden) timer = setTimeout(tick,ms);
  }
  function stop() {
    version++;
    frames.clear();
    bytes = 0;
    clearTimeout(timer);
    worker?.terminate();
    worker = reply = null;
    ready = false;
    if (owned) send({release:true}).catch(()=>{});
    owned = false;
  }
  function fail() {
    stop();
    status('Análisis no disponible en este navegador · Reintentando');
    later(15000);
  }
  function initialize() {
    const current = new Worker(label.dataset.worker, {type:'module'});
    worker = current;
    current.onerror = () => { if (current === worker) fail(); };
    current.onmessage = ({data}) => {
      if (current !== worker) return;
      if (data.error) return fail();
      if (data.ready) {
        ready = true;
        status('Modelo listo · ' + data.backend);
      } else {
        reply = {sequence:1, ticket:data.ticket, boxes:data.boxes};
        status('Análisis en este navegador · ' + data.backend);
      }
      later(0);
    };
    status('Preparando YOLO en este navegador…');
    current.postMessage({init:true});
  }
  async function tick() {
    if (document.hidden) return;
    if (busy) return later(100);
    busy = true;
    const seq = version, result = reply;
    try {
      const res = await send({ready,...result});
      if (seq !== version) return;
      if (result === reply) reply = null;
      if (res.status === 409) {
        owned = false;
        stop();
        status('Otra pestaña procesa las cámaras');
        return later(2500);
      }
      if (!res.ok) throw Error();
      if (res.status === 204) {
        if (ready && Date.now()-lastFrame<2400) return later(125);
        status('Esperando imágenes para analizar');
        if (worker && Date.now()-lastFrame>30000) stop();
        return later(3000);
      }
      owned = true;
      lastFrame = Date.now();
      if (res.status === 202) {
        if (!worker) initialize();
        return later(1600);
      }
      if (ready && worker) {
        const ticket = res.headers.get('X-Frame-Ticket');
        const jpeg = await res.arrayBuffer();
        if (seq !== version) return;
        if (!ticket) throw Error();
        const ref = res.headers.get('X-Mosaic-Frame');
        if (mosaic && ref) remember(ref,jpeg);
        worker.postMessage({ticket,jpeg},[jpeg]);
        timer = setTimeout(fail,10000);
      } else later(100);
    } catch {
      if (version === seq) {
        status('Análisis sin conexión · Reintentando');
        reply = null;
        later(3000);
      }
    } finally { busy = false; }
  }
  document.addEventListener('visibilitychange', () => document.hidden ? stop() : later(0));
  addEventListener('pagehide',stop);
  addEventListener('pageshow',()=>later(0));
  later(0);
})();
