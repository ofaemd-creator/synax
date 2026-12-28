const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');

const read = (p) => fs.readFileSync(path.join(__dirname, '..', p), 'utf8');
const PAGES = ['chat', 'code', 'com', 'online'].map((p) => `sites/${p}_index.html`);

test('every page that renders markdown uses the same pinned, safe setup', () => {
  const blocks = PAGES.map((p) => read(p).match(/<script src="[^"]*marked@15\.0\.12[^>]*integrity="sha384-[^>]*><\/script>\s*<script id="synax-guvenli-markdown">([\s\S]*?)<\/script>/));
  blocks.forEach((b, i) => assert.ok(b, PAGES[i]));
  assert.equal(new Set(blocks.map((b) => b[1])).size, 1);

  let hook, renderer;
  const marked = { use: (o) => { hook = o.walkTokens; renderer = o.renderer; } };
  new Function('window', 'marked', blocks[0][1])({ marked }, marked);
  const run = (t) => (hook(t), t);
  assert.equal(run({ type: 'html', raw: '<img src=x onerror=a()>' }).text, '&lt;img src=x onerror=a()&gt;');
  assert.equal(run({ type: 'html', raw: '<br/>', text: '<br/>' }).text, '<br/>');
  assert.equal(run({ type: 'text', escaped: true, text: '<img/src=x>' }).escaped, false);
  assert.equal(renderer.image({ href: 'https://a.b/"c', text: 'a" onerror="x()' }), '<img src="https://a.b/&quot;c" alt="a&quot; onerror=&quot;x()">');
  for (const bad of ['javascript:a()', ' JavaScript:a()', 'javascript&#58;a()', 'data:text/html,x', 'data:image/svg+xml;base64,x']) {
    assert.equal(run({ type: 'link', href: bad }).href, '#', bad);
  }
  for (const u of ['https://evil.test/?q=sir', 'https://image.pollinations.ai.evil.test/x', 'https://image.pollinations.ai@evil.test/x', '//evil.test/x', '/\\\\evil.test/x']) assert.equal(run({ type: 'image', href: u }).type, 'link', u);
  for (const u of ['https://image.pollinations.ai/prompt/x', 'data:image/png;base64,x', 'data:image/svg+xml;base64,x', '/assets/a.png', 'https://synaxcode.com/a.png']) { const t = run({ type: 'image', href: u }); assert.deepEqual([t.type, t.href], ['image', u]); }
  for (const ok of ['https://a.b/c', '#x', '/y', 'mailto:a@b.c']) assert.equal(run({ type: 'link', href: ok }).href, ok);
});

test('chat inline handlers never receive raw encodeURIComponent output', () => {
  const html = read('sites/chat_index.html');
  assert.doesNotMatch(html, /onclick="[^"]*'\$\{encodeURIComponent/);
  const encJs = new Function(html.match(/function encJs\(str\) \{[\s\S]*?\n    \}/)[0] + '; return encJs;')();
  const evil = "');alert(1);('";
  assert.ok(!encJs(evil).includes("'"));
  assert.equal(decodeURIComponent(encJs(evil)), evil);
});

test('generated pages open in a sandbox and the founder token never enters a URL', () => {
  assert.match(read('sites/chat_index.html'), /new Blob\(\[sandboxedPage\(html\)\]/);
  assert.match(read('sites/online_index.html'), /sandbox="allow-scripts allow-forms allow-modals" srcdoc=/);
  assert.doesNotMatch(read('sites/synax_os_bar.js'), /svt=" \+/);
});

test('user supplied URLs cannot reach internal addresses', () => {
  const api = read('sites/api.php');
  const fns = api.slice(api.indexOf('function synax_public_ip'), api.indexOf('/**\n * Parallel Multi-Engine'));
  assert.match(api, /\$raw = http_get_user_url\(\$u, 5\)/);
  const out = execFileSync('php', ['-r', `${fns}
    foreach (['127.0.0.1','10.1.2.3','169.254.169.254','100.64.0.1','192.168.1.1','0.0.0.0','224.0.0.1','localhost','::1','8.8.8.8'] as $h) echo synax_public_ip($h) === '' ? 0 : 1;
    foreach (['http://127.0.0.1/','file:///etc/passwd','gopher://8.8.8.8/','http://8.8.8.8:22/','http://a@8.8.8.8/'] as $u) echo http_get_user_url($u) === '' ? 0 : 1;`]).toString();
  assert.equal(out, '0000000001' + '00000');
});
