const vscode = require('vscode');
const { execFile } = require('child_process');
const path = require('path');

const KNOWN_SYMBOLS = [
  'kernel', 'fn', 'let', 'return', 'safety', 'nonfinite', 'heal', 'reject', 'zero_output',
  'invariant', 'target', 'neon', 'avx2', 'llvm', 'if', 'else', 'for', 'while', 'in',
  'sum', 'mean', 'l2_norm', 'norm', 'dot', 'window_mean', 'clamp', 'relu', 'sigmoid',
  'tanh', 'sqrt', 'abs', 'exp', 'log', 'max', 'min', 'f32', 'f64', 'i32', 'i64', 'bool', 'tensor'
];

const HOVER_DOCS = {
  kernel: '**`kernel`** — SYNAX Soma hesaplama çekirdeği. Kanonik IR ve SIMD hedeflerine (`neon`, `avx2`, `llvm`) derlenir.',
  safety: '**`safety { nonfinite = heal(0.0); }`** — Ranvier İmmün Kalkanı: sensör NaN/Inf bozulmalarını çalışma zamanında deterministik olarak iyileştirir veya reddeder.',
  invariant: '**`invariant`** — 0-ULP formal aralık ve taşma kanıtı bildirimi.',
  sum: '**`sum(x: tensor<f32>) -> f32`** — IEEE-754 Neumaier kompanse toplamı.',
  mean: '**`mean(x: tensor<f32>) -> f32`** — Normalize dendritik ortalama.',
  l2_norm: '**`l2_norm(x: tensor<f32>) -> f32`** — Öklid sinyal enerjisi.',
  dot: '**`dot(a, b) -> f32`** — Sinaptik nokta çarpımı.',
  clamp: '**`clamp(x, lo, hi)`** — Fizyolojik aralık sınırlayıcı.',
  relu: '**`relu(x)`** — Doğrultucu eşik aktivasyonu.',
  sigmoid: '**`sigmoid(x)`** — $1 / (1 + e^{-x})$ doygunluk aktivasyonu.'
};

function levenshtein(a, b) {
  const m = a.length, n = b.length;
  const dp = Array.from({ length: m + 1 }, (_, i) => [i]);
  for (let j = 1; j <= n; j++) dp[0][j] = j;
  for (let i = 1; i <= m; i++) {
    for (let j = 1; j <= n; j++) {
      dp[i][j] = a[i - 1] === b[j - 1]
        ? dp[i - 1][j - 1]
        : 1 + Math.min(dp[i - 1][j], dp[i][j - 1], dp[i - 1][j - 1]);
    }
  }
  return dp[m][n];
}

function analyzeSynaxLocal(code) {
  const diags = [];
  const lines = String(code || '').split('\n');
  const offsetToLC = (off) => {
    const sub = code.slice(0, off);
    const l = sub.split('\n').length;
    const nl = sub.lastIndexOf('\n');
    return { line: l, col: nl === -1 ? off + 1 : off - nl };
  };

  const pairs = { '(': ')', '{': '}', '[': ']' };
  const closing = { ')': '(', '}': '{', ']': '[' };
  const stack = [];
  let inStr = false, esc = false, inCom = false, line = 1, col = 0;
  for (let i = 0; i < code.length; i++) {
    const ch = code[i];
    if (ch === '\n') { line++; col = 0; inCom = false; continue; }
    col++;
    if (inCom) continue;
    if (inStr) { if (esc) esc = false; else if (ch === '\\') esc = true; else if (ch === '"') inStr = false; continue; }
    if (ch === '"') { inStr = true; continue; }
    if (ch === '#') { inCom = true; continue; }
    if (pairs[ch]) stack.push({ ch, line, col });
    else if (closing[ch]) {
      if (!stack.length) {
        diags.push({
          code: 'E0102', severity: 'error', line, col, end_line: line, end_col: col + 1,
          message: `Eşleşmeyen kapatma ayracı \`${ch}\``, label: `beklenmeyen \`${ch}\``,
          help: `Fazla \`${ch}\` karakterini kaldırın.`,
          fixes: [{ title: `Fazla \`${ch}\` karakterini kaldır`, line, col, end_line: line, end_col: col + 1, replacement: '' }]
        });
      } else if (stack[stack.length - 1].ch !== closing[ch]) {
        const top = stack.pop();
        diags.push({
          code: 'E0103', severity: 'error', line, col, end_line: line, end_col: col + 1,
          message: `Ayraç uyumsuzluğu: \`${pairs[top.ch]}\` bekleniyordu, \`${ch}\` bulundu`,
          label: `satır ${top.line}:${top.col} ile uyumsuz`,
          help: `\`${ch}\` yerine \`${pairs[top.ch]}\` kullanın.`,
          fixes: [{ title: `\`${ch}\` -> \`${pairs[top.ch]}\` düzelt`, line, col, end_line: line, end_col: col + 1, replacement: pairs[top.ch] }]
        });
      } else stack.pop();
    }
  }
  for (const top of stack) {
    diags.push({
      code: 'E0104', severity: 'error', line: top.line, col: top.col, end_line: top.line, end_col: top.col + 1,
      message: `Kapatılmamış ayraç \`${top.ch}\``, label: `bu \`${top.ch}\` kapatılmadı`,
      help: `Bloğun sonuna \`${pairs[top.ch]}\` ekleyin.`, fixes: []
    });
  }

  const declared = new Set(KNOWN_SYMBOLS);
  for (const m of code.matchAll(/\b(?:kernel|fn|let)\s+([A-Za-z_][A-Za-z0-9_]*)/g)) declared.add(m[1]);
  for (const m of code.matchAll(/\bkernel\s+[A-Za-z_][A-Za-z0-9_]*\s*\(([^)]*)\)/g)) {
    for (const p of m[1].split(',')) {
      const pm = p.match(/\s*([A-Za-z_][A-Za-z0-9_]*)\s*:/);
      if (pm) declared.add(pm[1]);
    }
  }

  lines.forEach((ln, idx) => {
    const lnum = idx + 1;
    const pure = ln.split('//')[0].split('#')[0];
    const dm = pure.match(/\/\s*(0+(?:\.0+)?)\b/);
    if (dm) {
      const c1 = pure.indexOf(dm[1], dm.index) + 1;
      const c2 = c1 + dm[1].length;
      diags.push({
        code: 'E0312', severity: 'error', line: lnum, col: c1, end_line: lnum, end_col: c2,
        message: 'Sıfıra bölme hatası (IEEE-754 Inf/NaN riski)', label: 'sıfır bölen tespit edildi',
        help: 'Böleni pozitif bir eşikle koruyun (ör. `1e-6`).',
        note: 'SYNAX 0-ULP güvenlik kuralı deterministik olmayan Inf/NaN üretimini engeller.',
        fixes: [{ title: 'Böleni `1e-6` ile değiştir', line: lnum, col: c1, end_line: lnum, end_col: c2, replacement: '1e-6' }]
      });
    }
    for (const cm of pure.matchAll(/\b([A-Za-z_][A-Za-z0-9_]*)\s*\(/g)) {
      const fn = cm[1];
      if (declared.has(fn)) continue;
      const pref = pure.slice(0, cm.index).trimEnd();
      if (pref.endsWith('kernel') || pref.endsWith('fn')) continue;
      const c1 = cm.index + 1, c2 = c1 + fn.length;
      let best = null, bestD = 99;
      for (const cand of declared) {
        const d = levenshtein(fn, cand);
        if (d < bestD && d <= Math.max(2, Math.floor(fn.length / 2))) { bestD = d; best = cand; }
      }
      diags.push({
        code: 'E0201', severity: 'error', line: lnum, col: c1, end_line: lnum, end_col: c2,
        message: `Tanımsız fonksiyon çağrısı: \`${fn}\``, label: 'kapsamda bulunamadı',
        help: best ? `Bunu mu demek istediniz: \`${best}\`?` : `\`${fn}\` fonksiyonunu tanımlayın.`,
        fixes: best ? [{ title: `\`${best}\` ile değiştir`, line: lnum, col: c1, end_line: lnum, end_col: c2, replacement: best }] : []
      });
    }
  });

  for (const m of code.matchAll(/\blet\s+([A-Za-z_][A-Za-z0-9_]*)\b/g)) {
    const v = m[1];
    if (v.startsWith('_')) continue;
    const occ = (code.match(new RegExp(`\\b${v}\\b`, 'g')) || []).length;
    if (occ <= 1) {
      const lc = offsetToLC(m.index + m[0].indexOf(v));
      diags.push({
        code: 'W0001', severity: 'warning', line: lc.line, col: lc.col, end_line: lc.line, end_col: lc.col + v.length,
        message: `Kullanılmayan değişken: \`${v}\``, label: 'tanımlandı ama hiç okunmadı',
        help: `Kasıtlı ise adını \`_${v}\` yapın.`,
        fixes: [{ title: `\`_${v}\` olarak işaretle`, line: lc.line, col: lc.col, end_line: lc.line, end_col: lc.col + v.length, replacement: `_${v}` }]
      });
    }
  }

  const km = code.match(/\bkernel\s+([A-Za-z_][A-Za-z0-9_]*)/);
  if (km && !/\bsafety\s*\{/.test(code)) {
    const lc = offsetToLC(km.index);
    const bIdx = code.indexOf('{', km.index);
    const blc = bIdx >= 0 ? offsetToLC(bIdx + 1) : null;
    diags.push({
      code: 'W0002', severity: 'warning', line: lc.line, col: lc.col, end_line: lc.line, end_col: lc.col + 6,
      message: `\`${km[1]}\` çekirdeğinde Ranvier \`safety\` immün kalkanı tanımlı değil`,
      label: '`safety { nonfinite = heal(0.0); }` eksik',
      help: 'NaN/Inf sensör bozulmalarına karşı `safety { nonfinite = heal(0.0); }` ekleyin.',
      fixes: blc ? [{ title: 'Ranvier `safety` bloğu ekle', line: blc.line, col: blc.col, end_line: blc.line, end_col: blc.col, replacement: '\n  safety { nonfinite = heal(0.0); }' }] : []
    });
  }
  return diags;
}

function analyzeWithWorkspacePython(doc) {
  return new Promise((resolve) => {
    const folders = vscode.workspace.workspaceFolders;
    if (!folders || !folders.length) return resolve(null);
    const root = folders[0].uri.fsPath;
    const pyScript = 'import sys,json; from synax.diagnostics import analyze_sx_json; print(analyze_sx_json(sys.stdin.read(), filename=sys.argv[1]))';
    const child = execFile('python3', ['-c', pyScript, path.basename(doc.fileName)], {
      cwd: root,
      env: { ...process.env, PYTHONPATH: path.join(root, 'src') },
      timeout: 3500
    }, (err, stdout) => {
      if (err || !stdout) return resolve(null);
      try {
        const parsed = JSON.parse(stdout.trim());
        return resolve(Array.isArray(parsed.diagnostics) ? parsed.diagnostics : null);
      } catch (_) {
        return resolve(null);
      }
    });
    if (child.stdin) {
      child.stdin.write(doc.getText());
      child.stdin.end();
    }
  });
}

function activate(context) {
  const collection = vscode.languages.createDiagnosticCollection('synax-code');
  const fixStore = new Map();
  let panelView = null;

  async function refreshDoc(doc) {
    if (!doc || doc.languageId !== 'synax') return;
    let diags = await analyzeWithWorkspacePython(doc);
    if (!diags) diags = analyzeSynaxLocal(doc.getText());
    fixStore.set(doc.uri.toString(), diags);

    const vsDiags = diags.map((d) => {
      const range = new vscode.Range(
        Math.max(0, d.line - 1),
        Math.max(0, d.col - 1),
        Math.max(0, (d.end_line || d.line) - 1),
        Math.max(d.col, (d.end_col || d.col + 1) - 1)
      );
      const sev = d.severity === 'error'
        ? vscode.DiagnosticSeverity.Error
        : (d.severity === 'warning' ? vscode.DiagnosticSeverity.Warning : vscode.DiagnosticSeverity.Hint);
      const diag = new vscode.Diagnostic(
        range,
        `${d.message}${d.help ? '\nhelp: ' + d.help : ''}${d.note ? '\nnote: ' + d.note : ''}`,
        sev
      );
      diag.code = d.code;
      diag.source = 'synax-code';
      return diag;
    });
    collection.set(doc.uri, vsDiags);
    if (panelView) {
      panelView.webview.postMessage({
        type: 'diagnostics',
        filename: path.basename(doc.fileName),
        code: doc.getText(),
        diagnostics: diags
      });
    }
  }

  context.subscriptions.push(
    collection,
    vscode.workspace.onDidOpenTextDocument(refreshDoc),
    vscode.workspace.onDidChangeTextDocument((e) => refreshDoc(e.document)),
    vscode.window.onDidChangeActiveTextEditor((ed) => { if (ed) refreshDoc(ed.document); }),
    vscode.languages.registerCodeActionsProvider('synax', {
      provideCodeActions(document, range) {
        const diags = fixStore.get(document.uri.toString()) || [];
        const actions = [];
        for (const d of diags) {
          const dLine = Math.max(0, d.line - 1);
          if (dLine < range.start.line || dLine > range.end.line) continue;
          for (const fx of (d.fixes || [])) {
            const act = new vscode.CodeAction(`SYNAX Fix [${d.code}]: ${fx.title}`, vscode.CodeActionKind.QuickFix);
            act.isPreferred = true;
            const edit = new vscode.WorkspaceEdit();
            edit.replace(
              document.uri,
              new vscode.Range(
                Math.max(0, fx.line - 1),
                Math.max(0, fx.col - 1),
                Math.max(0, (fx.end_line || fx.line) - 1),
                Math.max(0, (fx.end_col || fx.col) - 1)
              ),
              fx.replacement
            );
            act.edit = edit;
            actions.push(act);
          }
        }
        return actions;
      }
    }),
    vscode.languages.registerHoverProvider('synax', {
      provideHover(document, position) {
        const wr = document.getWordRangeAtPosition(position);
        if (!wr) return null;
        const word = document.getText(wr);
        if (HOVER_DOCS[word]) return new vscode.Hover(new vscode.MarkdownString(HOVER_DOCS[word]));
        return null;
      }
    }),
    vscode.languages.registerCompletionItemProvider('synax', {
      provideCompletionItems() {
        return KNOWN_SYMBOLS.map((kw) => new vscode.CompletionItem(kw, vscode.CompletionItemKind.Keyword));
      }
    }),
    vscode.commands.registerCommand('synaxCode.analyzeFile', () => {
      const ed = vscode.window.activeTextEditor;
      if (ed) refreshDoc(ed.document);
    }),
    vscode.commands.registerCommand('synaxCode.openPanel', () => {
      vscode.commands.executeCommand('synaxCode.panelView.focus');
    }),
    vscode.commands.registerCommand('synaxCode.applyAllFixes', async () => {
      const ed = vscode.window.activeTextEditor;
      if (!ed) return;
      const diags = fixStore.get(ed.document.uri.toString()) || [];
      const edit = new vscode.WorkspaceEdit();
      let count = 0;
      for (const d of diags) {
        if (d.fixes && d.fixes[0]) {
          const fx = d.fixes[0];
          edit.replace(
            ed.document.uri,
            new vscode.Range(fx.line - 1, fx.col - 1, (fx.end_line || fx.line) - 1, (fx.end_col || fx.col) - 1),
            fx.replacement
          );
          count++;
        }
      }
      if (count) {
        await vscode.workspace.applyEdit(edit);
        vscode.window.showInformationMessage(`SYNAX Code: ${count} hızlı düzeltme uygulandı.`);
        refreshDoc(ed.document);
      }
    }),
    vscode.window.registerWebviewViewProvider('synaxCode.panelView', {
      resolveWebviewView(webviewView) {
        panelView = webviewView;
        webviewView.webview.options = { enableScripts: true };
        webviewView.webview.html = getPanelHtml();
        webviewView.webview.onDidReceiveMessage(async (msg) => {
          if (msg.type === 'analyze') {
            const ed = vscode.window.activeTextEditor;
            if (ed) refreshDoc(ed.document);
          } else if (msg.type === 'applyFix') {
            const ed = vscode.window.activeTextEditor;
            if (!ed) return;
            const diags = fixStore.get(ed.document.uri.toString()) || [];
            const d = diags[msg.index];
            if (d && d.fixes && d.fixes[0]) {
              const fx = d.fixes[0];
              const edit = new vscode.WorkspaceEdit();
              edit.replace(
                ed.document.uri,
                new vscode.Range(fx.line - 1, fx.col - 1, (fx.end_line || fx.line) - 1, (fx.end_col || fx.col) - 1),
                fx.replacement
              );
              await vscode.workspace.applyEdit(edit);
              refreshDoc(ed.document);
            }
          } else if (msg.type === 'applyAll') {
            vscode.commands.executeCommand('synaxCode.applyAllFixes');
          }
        });
        if (vscode.window.activeTextEditor) refreshDoc(vscode.window.activeTextEditor.document);
      }
    })
  );

  if (vscode.window.activeTextEditor) refreshDoc(vscode.window.activeTextEditor.document);
}

function getPanelHtml() {
  return `<!DOCTYPE html><html lang="tr"><head><meta charset="UTF-8"><style>
    body{font-family:system-ui,sans-serif;margin:0;padding:12px;background:#0b141a;color:#e2e8f0;font-size:12px}
    .hdr{display:flex;align-items:center;justify-content:space-between;gap:8px;margin-bottom:10px}
    .btn{background:#087F83;color:#fff;border:0;border-radius:6px;padding:5px 10px;font-weight:600;cursor:pointer;font-size:11px}
    .btn2{background:#1e293b;color:#cbd5e1;border:1px solid #334155;border-radius:6px;padding:5px 10px;cursor:pointer;font-size:11px}
    .card{background:#111d26;border:1px solid #1e3a46;border-radius:8px;padding:8px;margin-bottom:8px}
    .err{color:#f87171;font-weight:700}.warn{color:#fbbf24;font-weight:700}.ok{color:#34d399;font-weight:700}
    pre{background:#071016;padding:6px;border-radius:6px;overflow-x:auto;font-size:11px;margin:6px 0}
    .help{color:#5eead4;font-size:11px}
  </style></head><body>
    <div class="hdr">
      <strong>⚡ SYNAX Code Studio 1.0</strong>
      <div>
        <button class="btn" onclick="vscode.postMessage({type:'analyze'})">Analiz Et</button>
        <button class="btn2" onclick="vscode.postMessage({type:'applyAll'})">Tümünü Düzelt</button>
      </div>
    </div>
    <div id="summary" style="margin-bottom:10px;color:#94a3b8">Bir .sx dosyası açın.</div>
    <div id="list"></div>
    <script>
      const vscode = acquireVsCodeApi();
      function esc(s){return String(s||'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
      window.addEventListener('message', e => {
        const m = e.data;
        if (m.type !== 'diagnostics') return;
        const lines = String(m.code || '').split('\\n');
        const errs = m.diagnostics.filter(d => d.severity === 'error').length;
        const warns = m.diagnostics.filter(d => d.severity === 'warning').length;
        document.getElementById('summary').innerHTML = errs === 0 && warns === 0
          ? '<span class="ok">✓ ' + esc(m.filename) + ': 0 hata, 0 uyarı (0-ULP temiz)</span>'
          : '<span class="err">' + errs + ' hata</span> · <span class="warn">' + warns + ' uyarı</span> (' + esc(m.filename) + ')';
        document.getElementById('list').innerHTML = m.diagnostics.map((d, i) => {
          const src = lines[d.line - 1] || '';
          const pad = ' '.repeat(String(d.line).length);
          const carets = ' '.repeat(Math.max(0, d.col - 1)) + '^'.repeat(Math.max(1, (d.end_col || d.col + 1) - d.col));
          return '<div class="card"><div><span class="' + (d.severity === 'error' ? 'err' : 'warn') + '">[' + esc(d.code) + ']</span> ' + esc(d.message) + '</div>'
            + '<pre>' + d.line + ' | ' + esc(src) + '\\n' + pad + ' | ' + carets + ' ' + esc(d.label || '') + '</pre>'
            + (d.help ? '<div class="help">= help: ' + esc(d.help) + '</div>' : '')
            + (d.fixes && d.fixes.length ? '<div style="margin-top:6px"><button class="btn" onclick="vscode.postMessage({type:\\'applyFix\\',index:' + i + '})">⚡ ' + esc(d.fixes[0].title) + '</button></div>' : '')
            + '</div>';
        }).join('');
      });
    </script>
  </body></html>`;
}

function deactivate() {}

module.exports = { activate, deactivate, analyzeSynaxLocal };
