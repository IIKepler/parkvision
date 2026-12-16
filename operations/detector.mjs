// Dedicated worker. Only the detector runs here, never camera credentials or zone rules.
import * as ort from './ort.webgpu.min.mjs';

const runtime = 'ort-wasm-simd-threaded.asyncify';
const classes = [0, 2, 3, 5, 7];
const canvas = new OffscreenCanvas(640, 640);
const context = canvas.getContext('2d', {willReadFrequently: true});
let session, model, backend;

async function verified(bytes, expected) {
  const hash = await crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(hash), x => x.toString(16).padStart(2, '0')).join('') === expected;
}

async function binary(file, expected) {
  const key = new URL(file + '?hash=' + expected, self.location.href).href;
  let cache;
  try {
    cache = await caches.open('parkvision-detector-v1');
    const cached = await cache.match(key);
    if (cached) {
      const bytes = await cached.arrayBuffer();
      if (await verified(bytes, expected)) return new Uint8Array(bytes);
    }
  } catch { /* Storage may be disabled. */ }
  let size, received = 0;
  const chunks = [];
  for (let part = 0; part < 32; part++) {
    const response = await fetch(file + '?part=' + part, {redirect:'error'});
    if (!response.ok) throw Error('Descarga del detector incompleta');
    size = Number(response.headers.get('X-File-Size'));
    const chunk = await response.arrayBuffer();
    chunks.push(chunk);
    received += chunk.byteLength;
    if (received >= size) break;
  }
  const bytes = await new Blob(chunks).arrayBuffer();
  if (received !== size || !await verified(bytes, expected)) throw Error('Archivo de análisis inválido');
  try { await cache?.put(key, new Response(bytes)); } catch { /* Memory-only session. */ }
  return new Uint8Array(bytes);
}

async function initialize() {
  ort.env.logLevel = "error";
  ort.env.wasm.numThreads = 1;
  ort.env.wasm.proxy = false;
  ort.env.wasm.wasmPaths = {mjs:new URL(runtime + '.mjs', self.location.href).href};
  [model, ort.env.wasm.wasmBinary] = await Promise.all([
    binary('yolo26s.onnx', '315a7a5f078dadab44da75580189de13b5735d6692a07cfb725d42b3b57ffa94'),
    binary(runtime + '.wasm', 'babec0bbddb6d3082623b99b7e1391b75e0729bcca076ff8424d7753af97fada')
  ]);
  if (!self.location.search.includes("cpu=1") && navigator.gpu && await navigator.gpu.requestAdapter().catch(() => null)) {
    try {
      session = await ort.InferenceSession.create(model, {executionProviders:['webgpu']});
      backend = 'WebGPU';
    } catch { /* Browser CPU fallback only. */ }
  }
  if (!session) await useCPU();
  (await run(new Float32Array(3 * 640 * 640), 640, 640)).dispose();
  postMessage({ready:true, backend});
}

async function useCPU() {
  session = await ort.InferenceSession.create(model, {executionProviders:['wasm']});
  backend = 'WebAssembly';
}

function overlap(a, b) {
  const w = Math.max(0, Math.min(a[2],b[2])-Math.max(a[0],b[0]));
  const h = Math.max(0, Math.min(a[3],b[3])-Math.max(a[1],b[1]));
  const area = x => (x[2]-x[0])*(x[3]-x[1]);
  return w*h/(area(a)+area(b)-w*h);
}

function decode(tensor, width, height, left, top) {
  const {dims, data} = tensor;
  if (dims.length !== 3 || dims[1] !== 84) throw Error('Formato ONNX inesperado');
  const n = dims[2], candidates = [];
  for (let i=0;i<n;i++) {
    let score = 0.35, id = -1;
    for (let k=0;k<80;k++) {
      const v = data[(4+k)*n+i];
      if (v > score) { score = v; id = k; }
    }
    if (!classes.includes(id)) continue;
    const x = data[i]-left, y = data[n+i]-top, w = data[n*2+i]/2, h = data[n*3+i]/2;
    if (w<=0 || h<=0) continue;
    candidates.push({class_id:id, confidence:score, xyxy:[(x-w)/width,(y-h)/height,(x+w)/width,(y+h)/height]});
  }
  const kept = [];
  for (const box of candidates.sort((a,b)=>b.confidence-a.confidence)) {
    if (!kept.some(other => other.class_id===box.class_id && overlap(box.xyxy,other.xyxy)>0.7)) kept.push(box);
    if (kept.length===100) break;
  }
  return kept.map(b => ({...b,xyxy:b.xyxy.map(v=>Math.max(0,Math.min(1,v)))}));
}

async function run(rgb, h, w) {
  const input = new ort.Tensor('float32',rgb,[1,3,h,w]);
  try {
    const result = await session.run({[session.inputNames[0]]:input});
    return result[session.outputNames[0]];
  } catch (error) {
    if (backend !== 'WebGPU') throw error;
    await session.release().catch(()=>{});
    await useCPU();
    return run(rgb,h,w);
  } finally { input.dispose(); }
}

async function detect(jpeg) {
  const image = await createImageBitmap(new Blob([jpeg],{type:'image/jpeg'}));
  const scale = 640/Math.max(image.width,image.height);
  const width = image.width*scale, height = image.height*scale;
  const rw = Math.max(1,Math.round(width)), rh = Math.max(1,Math.round(height));
  const w = Math.ceil(rw/32)*32, h = Math.ceil(rh/32)*32;
  const left = Math.floor((w-rw)/2), top = Math.floor((h-rh)/2);
  context.fillStyle = '#727272';
  context.fillRect(0,0,w,h);
  context.drawImage(image,left,top,rw,rh);
  image.close();
  const rgba = context.getImageData(0,0,w,h).data;
  const n = w*h, rgb = new Float32Array(n*3);
  for (let i=0;i<n;i++) {
    rgb[i]=rgba[i*4]/255;
    rgb[n+i]=rgba[i*4+1]/255;
    rgb[n*2+i]=rgba[i*4+2]/255;
  }
  const output = await run(rgb,h,w);
  try { return decode(output,width,height,left,top); }
  finally { output.dispose(); }
}

self.onmessage = async ({data}) => {
  try {
    if (data.init) return await initialize();
    postMessage({ticket:data.ticket, boxes:await detect(data.jpeg), backend});
  } catch (error) {
    console.error('ONNX', error.message);
    postMessage({error:true});
  }
};
