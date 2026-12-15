const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const htmlPath = path.join(__dirname, '../sites/chat_index.html');
const html = fs.readFileSync(htmlPath, 'utf8');

function extractMainScript(doc) {
  const scripts = [];
  let pos = 0;
  while (true) {
    const start = doc.indexOf('<script>', pos);
    if (start === -1) break;
    const end = doc.indexOf('</script>', start + 8);
    if (end === -1) break;
    scripts.push(doc.slice(start + 8, end));
    pos = end + 9;
  }
  assert.ok(scripts.length >= 2, 'Expected theme pre-init and main inline scripts');
  return scripts[scripts.length - 1];
}

test('inline JavaScript has valid syntax', () => {
  const script = extractMainScript(html);
  assert.doesNotThrow(() => new vm.Script(script, { filename: 'chat_index.inline.js' }));
});

test('SYNAX Light Turquoise tokens and Dark mode toggle are present', () => {
  assert.match(html, /--bg:\s*#F7F9FA;/);
  assert.match(html, /--accent:\s*#087F83;/);
  assert.match(html, /html\.dark\s*\{/);
  assert.match(html, /id="themeToggleBtn"/);
  assert.ok(!/<html[^>]*class="dark"/.test(html), 'Default theme should be Light Turquoise, not hardcoded dark');
});

test('5-platform Pro UI elements exist in chat_index.html', () => {
  const requiredIds = [
    'projectsStrip',
    'activeProjectBar',
    'localMemoryModal',
    'localMemoryCountBadge',
    'projectModal',
    'attachedFilesQueue',
    'artifactCanvasEditor',
    'canvasModeEditBtn',
    'canvasModePrevBtn',
    'canvasModeCodeBtn',
    'canvasStatsLabel',
    'canvasTypeBadge'
  ];
  for (const id of requiredIds) {
    assert.ok(html.includes(`id="${id}"`), `Missing element id="${id}"`);
  }
});

test('detectArtifactType & extractPrimaryArtifact recognize HTML, SVG, Mermaid and MD', () => {
  const start = html.indexOf('    function detectArtifactType(');
  const end = html.indexOf('    function updateCanvasStats(', start);
  const extractStart = html.indexOf('    function extractPrimaryArtifact(');
  const extractEnd = html.indexOf('    function formatRichMarkdown(', extractStart);
  assert.ok(start > 0 && end > start, 'detectArtifactType slice missing');
  assert.ok(extractStart > 0 && extractEnd > extractStart, 'extractPrimaryArtifact slice missing');

  const ctx = vm.createContext({});
  vm.runInContext(html.slice(start, end) + '\n' + html.slice(extractStart, extractEnd), ctx);

  assert.equal(ctx.detectArtifactType('<!DOCTYPE html><html><body>Hi</body></html>', 'demo.html'), 'HTML');
  assert.equal(ctx.detectArtifactType('<svg viewBox="0 0 100 100"></svg>', 'chart.svg'), 'SVG');
  assert.equal(ctx.detectArtifactType('flowchart TD\n  A-->B', 'flow.mmd'), 'MERMAID');
  assert.equal(ctx.detectArtifactType('# Başlık\nParagraf', 'not.md'), 'MD');

  const mdWithHtml = 'İşte kod:\n```html\n<!DOCTYPE html>\n<html>\n<body>\n  <h1>Merhaba SYNAX Studio Canlı Artifact Testi</h1>\n  <p>Bu blok 80 karakterden uzun olduğu için otomatik algılanmalı.</p>\n</body>\n</html>\n```';
  const art = ctx.extractPrimaryArtifact(mdWithHtml);
  assert.ok(art, 'Should detect HTML artifact');
  assert.equal(art.lang, 'HTML');
  assert.equal(art.isLive, true);
});

test('buildCombinedSystemPrompt merges active project instruction, enabled memories, and custom prompt', () => {
  const start = html.indexOf('    function buildCombinedSystemPrompt(');
  const end = html.indexOf('    let cloudSyncTimer =', start);
  assert.ok(start > 0 && end > start, 'buildCombinedSystemPrompt slice missing');

  const ctx = vm.createContext({
    getActiveProject: () => ({ id: 'proj-klinik', name: 'Klinik', instruction: 'Kılavuza dayalı yanıt ver.' }),
    localMemoryItems: [
      { id: '1', text: 'Acil tıp uzmanıyım.', enabled: true },
      { id: '2', text: 'Bu devre dışı.', enabled: false }
    ]
  });
  vm.runInContext(html.slice(start, end), ctx);

  const combined = ctx.buildCombinedSystemPrompt('Kısa özetle.');
  assert.match(combined, /\[AKTİF PROJE: Klinik\]/);
  assert.match(combined, /Kılavuza dayalı yanıt ver\./);
  assert.match(combined, /Acil tıp uzmanıyım\./);
  assert.ok(!combined.includes('Bu devre dışı.'), 'Disabled memory must not be injected');
  assert.match(combined, /Kısa özetle\./);
});

test('switchMessageVersion & forkThreadFromMessage preserve history and branch cleanly', () => {
  const start = html.indexOf('    function switchMessageVersion(');
  const end = html.indexOf('    function renderActiveThreadMessages(', start);
  assert.ok(start > 0 && end > start, 'branching helpers slice missing');

  const thread = {
    id: 'th-1',
    title: 'Deneme',
    projectId: 'proj-akademi',
    messages: [
      { role: 'user', content: 'Soru' },
      {
        role: 'assistant',
        content: 'Yanıt v2',
        model: 'SYNAX',
        activeVersion: 1,
        versions: [
          { content: 'Yanıt v1', model: 'SYNAX', sources: [], thinking: [], follow_ups: [], activated_skills: [], latency_ms: 400 },
          { content: 'Yanıt v2', model: 'SYNAX', sources: [], thinking: [], follow_ups: [], activated_skills: [], latency_ms: 350 }
        ]
      }
    ]
  };
  const threads = [thread];
  let activeThreadId = 'th-1';
  const ctx = vm.createContext({
    threads,
    activeThreadId,
    getActiveThread: () => threads.find(t => t.id === ctx.activeThreadId),
    saveThreads: () => {},
    renderThreadsSidebar: () => {},
    renderActiveThreadMessages: () => {},
    showToast: () => {}
  });
  vm.runInContext(html.slice(start, end), ctx);

  ctx.switchMessageVersion(1, -1);
  assert.equal(thread.messages[1].content, 'Yanıt v1');
  assert.equal(thread.messages[1].activeVersion, 0);

  ctx.forkThreadFromMessage(1);
  assert.equal(ctx.threads.length, 2);
  assert.match(ctx.threads[0].title, /^🌿 /);
  assert.equal(ctx.threads[0].projectId, 'proj-akademi');
  assert.equal(ctx.threads[0].messages.length, 2);
});

test('SYNAX 3.0 Audio Studio & Image Fallback helpers work cleanly', () => {
  assert.ok(html.includes("cleanLang === 'SYNAX-SOUND'"), 'SYNAX-SOUND renderer missing');
  assert.ok(html.includes("cleanLang === 'SYNAX-PODCAST'"), 'SYNAX-PODCAST renderer missing');
  assert.ok(html.includes('image.pollinations.ai/prompt/'), 'Pollinations fallback missing in sxRunClientFlux');

  const wavStart = html.indexOf('    function sxEncodeWavFromBuffer(');
  const wavEnd = html.indexOf('    async function sxSynthSoundCard(', wavStart);
  assert.ok(wavStart > 0 && wavEnd > wavStart, 'sxEncodeWavFromBuffer slice missing');

  const voiceStart = html.indexOf('    function sxPickBestTurkishVoice(');
  const voiceEnd = html.indexOf('    function sxPlayAudioCard(', voiceStart);
  assert.ok(voiceStart > 0 && voiceEnd > voiceStart, 'sxPickBestTurkishVoice slice missing');

  const ctx = vm.createContext({
    Blob: class FakeBlob {
      constructor(parts, opts) {
        this.parts = parts;
        this.type = opts && opts.type;
        this.size = parts.reduce((a, p) => a + p.byteLength, 0);
      }
    },
    window: {
      speechSynthesis: {
        getVoices: () => [
          { name: 'Generic Robotic', lang: 'tr-TR' },
          { name: 'Microsoft Emel Online (Natural) - Turkish', lang: 'tr-TR' },
          { name: 'Microsoft Ahmet Online (Natural) - Turkish', lang: 'tr-TR' }
        ]
      }
    }
  });
  vm.runInContext(html.slice(wavStart, wavEnd) + '\n' + html.slice(voiceStart, voiceEnd), ctx);

  const fakeAudioBuf = {
    numberOfChannels: 2,
    sampleRate: 44100,
    length: 100,
    getChannelData: () => new Float32Array(100)
  };
  const wavBlob = ctx.sxEncodeWavFromBuffer(fakeAudioBuf);
  assert.equal(wavBlob.type, 'audio/wav');
  assert.equal(wavBlob.size, 44 + 100 * 2 * 2);

  assert.equal(ctx.sxPickBestTurkishVoice('female').name, 'Microsoft Emel Online (Natural) - Turkish');
  assert.equal(ctx.sxPickBestTurkishVoice('male').name, 'Microsoft Ahmet Online (Natural) - Turkish');
});

test('SYNAX-Nano 1.0 model option and tier badge exist in chat_index.html', () => {
  assert.ok(html.includes('<option value="synax-nano">SYNAX-Nano 1.0'), 'synax-nano option missing');
  assert.ok(html.includes("'synax-nano':"), 'synax-nano description missing');
  assert.ok(html.includes('id="modelTierBadge"'), 'modelTierBadge missing');
});

test('Founder can select more than 3 skills and select all at once', () => {
  assert.ok(html.includes('id="skillHubSelectAllBtn"'), 'skillHubSelectAllBtn missing');
  assert.ok(html.includes('!founderToken && activeSkillIds.size >= 3'), 'founder bypass on 3-skill limit missing');
  assert.ok(html.includes('function selectAllActiveSkills()'), 'selectAllActiveSkills missing');
});
