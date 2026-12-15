const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '../sites/com_index.html'), 'utf8');

function extractInlineScripts(doc) {
  const out = [];
  let pos = 0;
  while (true) {
    const start = doc.indexOf('<script>', pos);
    if (start === -1) break;
    const end = doc.indexOf('</script>', start + 8);
    if (end === -1) break;
    out.push(doc.slice(start + 8, end));
    pos = end + 9;
  }
  return out;
}

test('com_index.html inline JavaScript has valid syntax', () => {
  const scripts = extractInlineScripts(html);
  assert.ok(scripts.length >= 2, 'Expected theme pre-init and main inline script');
  for (const s of scripts) {
    assert.doesNotThrow(() => new vm.Script(s, { filename: 'com_index.inline.js' }));
  }
});

test('live chat screen appears above compact horizontal scrollable strips', () => {
  const chatPos = html.indexOf('id="homeChatSection"');
  const platPos = html.indexOf('id="platformsStrip"');
  const archPos = html.indexOf('id="archStrip"');
  assert.ok(chatPos > 0 && platPos > chatPos && archPos > platPos, 'Expected Chat -> Platforms Strip -> Architecture Strip order');
});

test('horizontal scrollable strips use compact thumbnail cards and preserve all 12 visuals', () => {
  assert.match(html, /\.h-strip\s*\{[\s\S]*overflow-x:\s*auto;[\s\S]*scroll-snap-type:\s*x mandatory;/);
  assert.match(html, /\.mini-thumb\s*\{[\s\S]*height:\s*92px;/);
  assert.match(html, /\.micro-thumb\s*\{[\s\S]*height:\s*76px;/);
  for (let i = 1; i <= 12; i++) {
    assert.ok(html.includes(`sculpture_${i}.jpg`), `Missing sculpture_${i}.jpg thumbnail`);
  }
});

test('homepage includes direct chat.synaxcode.com access, model selector, web/deepthink toggles, and Light/Dark theme', () => {
  assert.ok(html.includes('href="https://chat.synaxcode.com"'));
  assert.ok(html.includes('id="homeModelSelect"'));
  assert.ok(html.includes('id="homeWebBtn"'));
  assert.ok(html.includes('id="homeThinkBtn"'));
  assert.ok(html.includes('id="homeChatInput"'));
  assert.ok(html.includes('id="homeThemeBtn"'));
  assert.match(html, /--bg:\s*#F7F9FA;/);
  assert.match(html, /--accent:\s*#087F83;/);
});
