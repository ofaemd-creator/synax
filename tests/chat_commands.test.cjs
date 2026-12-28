const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '../sites/chat_index.html'), 'utf8');
const source = html.slice(html.indexOf('    const SLASH_COMMANDS = ['), html.indexOf('    function renderSkillsAccordion()'));

function composer(value) {
  const hidden = new Set();
  const input = { value, style: {}, scrollHeight: 30, focus() {} };
  const menu = { innerHTML: '', classList: { contains: x => hidden.has(x), add: x => hidden.add(x), remove: x => hidden.delete(x) } };
  let sent = 0;
  const ctx = vm.createContext({
    document: { getElementById: id => ({ chatInputBox: input, slashCommandMenu: menu }[id] || null) },
    escapeHtml: x => x,
    submitChatMessage: () => { sent++; },
  });
  vm.runInContext(source, ctx);
  vm.runInContext('handleComposerInput(document.getElementById("chatInputBox"))', ctx);
  function key(key, extra = {}) {
    ctx.event = { key, shiftKey: false, preventDefault() {}, ...extra };
    vm.runInContext('handleComposerKeydown(event)', ctx);
  }
  return { ctx, input, menu, key, sent: () => sent };
}

test('clicking a slash command keeps the actual command for server dispatch', () => {
  const ui = composer('/k');
  vm.runInContext('applySlashCommand("/kod")', ui.ctx);
  assert.equal(ui.input.value, '/kod ');
});

test('Enter accepts a matching command instead of sending a partial prefix', () => {
  const ui = composer('/we');
  ui.key('Enter');
  assert.equal(ui.input.value, '/web ');
  assert.equal(ui.sent(), 0);
});

test('ArrowDown chooses the next command and Enter applies it', () => {
  const ui = composer('/');
  ui.key('ArrowDown');
  ui.key('Enter');
  assert.equal(ui.input.value, '/q1 ');
  assert.equal(ui.sent(), 0);
});

test('IME composition Enter does not send the unfinished message', () => {
  const ui = composer('Türkçe metin');
  ui.key('Enter', { isComposing: true });
  assert.equal(ui.sent(), 0);
});

test('a complete command with arguments submits normally', () => {
  const ui = composer('/web güncel araştırma');
  ui.key('Enter');
  assert.equal(ui.sent(), 1);
});

test('Shift+Enter preserves a multiline message', () => {
  const ui = composer('Birinci satır');
  ui.key('Enter', { shiftKey: true });
  assert.equal(ui.sent(), 0);
});
