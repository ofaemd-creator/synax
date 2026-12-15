const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const APPS = [
  'sites/com_index.html',
  'sites/chat_index.html',
  'sites/office.html',
  'sites/terminal_index.html',
  'sites/online_index.html',
  'sites/org_index.html',
  'sites/code_index.html',
];

const ECOSYSTEM_URLS = [
  'https://chat.synaxcode.com',
  'https://office.synaxcode.com',
  'https://terminal.synaxcode.com',
  'https://synaxcode.online',
  'https://synaxcode.org',
  'https://code.synaxcode.com',
];

for (const rel of APPS) {
  test(`${rel} follows unified SYNAX Brand Design System and has valid JS`, () => {
    const html = fs.readFileSync(path.join(__dirname, '..', rel), 'utf8');
    assert.ok(!/<html[^>]*class="dark"/.test(html), `${rel} should default to SYNAX Light Turquoise, not forced dark`);
    assert.ok(html.includes('#F7F9FA'), `${rel} missing SYNAX Light background #F7F9FA`);
    assert.ok(html.includes('#087F83'), `${rel} missing SYNAX Turquoise accent #087F83`);
    assert.ok(html.includes('Manrope'), `${rel} missing Manrope display font`);
    assert.ok(html.includes('DM Sans'), `${rel} missing DM Sans UI font`);
    assert.ok(html.includes('html.dark'), `${rel} missing Dark mode token block`);
    assert.ok(html.includes('synax_theme'), `${rel} missing synchronized synax_theme toggle`);
    for (const url of ECOSYSTEM_URLS) {
      assert.ok(html.includes(url), `${rel} missing ecosystem navigation link ${url}`);
    }
    const scripts = [];
    let pos = 0;
    while (true) {
      const start = html.indexOf('<script>', pos);
      if (start === -1) break;
      const end = html.indexOf('</script>', start + 8);
      if (end === -1) break;
      scripts.push(html.slice(start + 8, end));
      pos = end + 9;
    }
    assert.ok(scripts.length >= 1, `${rel} should contain inline scripts`);
    for (let i = 0; i < scripts.length; i++) {
      assert.doesNotThrow(() => new vm.Script(scripts[i], { filename: `${rel}#script${i}` }));
    }
  });
}
