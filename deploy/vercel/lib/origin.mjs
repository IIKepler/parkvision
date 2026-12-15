import { verify } from 'node:crypto';
import { isIPv4 } from 'node:net';
import https from 'node:https';
import { get, put } from '@vercel/blob';

const path = 'ec2-origin.json';
let cache, reading;

export function validNotice(ip, timestamp, signature, publicKey, now = Date.now()) {
  if (!isIPv4(ip) || !/^\d{10}$/.test(timestamp) ||
      Math.abs(now - Number(timestamp) * 1000) > 90000 ||
      !/^[A-Za-z0-9+/]{86}==$/.test(signature)) return false;
  return verify(null, Buffer.from(`parkvisionia:v1:${timestamp}:${ip}`),
    { key: Buffer.from(publicKey, 'base64'), format: 'der', type: 'spki' },
    Buffer.from(signature, 'base64'));
}

async function read() {
  const result = await get(path, { access: 'private', useCache: false,
    abortSignal: AbortSignal.timeout(4000) });
  if (!result) return null;
  const { ip } = await new Response(result.stream).json();
  if (!isIPv4(ip)) throw new Error('Invalid origin');
  return ip;
}

export async function currentOrigin() {
  if (cache?.expires > Date.now()) return cache.ip;
  if (!reading) {
    reading = read().then(ip => {
      cache = { ip: ip || process.env.ORIGIN_IP, expires: Date.now() + 60000 };
      return cache.ip;
    }).catch(() => {
      console.error('Origin registry unavailable');
      cache = { ip: cache?.ip || process.env.ORIGIN_IP, expires: Date.now() + 10000 };
      return cache.ip;
    }).finally(() => { reading = undefined; });
  }
  return reading;
}

export function forgetOrigin(ip) {
  if (cache?.ip === ip) cache.expires = 0;
}

export async function register(req, res, tls) {
  const ip = req.headers['x-parkvision-ip'];
  const timestamp = req.headers['x-parkvision-time'];
  const signature = req.headers['x-parkvision-signature'];
  if (req.method !== 'POST' || !validNotice(ip, timestamp, signature, process.env.ORIGIN_PUBLIC_KEY)) {
    return res.writeHead(403).end();
  }
  // Only accept a server presenting our private CA's origin certificate and a working login.
  await new Promise((resolve, reject) => {
    https.get({ ...tls, hostname: ip, path: '/acceso/', headers: { host: 'parkvisionia.vercel.app' },
      signal: AbortSignal.timeout(7000) }, response => {
      response.resume();
      if (response.statusCode === 200) resolve();
      else reject(new Error('Unhealthy origin'));
    }).on('error', reject);
  });
  if (await read() !== ip) {
    await put(path, JSON.stringify({ ip }), { access: 'private', addRandomSuffix: false,
      allowOverwrite: true, contentType: 'application/json', abortSignal: AbortSignal.timeout(5000) });
    if (await read() !== ip) throw new Error('Registration failed');
  }
  cache = { ip, expires: Date.now() + 60000 };
  res.writeHead(204, { 'X-ParkVision-Registered': 'yes' }).end();
}
