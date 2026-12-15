import https from 'node:https';
import { pipeline } from 'node:stream';
import { currentOrigin, forgetOrigin, register } from '../lib/origin.mjs';

const publicHost = 'parkvisionia.vercel.app';
const forwarded = [
  'accept', 'accept-language', 'content-type', 'content-length', 'cookie', 'origin', 'referer',
  'user-agent', 'x-csrftoken', 'x-requested-with', 'range', 'if-range',
  'if-modified-since', 'if-none-match'
];
const agent = new https.Agent({ keepAlive: true, maxSockets: 32, timeout: 30000 });

export default async function gateway(req, res) {
  res.setHeader('Cache-Control', 'private, no-store');
  if (req.headers.host !== publicHost || !req.url.startsWith('/') || req.url.startsWith('//')) {
    res.writeHead(404).end();
    return;
  }
  const headers = { host: publicHost };
  for (const name of forwarded) {
    if (req.headers[name] !== undefined) headers[name] = req.headers[name];
  }
  const credentials = JSON.parse(Buffer.from(process.env.ORIGIN_TLS, 'base64').toString());
  const tls = {
    servername: 'origin.parkvision.internal',
    ca: credentials.ca,
    cert: credentials.cert,
    key: credentials.key,
  };
  if (req.headers['x-parkvision-ip'] !== undefined) {
    try {
      await register(req, res, tls);
    } catch (error) {
      console.error('Origin registration failed', error.code || error.name);
      res.writeHead(503).end();
    }
    return;
  }
  const hostname = await currentOrigin();
  if (!hostname) return res.writeHead(503).end();
  const upstream = https.request({
    ...tls,
    hostname,
    agent,
    method: req.method,
    path: req.url,
    headers,
    timeout: 28000
  }, response => {
    for (const [name, value] of Object.entries(response.headers)) {
      if (!['connection', 'transfer-encoding', 'keep-alive', 'server', 'cache-control'].includes(name)) {
        res.setHeader(name, value);
      }
    }
    res.writeHead(response.statusCode);
    pipeline(response, res, () => {});
  });
  upstream.on('timeout', () => upstream.destroy(new Error('Origin timeout')));
  upstream.on('error', error => {
    forgetOrigin(hostname);
    console.error('Origin unavailable', error.code || 'timeout');
    if (!res.headersSent) res.writeHead(503).end('ParkVision temporalmente fuera de servicio.');
    else res.destroy();
  });
  res.on('close', () => upstream.destroy());
  req.pipe(upstream);
}
