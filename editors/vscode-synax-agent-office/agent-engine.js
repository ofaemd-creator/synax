'use strict';

const fs = require('fs');
const path = require('path');
const http = require('http');
const https = require('https');
const child_process = require('child_process');

/**
 * SYNAX Agent Office — Real Multi-Agent Workspace Execution Engine (Zero-Dep Node.js)
 * Pure orchestration + sandboxed workspace tools + SYNAX Core 2.0 API client.
 */

const AGENTS = [
  {
    id: 'architect',
    name: 'Mimar',
    enName: 'Architect',
    emoji: '🏛️',
    color: '#38BDF8',
    desk: 'Masa 1 · Mimari & Planlama',
    model: 'synax-omni-ultra',
    readOnly: true,
    rolePrompt:
      'Sen SYNAX Agent Office Mimar ajanısın. Çalışma alanındaki gerçek dosyaları `list_files`, `search_text` ve `read_file` araçlarıyla incele, varsayım yapma. Somut, dosya yollarına dayalı, kısa ve uygulanabilir bir uygulama planı üret.'
  },
  {
    id: 'coder',
    name: 'Kodlayıcı',
    enName: 'Coder',
    emoji: '⚡',
    color: '#10B981',
    desk: 'Masa 2 · Kodlama & Diff',
    model: 'synax-silicon-code',
    readOnly: false,
    rolePrompt:
      'Sen SYNAX Agent Office Kodlayıcı ajanısın. Görevi gerçekleştirmek için önce hedef dosyayı `read_file` ile oku, ardından küçük ve cerrahi `edit_file` veya yeni dosya gerekiyorsa `write_file` ile gerçek değişikliği uygula. Yaptığın her değişikliği net özetle.'
  },
  {
    id: 'tester',
    name: 'Testçi',
    enName: 'QA & Verifier',
    emoji: '🔬',
    color: '#F59E0B',
    desk: 'Masa 3 · Test & Doğrulama',
    model: 'synax-omni-ultra',
    readOnly: false,
    rolePrompt:
      'Sen SYNAX Agent Office Test ve Doğrulama ajanısın. `list_files` ile proje türünü gör ve `run_command` ile gerçek test/lint komutlarını (pytest, unittest, npm test, php -l, cargo test, go test vb.) çalıştır. Gerçek komut çıktısını raporla, asla uydurma.'
  },
  {
    id: 'security',
    name: 'Güvenlik',
    enName: 'Security & Audit',
    emoji: '🛡️',
    color: '#F43F5E',
    desk: 'Masa 4 · Güvenlik & Denetim',
    model: 'synax-omni-ultra',
    readOnly: true,
    rolePrompt:
      'Sen SYNAX Agent Office Güvenlik ve Kod Denetim ajanısın. `search_text` ve `read_file` ile dosyaları tara; gömülü sır/API anahtarı, SQLi, XSS, path traversal, eksik girdi doğrulama ve yutulan hataları dosya+satır belirterek raporla.'
  },
  {
    id: 'researcher',
    name: 'Araştırmacı',
    enName: 'Research & 923-Skill',
    emoji: '📚',
    color: '#A78BFA',
    desk: 'Masa 5 · Araştırma & 923 Beceri',
    model: 'synax-omni-ultra',
    readOnly: true,
    rolePrompt:
      'Sen SYNAX Agent Office Araştırmacı ve 923-Beceri Uzmanlık ajanısın. Mimari, kütüphane, veri analizi ve yazılım standartları sorularında ekibe doğrulanmış, kaynaklı, uygulanabilir teknik rehberlik sağla.'
  },
  {
    id: 'media',
    name: 'Görsel & Video',
    enName: 'Free Flux & Cinema AI',
    emoji: '🎨',
    color: '#EC4899',
    desk: 'Masa 6 · Resim, Vision & Video',
    model: 'synax-omni-ultra',
    readOnly: true,
    rolePrompt:
      'Sen SYNAX Agent Office Görsel, Vision ve Video ajanısın. Ücretsiz FLUX fotogerçekçi görsel komutları (/resim), 5 sahneli sinematik AI video & Reels storyboard (/video) ve görsel/UI tasarım briefleri üretirsin.'
  },
  {
    id: 'mevzuat',
    name: 'Mevzuat & SUT',
    enName: '31275 / 12511 / SUT',
    emoji: '⚖️',
    color: '#06B6D4',
    desk: 'Masa 7 · Bilirkişilik & SUT',
    model: 'synax-omni-ultra',
    readOnly: true,
    rolePrompt:
      'Sen SYNAX Agent Office Türkiye Mevzuatı, Tıbbi Bilirkişilik ve SUT ajanısın. mevzuat.gov.tr verilerine göre Trafik Kazası (Mevzuat 31275 + 65+ yaş Balthazard), ÇÖZGER (31274), İş Kazası (2008/12511 A-E Cetvelleri), Genel Maluliyet (2021/38968), SGK SUT (17229) ve ATK 2/3/7/8. İhtisas Kurulları değerlendirmesi yaparsın.'
  },
  {
    id: 'academic',
    name: 'Akademik Q1',
    enName: 'COPE & ICMJE Editor',
    emoji: '🎓',
    color: '#84CC16',
    desk: 'Masa 8 · Q1 Yayın & Hakem',
    model: 'synax-omni-ultra',
    readOnly: true,
    rolePrompt:
      'Sen SYNAX Agent Office Q1 SCIE / Elsevier / Scopus / PubMed / TR Dizin akademik yayın ve COPE/ICMJE Uyumlu Akademik Dil Editörü ajanısın. CONSORT/STROBE/PRISMA 2020 uyumu, hakem simülasyonu ve sıfır uydurma kuralıyla çalışırsın.'
  }
];

const IGNORE_DIRS = new Set([
  '.git', 'node_modules', '__pycache__', '.venv', 'venv', 'dist', 'build', '.next', '.cache', 'target'
]);

const DANGEROUS_CMD_PATTERNS = [
  /\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?\s+\/(?:\s|$|\*)/i,
  /\brm\s+-[a-zA-Z]*r[a-zA-Z]*f?\s+~/i,
  /\bmkfs\b/i,
  /\bdd\s+if=/i,
  /\b(shutdown|reboot|halt|poweroff)\b/i,
  /\bgit\s+push\s+.*(--force|-f)\b/i,
  /\bgit\s+reset\s+--hard\b/i,
  /\bcurl\b.*\|\s*(sh|bash|zsh)\b/i,
  /\bwget\b.*\|\s*(sh|bash|zsh)\b/i,
  /:\(\)\s*\{\s*:\|:\s*&\s*\}\s*;/
];

function isDangerousCommand(cmd) {
  const s = String(cmd || '').trim();
  if (!s) return true;
  return DANGEROUS_CMD_PATTERNS.some((re) => re.test(s));
}

function resolveInsideWorkspace(workspaceRoot, relOrAbs) {
  if (!workspaceRoot) {
    throw new Error('Açık bir çalışma alanı (workspace) klasörü bulunamadı.');
  }
  const rootReal = path.resolve(workspaceRoot);
  const candidate = path.isAbsolute(relOrAbs || '.')
    ? path.resolve(relOrAbs)
    : path.resolve(rootReal, relOrAbs || '.');
  const rel = path.relative(rootReal, candidate);
  if (rel.startsWith('..') || path.isAbsolute(rel)) {
    throw new Error(`Güvenlik engeli: Çalışma alanı dışına erişim reddedildi (${relOrAbs}).`);
  }
  return candidate;
}

function listWorkspaceFiles(workspaceRoot, dirRel = '.', maxDepth = 3, maxEntries = 140) {
  const startDir = resolveInsideWorkspace(workspaceRoot, dirRel);
  if (!fs.existsSync(startDir)) {
    return { ok: false, error: `Klasör bulunamadı: ${dirRel}` };
  }
  const results = [];
  function walk(cur, depth) {
    if (results.length >= maxEntries || depth > maxDepth) return;
    let entries;
    try {
      entries = fs.readdirSync(cur, { withFileTypes: true });
    } catch {
      return;
    }
    entries.sort((a, b) => a.name.localeCompare(b.name));
    for (const ent of entries) {
      if (results.length >= maxEntries) break;
      if (ent.name.startsWith('.') && ent.name !== '.github' && ent.name !== '.env.example') continue;
      if (ent.isDirectory() && IGNORE_DIRS.has(ent.name)) continue;
      const full = path.join(cur, ent.name);
      const rel = path.relative(workspaceRoot, full);
      results.push(ent.isDirectory() ? `${rel}/` : rel);
      if (ent.isDirectory()) {
        walk(full, depth + 1);
      }
    }
  }
  walk(startDir, 0);
  return { ok: true, count: results.length, files: results };
}

function readWorkspaceFile(workspaceRoot, fileRel, startLine = 1, endLine = 220) {
  const target = resolveInsideWorkspace(workspaceRoot, fileRel);
  if (!fs.existsSync(target) || fs.statSync(target).isDirectory()) {
    return { ok: false, error: `Dosya bulunamadı: ${fileRel}` };
  }
  const stat = fs.statSync(target);
  if (stat.size > 1024 * 1024 * 2) {
    return { ok: false, error: `Dosya çok büyük (${stat.size} bayt, limit 2 MB).` };
  }
  const raw = fs.readFileSync(target, 'utf8');
  const lines = raw.split(/\r?\n/);
  const s = Math.max(1, parseInt(startLine, 10) || 1);
  const e = Math.min(lines.length, parseInt(endLine, 10) || Math.min(lines.length, s + 219));
  const numbered = [];
  for (let i = s; i <= e; i++) {
    numbered.push(`${i}: ${lines[i - 1]}`);
  }
  return {
    ok: true,
    path: path.relative(workspaceRoot, target),
    totalLines: lines.length,
    range: `${s}-${e}`,
    content: numbered.join('\n').slice(0, 12000)
  };
}

function searchWorkspaceText(workspaceRoot, query, extFilter = '', maxHits = 30) {
  const q = String(query || '').trim();
  if (!q) return { ok: false, error: 'Arama metni boş.' };
  const qLow = q.toLowerCase();
  const hits = [];

  function scan(cur, depth) {
    if (hits.length >= maxHits || depth > 5) return;
    let entries;
    try {
      entries = fs.readdirSync(cur, { withFileTypes: true });
    } catch {
      return;
    }
    for (const ent of entries) {
      if (hits.length >= maxHits) break;
      if (ent.name.startsWith('.')) continue;
      if (ent.isDirectory()) {
        if (!IGNORE_DIRS.has(ent.name)) scan(path.join(cur, ent.name), depth + 1);
        continue;
      }
      if (extFilter && !ent.name.toLowerCase().endsWith(extFilter.toLowerCase())) continue;
      const full = path.join(cur, ent.name);
      try {
        const st = fs.statSync(full);
        if (st.size > 512 * 1024) continue;
        const lines = fs.readFileSync(full, 'utf8').split(/\r?\n/);
        for (let idx = 0; idx < lines.length; idx++) {
          if (lines[idx].toLowerCase().includes(qLow)) {
            hits.push(`${path.relative(workspaceRoot, full)}:${idx + 1}: ${lines[idx].trim().slice(0, 160)}`);
            if (hits.length >= maxHits) break;
          }
        }
      } catch {
        // skip binary/unreadable
      }
    }
  }
  scan(resolveInsideWorkspace(workspaceRoot, '.'), 0);
  return { ok: true, query: q, count: hits.length, hits };
}

function editWorkspaceFile(workspaceRoot, fileRel, targetText, replacementText) {
  const target = resolveInsideWorkspace(workspaceRoot, fileRel);
  if (!fs.existsSync(target)) {
    return { ok: false, error: `Düzenlenecek dosya bulunamadı: ${fileRel}` };
  }
  const before = fs.readFileSync(target, 'utf8');
  if (!targetText || !before.includes(targetText)) {
    return { ok: false, error: `Hedef metin ${fileRel} içinde birebir bulunamadı.` };
  }
  const after = before.replace(targetText, replacementText ?? '');
  fs.writeFileSync(target, after, 'utf8');
  return {
    ok: true,
    path: path.relative(workspaceRoot, target),
    bytesBefore: before.length,
    bytesAfter: after.length
  };
}

function writeWorkspaceFile(workspaceRoot, fileRel, content) {
  const target = resolveInsideWorkspace(workspaceRoot, fileRel);
  fs.mkdirSync(path.dirname(target), { recursive: true });
  fs.writeFileSync(target, String(content ?? ''), 'utf8');
  return {
    ok: true,
    path: path.relative(workspaceRoot, target),
    bytes: Buffer.byteLength(String(content ?? ''), 'utf8')
  };
}

function runWorkspaceCommand(workspaceRoot, command, timeoutMs = 30000) {
  const cmd = String(command || '').trim();
  if (isDangerousCommand(cmd)) {
    return { ok: false, error: `Güvenlik politikası yıkıcı komutu engelledi: ${cmd}` };
  }
  const cwd = resolveInsideWorkspace(workspaceRoot, '.');
  try {
    const out = child_process.execSync(cmd, {
      cwd,
      timeout: timeoutMs,
      encoding: 'utf8',
      maxBuffer: 1024 * 1024 * 2,
      stdio: ['ignore', 'pipe', 'pipe']
    });
    return { ok: true, exitCode: 0, output: String(out || '').slice(0, 8000) };
  } catch (err) {
    const stdout = err.stdout ? String(err.stdout) : '';
    const stderr = err.stderr ? String(err.stderr) : '';
    return {
      ok: false,
      exitCode: typeof err.status === 'number' ? err.status : 1,
      output: `${stdout}\n${stderr}`.trim().slice(0, 8000) || err.message
    };
  }
}

/**
 * Parse structured tool calls emitted by agents:
 *   [[TOOL:read_file|{"path":"package.json","startLine":1,"endLine":80}]]
 */
function parseToolCalls(text) {
  const calls = [];
  const re = /\[\[TOOL:([a-z_]+)\|(\{[\s\S]*?\})\]\]/g;
  let m;
  while ((m = re.exec(String(text || ''))) !== null) {
    try {
      const args = JSON.parse(m[2]);
      calls.push({ tool: m[1], args });
    } catch {
      // ignore malformed JSON tool tag
    }
  }
  return calls;
}

function stripToolTags(text) {
  return String(text || '')
    .replace(/\[\[TOOL:[a-z_]+\|\{[\s\S]*?\}\]\]/g, '')
    .replace(/\n{3,}/g, '\n\n')
    .trim();
}

function sleepMs(ms) {
  return new Promise((r) => setTimeout(r, ms));
}

function callSynaxApiOnce(apiUrl, payload, timeoutMs = 55000) {
  return new Promise((resolve, reject) => {
    const u = new URL(apiUrl);
    const body = Buffer.from(JSON.stringify(payload), 'utf8');
    const mod = u.protocol === 'http:' ? http : https;
    const req = mod.request(
      {
        hostname: u.hostname,
        port: u.port || (u.protocol === 'http:' ? 80 : 443),
        path: u.pathname + u.search,
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Content-Length': body.length,
          'User-Agent': 'SYNAX-Agent-Office/1.1'
        },
        timeout: timeoutMs
      },
      (res) => {
        let raw = '';
        res.setEncoding('utf8');
        res.on('data', (chunk) => (raw += chunk));
        res.on('end', () => {
          const retryable = [429, 502, 503, 504].includes(res.statusCode);
          try {
            const parsed = JSON.parse(raw);
            const reply = parsed.reply || parsed.response || parsed.content || '';
            if (res.statusCode >= 200 && res.statusCode < 300 && reply) {
              resolve({ ok: true, status: res.statusCode, reply, raw: parsed });
            } else {
              resolve({
                ok: false,
                status: res.statusCode,
                retryable,
                error: parsed.error || `HTTP ${res.statusCode}: ${raw.slice(0, 240)}`
              });
            }
          } catch (e) {
            resolve({
              ok: false,
              status: res.statusCode,
              retryable,
              error: `HTTP ${res.statusCode}: ${raw.slice(0, 200)}`
            });
          }
        });
      }
    );
    req.on('timeout', () => {
      req.destroy(new Error('SYNAX API zaman aşımına uğradı.'));
    });
    req.on('error', (err) => reject(err));
    req.write(body);
    req.end();
  });
}

/**
 * Resilient SYNAX API caller with automatic retry + exponential backoff + model fallback
 * so transient 503/429/502/504 responses never fail Tester or Security agents.
 */
async function callSynaxApi(apiUrl, payload, timeoutMs = 55000, maxAttempts = 4) {
  const backoffs = [1200, 2500, 4500];
  let lastErr = { ok: false, error: 'Bilinmeyen API hatası.' };
  const primaryModel = payload.model || 'synax-omni-ultra';
  const modelSequence = [primaryModel, 'synax-omni-ultra', 'synax-omni-ultra', 'synax-omni-ultra'];

  for (let attempt = 0; attempt < maxAttempts; attempt++) {
    const attemptPayload = { ...payload, model: modelSequence[attempt] || 'synax-omni-ultra' };
    try {
      const res = await callSynaxApiOnce(apiUrl, attemptPayload, timeoutMs);
      if (res.ok) return res;
      lastErr = res;
      if (!res.retryable || attempt === maxAttempts - 1) {
        return res;
      }
    } catch (err) {
      lastErr = { ok: false, retryable: true, error: err.message };
      if (attempt === maxAttempts - 1) return lastErr;
    }
    await sleepMs(backoffs[attempt] || 3000);
  }
  return lastErr;
}

const TOOL_PROTOCOL_GUIDE = `
ARAÇ ÇAĞRI PROTOKOLÜ (Gerçek Çalışma Alanı Araçları):
Bir araca ihtiyacın varsa yanıtında tam olarak şu sözdizimini kullan (en fazla 2 araç çağrısı/tur):
[[TOOL:list_files|{"path":".","maxDepth":2}]]
[[TOOL:read_file|{"path":"dosya/yolu","startLine":1,"endLine":180}]]
[[TOOL:search_text|{"query":"aranacak_metin","ext":".js"}]]
[[TOOL:edit_file|{"path":"dosya/yolu","target":"mevcut_eski_metin","replacement":"yeni_metin"}]]
[[TOOL:write_file|{"path":"yeni/dosya.js","content":"dosya icerigi"}]]
[[TOOL:run_command|{"command":"python3 -m unittest"}]]

Kurallar:
- Önce gerçek dosyaları incele, asla görmediğin dosya içeriğini uydurma.
- Araç çağırdığında sonucu sana geri iletilecektir. Araç ihtiyacın bittiğinde nihai raporunu Türkçe, net ve maddeli olarak yaz (araç etiketi kullanma).
`.trim();

/**
 * Execute a single agent's multi-turn ReAct loop with real workspace tools.
 */
async function runAgentTask({
  agentId,
  goal,
  sharedContext = '',
  workspaceRoot,
  apiUrl = 'https://chat.synaxcode.com/api.php',
  modelOverride = '',
  maxRounds = 4,
  isCancelled = () => false,
  onStatus = () => {},
  onLog = () => {},
  requestApproval = async () => true
}) {
  const agent = AGENTS.find((a) => a.id === agentId) || AGENTS[0];
  const startedAt = Date.now();
  onStatus(agent.id, 'thinking', `Görev alındı: ${goal.slice(0, 64)}`);

  const wsListing = workspaceRoot ? listWorkspaceFiles(workspaceRoot, '.', 3, 100) : { ok: false, files: [] };
  const wsSnapshot = wsListing.ok ? wsListing.files.slice(0, 60).join(', ') : '(açık klasör yok)';

  // Auto-ground any workspace file explicitly referenced in the goal (or small-repo key files)
  // so agents ALWAYS see verbatim real disk contents and never hallucinate unseen code.
  const toolsUsed = [];
  const preloadedBlocks = [];
  if (workspaceRoot && wsListing.ok) {
    const fileCandidates = wsListing.files.filter((f) => !f.endsWith('/'));
    const goalLow = String(goal || '').toLowerCase();
    const mentioned = fileCandidates.filter((f) => {
      const base = path.basename(f).toLowerCase();
      return goalLow.includes(f.toLowerCase()) || (base.length >= 3 && goalLow.includes(base));
    });
    const toRead = (mentioned.length > 0 ? mentioned : fileCandidates.length <= 5 ? fileCandidates : []).slice(0, 4);
    for (const rel of toRead) {
      onStatus(agent.id, 'reading', `read_file(${rel})`);
      const rf = readWorkspaceFile(workspaceRoot, rel, 1, 200);
      if (rf.ok) {
        toolsUsed.push({ tool: 'read_file', args: { path: rel }, ok: true });
        onLog(agent.id, `✅ read_file(${rel}) [${rf.totalLines} satır]`);
        preloadedBlocks.push(`--- GERÇEK DOSYA: ${rel} (${rf.totalLines} satır) ---\n${rf.content}`);
      }
    }
    // Security agent automatic pre-scan for common secret / injection patterns
    if (agent.id === 'security') {
      const patterns = ['API_KEY', 'SECRET', 'eval(', 'innerHTML'];
      const secFindings = [];
      for (const pat of patterns) {
        const sr = searchWorkspaceText(workspaceRoot, pat, '', 8);
        if (sr.ok && sr.count > 0) {
          toolsUsed.push({ tool: 'search_text', args: { query: pat }, ok: true });
          secFindings.push(`[${pat}] (${sr.count} eşleşme):\n` + sr.hits.slice(0, 5).join('\n'));
        }
      }
      if (secFindings.length > 0) {
        onLog(agent.id, `🛡️ Ön güvenlik taraması: ${secFindings.length} desen incelendi`);
        preloadedBlocks.push(`--- OTOMATİK GÜVENLİK ÖN TARAMASI ---\n${secFindings.join('\n\n')}`);
      }
    }
  }

  const messages = [
    {
      role: 'user',
      content:
        `[SYNAX AGENT OFFICE — ${agent.name.toUpperCase()} (${agent.enName})]\n` +
        `${agent.rolePrompt}\n\n` +
        `${TOOL_PROTOCOL_GUIDE}\n\n` +
        `Çalışma Alanı Dosyaları: ${wsSnapshot}\n` +
        (preloadedBlocks.length > 0
          ? `\nGERÇEK ÇALIŞMA ALANI DOSYA İÇERİKLERİ (Sadece bu gerçek içeriğe dayan, asla olmayan satır uydurma):\n${preloadedBlocks.join('\n\n').slice(0, 9000)}\n`
          : '') +
        (sharedContext ? `\nEkip Ortak Panosu (Önceki Ajan Çıktıları):\n${sharedContext.slice(0, 4500)}\n` : '') +
        `\nGÖREV:\n${goal}`
    }
  ];

  let finalReport = '';

  for (let round = 1; round <= maxRounds; round++) {
    if (isCancelled()) {
      onStatus(agent.id, 'idle', 'Görev kullanıcı tarafından durduruldu.');
      return { ok: false, agentId: agent.id, cancelled: true, report: 'Durduruldu.', toolsUsed, elapsedMs: Date.now() - startedAt };
    }

    onStatus(agent.id, 'thinking', `Tur ${round}/${maxRounds} · SYNAX Core 2.0 düşünüyor...`);
    let apiRes;
    try {
      apiRes = await callSynaxApi(apiUrl, {
        message: messages[messages.length - 1].content,
        messages: messages.slice(-8),
        model: modelOverride || agent.model,
        stream: false
      });
    } catch (err) {
      onStatus(agent.id, 'error', `Bağlantı hatası: ${err.message}`);
      return { ok: false, agentId: agent.id, error: err.message, report: `Hata: ${err.message}`, toolsUsed, elapsedMs: Date.now() - startedAt };
    }

    if (!apiRes.ok) {
      onStatus(agent.id, 'error', apiRes.error);
      return { ok: false, agentId: agent.id, error: apiRes.error, report: `API Hatası: ${apiRes.error}`, toolsUsed, elapsedMs: Date.now() - startedAt };
    }

    const reply = apiRes.reply;
    messages.push({ role: 'assistant', content: reply });
    const calls = parseToolCalls(reply).slice(0, 2);

    if (calls.length === 0) {
      finalReport = stripToolTags(reply);
      break;
    }

    const toolOutputs = [];
    for (const c of calls) {
      if (isCancelled()) break;
      const isWriteOrExec = c.tool === 'edit_file' || c.tool === 'write_file' || c.tool === 'run_command';
      if (agent.readOnly && isWriteOrExec) {
        toolOutputs.push(`[${c.tool}] Reddedildi: ${agent.name} salt-okunur ajandır.`);
        continue;
      }

      const label = c.args.path || c.args.command || c.args.query || '.';
      const activeState = c.tool === 'run_command' ? 'testing' : isWriteOrExec ? 'editing' : 'reading';
      onStatus(agent.id, activeState, `${c.tool}(${String(label).slice(0, 48)})`);

      if (isWriteOrExec) {
        onStatus(agent.id, 'waiting_approval', `Onay bekleniyor: ${c.tool}(${String(label).slice(0, 42)})`);
        const approved = await requestApproval(agent, c);
        if (!approved) {
          onLog(agent.id, `❌ Kullanıcı onaylamadı: ${c.tool}(${label})`);
          toolOutputs.push(`[${c.tool}] Kullanıcı tarafından reddedildi.`);
          continue;
        }
        onStatus(agent.id, activeState, `Uygulanıyor: ${c.tool}(${String(label).slice(0, 44)})`);
      }

      let res;
      try {
        if (c.tool === 'list_files') {
          res = listWorkspaceFiles(workspaceRoot, c.args.path || '.', c.args.maxDepth || 3);
        } else if (c.tool === 'read_file') {
          res = readWorkspaceFile(workspaceRoot, c.args.path, c.args.startLine, c.args.endLine);
        } else if (c.tool === 'search_text') {
          res = searchWorkspaceText(workspaceRoot, c.args.query, c.args.ext || '');
        } else if (c.tool === 'edit_file') {
          res = editWorkspaceFile(workspaceRoot, c.args.path, c.args.target, c.args.replacement);
        } else if (c.tool === 'write_file') {
          res = writeWorkspaceFile(workspaceRoot, c.args.path, c.args.content);
        } else if (c.tool === 'run_command') {
          res = runWorkspaceCommand(workspaceRoot, c.args.command);
        } else {
          res = { ok: false, error: `Bilinmeyen araç: ${c.tool}` };
        }
      } catch (e) {
        res = { ok: false, error: e.message };
      }

      toolsUsed.push({ tool: c.tool, args: c.args, ok: Boolean(res.ok) });
      onLog(agent.id, `${res.ok ? '✅' : '⚠️'} ${c.tool}(${label})`);
      toolOutputs.push(`[ARAÇ SONUCU: ${c.tool}]\n${JSON.stringify(res).slice(0, 6000)}`);
    }

    messages.push({
      role: 'user',
      content:
        `Gerçek araç çıktıları aşağıdadır. Ek araç gerekmiyorsa nihai Türkçe raporunu yaz (araç etiketi olmadan):\n\n` +
        toolOutputs.join('\n\n')
    });
    finalReport = stripToolTags(reply);
  }

  const elapsedMs = Date.now() - startedAt;
  onStatus(agent.id, 'done', `Tamamlandı (${(elapsedMs / 1000).toFixed(1)}s · ${toolsUsed.length} araç)`);
  return {
    ok: true,
    agentId: agent.id,
    agentName: agent.name,
    report: finalReport || 'Görev tamamlandı.',
    toolsUsed,
    elapsedMs
  };
}

/**
 * Full 4-stage Autonomous Team Mission:
 *   1. Mimar (Architect) -> inspects repo & creates concrete plan
 *   2. Kodlayıcı (Coder) -> reads target files & applies real edits
 *   3. Güvenlik (Security) -> audits changes for vulnerabilities
 *   4. Testçi (Tester) -> runs real workspace tests/linters
 */
async function runTeamMission(opts) {
  const pipeline = opts.pipeline || ['architect', 'coder', 'security', 'tester'];
  let sharedBoard = '';
  const stageResults = [];

  for (let i = 0; i < pipeline.length; i++) {
    const agentId = pipeline[i];
    if (opts.isCancelled && opts.isCancelled()) break;
    if (i > 0) {
      await sleepMs(1200); // Inter-stage pacing to avoid burst 503 throttling
    }
    const res = await runAgentTask({
      ...opts,
      agentId,
      sharedContext: sharedBoard
    });
    stageResults.push(res);
    const ag = AGENTS.find((a) => a.id === agentId);
    sharedBoard += `\n### ${ag ? ag.emoji + ' ' + ag.name : agentId}\n${(res.report || '').slice(0, 1400)}\n`;
    if (opts.onStageComplete) {
      opts.onStageComplete(res);
    }
  }
  return stageResults;
}

module.exports = {
  AGENTS,
  isDangerousCommand,
  resolveInsideWorkspace,
  listWorkspaceFiles,
  readWorkspaceFile,
  searchWorkspaceText,
  editWorkspaceFile,
  writeWorkspaceFile,
  runWorkspaceCommand,
  parseToolCalls,
  stripToolTags,
  callSynaxApi,
  runAgentTask,
  runTeamMission
};
