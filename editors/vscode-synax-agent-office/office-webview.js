'use strict';

function getOfficeWebviewHtml(agents, workspaceName) {
  const agentsJson = JSON.stringify(agents);
  const wsEsc = String(workspaceName || 'Klasör Açık Değil')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;');

  return `<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>SYNAX Agent Office</title>
<style>
  :root {
    --bg: #0b1218;
    --panel: #111c24;
    --panel-2: #162430;
    --border: rgba(142, 226, 219, 0.16);
    --accent: #0ea5a4;
    --mint: #8ee2db;
    --text: #e6f1f5;
    --muted: #8aa3b0;
    --ok: #10b981;
    --warn: #f59e0b;
    --err: #f43f5e;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    padding: 14px;
    background: radial-gradient(circle at top right, #122836 0%, var(--bg) 55%);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, sans-serif;
    font-size: 13px;
    line-height: 1.5;
  }
  .topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    flex-wrap: wrap;
    padding: 12px 14px;
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    margin-bottom: 12px;
  }
  .brand { display: flex; align-items: center; gap: 10px; }
  .logo {
    width: 34px; height: 34px; border-radius: 10px;
    background: linear-gradient(135deg, #087f83, #18323d);
    color: var(--mint); font-weight: 800; font-size: 13px;
    display: flex; align-items: center; justify-content: center;
    border: 1px solid rgba(142,226,219,0.35);
  }
  .brand h1 { margin: 0; font-size: 15px; font-weight: 700; letter-spacing: 0.2px; }
  .brand .sub { font-size: 11px; color: var(--muted); }
  .ws-pill {
    font-size: 11px; color: var(--mint);
    background: rgba(14,165,164,0.14);
    border: 1px solid rgba(142,226,219,0.25);
    padding: 4px 10px; border-radius: 999px;
  }
  .office-floor {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 10px;
    margin-bottom: 12px;
  }
  .desk {
    position: relative;
    background: linear-gradient(180deg, var(--panel-2), var(--panel));
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 12px;
    cursor: pointer;
    transition: transform 0.16s ease, border-color 0.2s ease, box-shadow 0.2s ease;
  }
  .desk:hover { transform: translateY(-2px); border-color: rgba(142,226,219,0.45); }
  .desk.selected {
    border-color: var(--mint);
    box-shadow: 0 0 0 1px rgba(142,226,219,0.4), 0 8px 22px rgba(0,0,0,0.35);
  }
  .desk.active {
    border-color: var(--agent-color, var(--mint));
    box-shadow: 0 0 18px rgba(14,165,164,0.28);
  }
  .desk-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 8px; }
  .avatar-wrap { display: flex; align-items: center; gap: 8px; }
  .avatar {
    width: 34px; height: 34px; border-radius: 10px;
    display: flex; align-items: center; justify-content: center;
    font-size: 17px; background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.12);
    position: relative;
  }
  .pulse-dot {
    width: 9px; height: 9px; border-radius: 50%;
    background: #64748b;
  }
  .desk.active .pulse-dot {
    background: var(--agent-color, var(--ok));
    animation: pulse 1.2s infinite;
  }
  .desk.done .pulse-dot { background: var(--ok); }
  .desk.error .pulse-dot { background: var(--err); }
  .desk.waiting .pulse-dot { background: var(--warn); animation: pulse 0.9s infinite; }
  @keyframes pulse {
    0% { box-shadow: 0 0 0 0 rgba(142,226,219,0.7); }
    70% { box-shadow: 0 0 0 8px rgba(142,226,219,0); }
    100% { box-shadow: 0 0 0 0 rgba(142,226,219,0); }
  }
  .agent-name { font-weight: 700; font-size: 13px; }
  .agent-role { font-size: 11px; color: var(--muted); }
  .status-badge {
    display: inline-block;
    font-size: 10px; font-weight: 600;
    padding: 2px 7px; border-radius: 999px;
    background: rgba(255,255,255,0.06); color: var(--muted);
    margin-bottom: 6px;
  }
  .desk.active .status-badge { background: rgba(14,165,164,0.22); color: var(--mint); }
  .desk.done .status-badge { background: rgba(16,185,129,0.2); color: #6ee7b7; }
  .desk.error .status-badge { background: rgba(244,63,94,0.2); color: #fda4af; }
  .desk.waiting .status-badge { background: rgba(245,158,11,0.22); color: #fcd34d; }
  .bubble {
    font-size: 11px; color: #c7dbe4;
    background: rgba(0,0,0,0.28);
    border: 1px solid rgba(255,255,255,0.06);
    border-radius: 8px;
    padding: 6px 8px;
    min-height: 36px;
    word-break: break-word;
  }
  .mission-box {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 12px;
    margin-bottom: 12px;
  }
  .quick-row { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 8px; }
  .chip {
    background: rgba(142,226,219,0.08);
    color: var(--mint);
    border: 1px solid rgba(142,226,219,0.22);
    border-radius: 999px;
    padding: 4px 10px;
    font-size: 11px;
    cursor: pointer;
  }
  .chip:hover { background: rgba(142,226,219,0.18); }
  textarea {
    width: 100%;
    min-height: 66px;
    resize: vertical;
    background: #0a1117;
    color: var(--text);
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 9px 11px;
    font-family: inherit;
    font-size: 13px;
    outline: none;
  }
  textarea:focus { border-color: var(--mint); }
  .controls {
    display: flex; align-items: center; justify-content: space-between;
    gap: 8px; flex-wrap: wrap; margin-top: 8px;
  }
  .btn-group { display: flex; gap: 8px; flex-wrap: wrap; }
  button.primary {
    background: linear-gradient(135deg, #087f83, #0ea5a4);
    color: #fff; border: none; border-radius: 9px;
    padding: 7px 14px; font-weight: 700; font-size: 12px; cursor: pointer;
  }
  button.secondary {
    background: rgba(255,255,255,0.08);
    color: var(--text); border: 1px solid var(--border); border-radius: 9px;
    padding: 7px 12px; font-weight: 600; font-size: 12px; cursor: pointer;
  }
  button.danger {
    background: rgba(244,63,94,0.18);
    color: #fda4af; border: 1px solid rgba(244,63,94,0.38); border-radius: 9px;
    padding: 7px 12px; font-weight: 600; font-size: 12px; cursor: pointer;
  }
  button:disabled { opacity: 0.45; cursor: not-allowed; }
  .approval-card {
    display: none;
    background: rgba(245,158,11,0.12);
    border: 1px solid rgba(245,158,11,0.5);
    border-radius: 12px;
    padding: 12px;
    margin-bottom: 12px;
  }
  .approval-card.show { display: block; }
  .approval-card pre {
    background: #0a1117; padding: 8px; border-radius: 8px;
    overflow-x: auto; font-size: 11px; max-height: 180px; margin: 8px 0;
  }
  .feed {
    background: var(--panel);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 12px;
  }
  .feed-head {
    display: flex; justify-content: space-between; align-items: center;
    margin-bottom: 8px; font-weight: 700; font-size: 12px; color: var(--mint);
  }
  .feed-list { display: flex; flex-direction: column; gap: 10px; max-height: 460px; overflow-y: auto; }
  .msg {
    background: rgba(0,0,0,0.26);
    border: 1px solid rgba(255,255,255,0.07);
    border-left: 3px solid var(--accent);
    border-radius: 10px;
    padding: 10px 12px;
  }
  .msg-meta { display: flex; justify-content: space-between; font-size: 11px; color: var(--muted); margin-bottom: 5px; }
  .msg-body { white-space: pre-wrap; word-break: break-word; font-size: 12.5px; }
</style>
</head>
<body>
  <div class="topbar">
    <div class="brand">
      <div class="logo">SX</div>
      <div>
        <h1>SYNAX Agent Office <span style="font-size:11px;color:var(--mint);font-weight:600;">v1.1 · 8 Gerçek Ajan</span></h1>
        <div class="sub">Mimar · Kodlayıcı · Testçi · Güvenlik · Araştırmacı · Görsel/Video · Mevzuat/SUT · Akademik Q1</div>
      </div>
    </div>
    <div class="ws-pill">📁 ${wsEsc}</div>
  </div>

  <div class="office-floor" id="officeFloor"></div>

  <div class="approval-card" id="approvalCard">
    <div style="font-weight:700;color:#fcd34d;" id="approvalTitle">⚠️ Ajan İşlem Onayı Bekliyor</div>
    <pre id="approvalPayload"></pre>
    <div class="btn-group">
      <button class="primary" id="btnApprove">✅ Onayla & Uygula</button>
      <button class="danger" id="btnReject">❌ Reddet</button>
    </div>
  </div>

  <div class="mission-box">
    <div class="quick-row">
      <span class="chip" data-agent="architect" data-q="Çalışma alanındaki dosyaları tara ve projenin mimari özetini çıkar.">🏛️ Mimari Analiz</span>
      <span class="chip" data-agent="tester" data-q="Bu projedeki mevcut test veya lint komutlarını tespit et ve gerçekten çalıştırıp sonucunu raporla.">🔬 Testleri Koştur</span>
      <span class="chip" data-agent="security" data-q="Çalışma alanındaki dosyalarda gizli anahtar sızıntısı, güvenlik açığı veya hata yönetimi riski var mı tara.">🛡️ Güvenlik Taraması</span>
      <span class="chip" data-agent="media" data-q="/resim İstanbul Boğazında gün batımında fütüristik bir tıbbi yapay zeka laboratuvarı">🎨 Ücretsiz Flux Resim</span>
      <span class="chip" data-agent="mevzuat" data-q="Mevzuat No 31275 ve SUT 17229 kapsamında trafik kazası 65+ yaş Balthazard ve tedavi giderleri özetini çıkar.">⚖️ Mevzuat & SUT</span>
      <span class="chip" data-agent="academic" data-q="COPE ve ICMJE kurallarına uygun Q1 SCIE makale giriş bölümü ve şeffaf LLM beyan şablonu hazırla.">🎓 Akademik Q1</span>
    </div>
    <textarea id="goalInput" placeholder="Bir görev yazın... (Örn: 'api.js dosyasını incele, hataları düzelt, güvenlik denetimi yap ve testleri çalıştır')"></textarea>
    <div class="controls">
      <div class="btn-group">
        <button class="primary" id="btnTeam">🚀 Takım Görevi Başlat (4 Ajan)</button>
        <button class="secondary" id="btnSingle">🎯 Seçili Ajana Ver (<span id="selAgentLabel">Mimar</span>)</button>
        <button class="danger" id="btnStop" disabled>⏹ Durdur</button>
      </div>
      <button class="secondary" id="btnClear">🧹 Panoyu Temizle</button>
    </div>
  </div>

  <div class="feed">
    <div class="feed-head">
      <span>📡 Canlı Ofis Görev Panosu & Gerçek Araç Akışı</span>
      <span id="runState" style="color:var(--muted);font-weight:500;">Hazır</span>
    </div>
    <div class="feed-list" id="feedList">
      <div class="msg" style="border-left-color:#8ee2db;">
        <div class="msg-meta"><span>🏢 SYNAX Agent Office</span><span>Hazır</span></div>
        <div class="msg-body">8 uzman ajan masasında hazır (503/yoğunluk otomatik yeniden deneme aktif). Bir masaya tıklayıp tek ajana görev verebilir veya "🚀 Takım Görevi Başlat" ile Mimar → Kodlayıcı → Güvenlik → Testçi boru hattını gerçek çalışma alanı dosyaları üzerinde çalıştırabilirsiniz.</div>
      </div>
    </div>
  </div>

<script>
  const vscode = acquireVsCodeApi();
  const AGENTS = ${agentsJson};
  let selectedAgentId = AGENTS[0].id;
  let pendingApprovalId = null;

  const statusLabels = {
    idle: 'Hazır',
    thinking: 'Düşünüyor',
    reading: 'Dosya Okuyor',
    editing: 'Kod Yazıyor',
    testing: 'Test Koşuyor',
    waiting_approval: 'Onay Bekliyor',
    done: 'Tamamlandı',
    error: 'Hata'
  };

  function renderDesks() {
    const floor = document.getElementById('officeFloor');
    floor.innerHTML = '';
    for (const ag of AGENTS) {
      const el = document.createElement('div');
      el.className = 'desk' + (ag.id === selectedAgentId ? ' selected' : '');
      el.id = 'desk-' + ag.id;
      el.style.setProperty('--agent-color', ag.color);
      el.innerHTML =
        '<div class="desk-head">' +
          '<div class="avatar-wrap">' +
            '<div class="avatar">' + ag.emoji + '</div>' +
            '<div><div class="agent-name">' + ag.name + '</div><div class="agent-role">' + ag.desk + '</div></div>' +
          '</div>' +
          '<div class="pulse-dot"></div>' +
        '</div>' +
        '<div class="status-badge" id="badge-' + ag.id + '">Hazır</div>' +
        '<div class="bubble" id="bubble-' + ag.id + '">Görev bekliyor...</div>';
      el.addEventListener('click', () => {
        selectedAgentId = ag.id;
        document.getElementById('selAgentLabel').textContent = ag.name;
        document.querySelectorAll('.desk').forEach(d => d.classList.remove('selected'));
        el.classList.add('selected');
      });
      floor.appendChild(el);
    }
  }

  function setDeskState(agentId, state, detail) {
    const desk = document.getElementById('desk-' + agentId);
    const badge = document.getElementById('badge-' + agentId);
    const bubble = document.getElementById('bubble-' + agentId);
    if (!desk) return;
    desk.classList.remove('active', 'done', 'error', 'waiting');
    if (['thinking', 'reading', 'editing', 'testing'].includes(state)) desk.classList.add('active');
    else if (state === 'waiting_approval') desk.classList.add('waiting');
    else if (state === 'done') desk.classList.add('done');
    else if (state === 'error') desk.classList.add('error');
    if (badge) badge.textContent = statusLabels[state] || state;
    if (bubble && detail) bubble.textContent = detail;
  }

  function appendFeed(title, meta, text, color) {
    const list = document.getElementById('feedList');
    const div = document.createElement('div');
    div.className = 'msg';
    div.style.borderLeftColor = color || '#0ea5a4';
    const metaEl = document.createElement('div');
    metaEl.className = 'msg-meta';
    metaEl.innerHTML = '<span>' + title + '</span><span>' + meta + '</span>';
    const bodyEl = document.createElement('div');
    bodyEl.className = 'msg-body';
    bodyEl.textContent = text;
    div.appendChild(metaEl);
    div.appendChild(bodyEl);
    list.appendChild(div);
    list.scrollTop = list.scrollHeight;
  }

  function setBusy(busy) {
    document.getElementById('btnTeam').disabled = busy;
    document.getElementById('btnSingle').disabled = busy;
    document.getElementById('btnStop').disabled = !busy;
    document.getElementById('runState').textContent = busy ? 'Ajanlar çalışıyor...' : 'Hazır';
  }

  document.getElementById('btnTeam').addEventListener('click', () => {
    const goal = document.getElementById('goalInput').value.trim();
    if (!goal) return;
    setBusy(true);
    vscode.postMessage({ type: 'runTeamMission', goal });
  });

  document.getElementById('btnSingle').addEventListener('click', () => {
    const goal = document.getElementById('goalInput').value.trim();
    if (!goal) return;
    setBusy(true);
    vscode.postMessage({ type: 'runSingleAgent', agentId: selectedAgentId, goal });
  });

  document.getElementById('btnStop').addEventListener('click', () => {
    vscode.postMessage({ type: 'stopAll' });
  });

  document.getElementById('btnClear').addEventListener('click', () => {
    document.getElementById('feedList').innerHTML = '';
    AGENTS.forEach(a => setDeskState(a.id, 'idle', 'Görev bekliyor...'));
  });

  document.querySelectorAll('.chip').forEach(ch => {
    ch.addEventListener('click', () => {
      const agId = ch.getAttribute('data-agent');
      const q = ch.getAttribute('data-q');
      selectedAgentId = agId;
      const ag = AGENTS.find(a => a.id === agId);
      if (ag) document.getElementById('selAgentLabel').textContent = ag.name;
      document.querySelectorAll('.desk').forEach(d => d.classList.remove('selected'));
      const d = document.getElementById('desk-' + agId);
      if (d) d.classList.add('selected');
      document.getElementById('goalInput').value = q;
    });
  });

  document.getElementById('btnApprove').addEventListener('click', () => {
    if (!pendingApprovalId) return;
    vscode.postMessage({ type: 'approvalResult', id: pendingApprovalId, approved: true });
    pendingApprovalId = null;
    document.getElementById('approvalCard').classList.remove('show');
  });

  document.getElementById('btnReject').addEventListener('click', () => {
    if (!pendingApprovalId) return;
    vscode.postMessage({ type: 'approvalResult', id: pendingApprovalId, approved: false });
    pendingApprovalId = null;
    document.getElementById('approvalCard').classList.remove('show');
  });

  window.addEventListener('message', (event) => {
    const msg = event.data || {};
    if (msg.type === 'agentStatus') {
      setDeskState(msg.agentId, msg.state, msg.detail);
    } else if (msg.type === 'feed') {
      appendFeed(msg.title, msg.meta || '', msg.text || '', msg.color);
    } else if (msg.type === 'requestApproval') {
      pendingApprovalId = msg.id;
      document.getElementById('approvalTitle').textContent =
        '⚠️ ' + msg.agentName + ' onay bekliyor: ' + msg.tool;
      document.getElementById('approvalPayload').textContent = JSON.stringify(msg.args, null, 2);
      document.getElementById('approvalCard').classList.add('show');
    } else if (msg.type === 'missionDone') {
      setBusy(false);
    }
  });

  renderDesks();
</script>
</body>
</html>`;
}

module.exports = { getOfficeWebviewHtml };
