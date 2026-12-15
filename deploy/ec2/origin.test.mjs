import test from 'node:test';
import { createRequire } from 'node:module';
import assert from 'node:assert/strict';
import { generateKeyPairSync, sign } from 'node:crypto';
import { validNotice, currentOrigin, forgetOrigin } from '../vercel/lib/origin.mjs';

test('Acepta solo avisos firmados recientes para la dirección indicada', () => {
  const pair = generateKeyPairSync('ed25519');
  const key = pair.publicKey.export({type:'spki',format:'der'}).toString('base64');
  const stamp = Math.floor(Date.now()/1000);
  const ip = '192.0.2.5';
  const msg = Buffer.from(`parkvisionia:v1:${stamp}:${ip}`);
  const sig = sign(null, msg, pair.privateKey).toString('base64');
  assert(validNotice(ip,stamp,sig,key));
  assert(!validNotice('192.0.2.6',stamp,sig,key));
  assert(!validNotice(ip,stamp,sig,key,Date.now()+100000));
  assert(!validNotice(ip,stamp,'bad',key));
});

test('Lee la IP nueva al caducar la caché o fallar la conexión', async t => {
  process.env.BLOB_READ_WRITE_TOKEN = 'vercel_blob_rw_example_test';
  process.env.ORIGIN_IP = '192.0.2.1';
  let ip = '192.0.2.2';
  let now = Date.now();
  t.mock.method(Date, 'now', () => now);
  const { MockAgent, setGlobalDispatcher, getGlobalDispatcher } =
    createRequire(new URL('../vercel/package.json', import.meta.url))('undici');
  const previous = getGlobalDispatcher();
  const agent = new MockAgent();
  agent.disableNetConnect();
  setGlobalDispatcher(agent);
  t.after(async () => { setGlobalDispatcher(previous); await agent.close(); });
  agent.get('https://example.private.blob.vercel-storage.com')
    .intercept({path:'/ec2-origin.json?cache=0'}).reply(200, () => JSON.stringify({ip})).persist();
  assert.equal(await currentOrigin(),ip);
  ip = '192.0.2.3';
  now += 61000;
  assert.equal(await currentOrigin(),ip);
  forgetOrigin(ip);
  ip = '192.0.2.4';
  assert.equal(await currentOrigin(),ip);
});
