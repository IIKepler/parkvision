// A bounded sequence of [JSON header + LF + exactly N bytes] per camera.
window.liveResponses = async function* (url, controller) {
  const target = new URL(url);
  const sent = performance.now();
  const fallback = window.liveResponses.retryAt > sent || !window.ReadableStream;
  if (!fallback) target.searchParams.set('stream', '1');
  else if (window.ReadableStream && target.searchParams.has('analysis')) {
    // Keep the channel metadata inside the body even if a proxy buffers streams.
    target.searchParams.set('stream', 'once');
  }
  let timer;
  function watchdog() {
    clearTimeout(timer);
    timer = setTimeout(() => {
      if (!fallback) window.liveResponses.retryAt = performance.now() + 60000;
      controller.abort();
    }, 5000);
  }
  watchdog();
  try {
    const headers = window.mosaicFrames?.headers();
    const response = await fetch(target, {signal: controller.signal, cache:'no-store', headers});
    if (!response.ok || response.redirected) throw Error('No se pudo consultar la cámara.');
    if (response.headers.get('Content-Type') !== 'application/x-parkvision') {
      yield [response, sent];
      return;
    }
    const reader = response.body.getReader(), decoder = new TextDecoder();
    let buffer = new Uint8Array(), offset = 0;
    async function refill() {
      if (offset < buffer.length) return true;
      const {value, done} = await reader.read();
      if (done) return false;
      buffer = value;
      offset = 0;
      return true;
    }
    while (await refill()) {
      let line = '';
      while (true) {
        const end = buffer.indexOf(10, offset);
        line += decoder.decode(buffer.subarray(offset, end < 0 ? buffer.length : end));
        if (line.length > 8192) throw Error('Cabecera demasiado grande.');
        if (end >= 0) { offset = end + 1; break; }
        offset = buffer.length;
        if (!await refill()) throw Error('Cabecera incompleta.');
      }
      const [elapsed, status, headers, size] = JSON.parse(line);
      if (!Number.isSafeInteger(size) || size < 0 || size > 5*1024*1024) throw Error('Imagen inválida.');
      const bytes = new Uint8Array(size);
      for (let pos=0; pos<size;) {
        if (!await refill()) throw Error('Imagen incompleta.');
        const n = Math.min(size-pos, buffer.length-offset);
        bytes.set(buffer.subarray(offset,offset+n),pos);
        offset += n;
        pos += n;
      }
      watchdog();
      yield [new Response(size ? bytes : null, {status,headers}), Math.min(performance.now(), sent+elapsed)];
    }
  } finally {
    clearTimeout(timer);
    controller.abort();
  }
};
