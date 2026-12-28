const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const html = fs.readFileSync(path.join(__dirname, '../sites/chat_index.html'), 'utf8');
const start = html.indexOf('    async function sendChatRequest(');
const end = html.indexOf('    async function submitChatMessage()', start);
const helper = start < 0 ? '' : html.slice(start, end);

function transport(fetch) {
  const ctx = vm.createContext({ fetch });
  vm.runInContext(helper, ctx);
  return ctx.sendChatRequest;
}

test('a failed origin is not retried on another domain with the conversation', async () => {
  let calls = 0;
  const send = transport(async () => { calls++; return { ok: false, status: 502, json: async () => ({ error: 'MODEL_UNAVAILABLE' }) }; });
  assert.equal(typeof send, 'function', 'single-origin transport is missing');
  await assert.rejects(send({ prompt: 'test' }), /MODEL_UNAVAILABLE/);
  assert.equal(calls, 1);
});

test('a valid answer returns its quota information', async () => {
  const send = transport(async (url, options) => {
    assert.equal(url, 'api.php');
    assert.equal(options.credentials, 'same-origin');
    return { ok: true, status: 200, json: async () => ({ reply: '42', quota: { remaining: 3 } }) };
  });
  assert.equal(typeof send, 'function', 'single-origin transport is missing');
  const result = await send({ prompt: 'test' });
  assert.equal(result.reply, '42');
  assert.equal(result.quota.remaining, 3);
});

test('unknown-command and quota messages are displayed without retrying', async () => {
  for (const status of [400, 429]) {
    const send = transport(async () => ({ ok: false, status, json: async () => ({ reply: 'Kullanım açıklaması' }) }));
    assert.equal(typeof send, 'function', 'single-origin transport is missing');
    assert.equal((await send({})).reply, 'Kullanım açıklaması');
  }
});

test('cancellation propagates without retrying', async () => {
  let calls = 0;
  const error = Object.assign(new Error('cancelled'), { name: 'AbortError' });
  const send = transport(async () => { calls++; throw error; });
  assert.equal(typeof send, 'function', 'single-origin transport is missing');
  await assert.rejects(send({}), /cancelled/);
  assert.equal(calls, 1);
});

test('a provider timeout displays the actionable server explanation', async () => {
  const send = transport(async () => ({ ok: false, status: 503, json: async () => ({ error: 'MODEL_UNAVAILABLE', reply: 'Yanıt süre sınırına ulaştı.' }) }));
  await assert.rejects(send({}), /Yanıt süre sınırına ulaştı/);
});
