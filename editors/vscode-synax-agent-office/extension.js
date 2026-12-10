'use strict';

const vscode = require('vscode');
const { AGENTS, runAgentTask, runTeamMission } = require('./agent-engine');
const { getOfficeWebviewHtml } = require('./office-webview');

let activeControllers = [];
let statusBarItem = null;
let editorPanel = null;
let sidebarView = null;
const pendingApprovals = new Map();

function getWorkspaceRoot() {
  const folders = vscode.workspace.workspaceFolders;
  return folders && folders.length > 0 ? folders[0].uri.fsPath : '';
}

function getWorkspaceName() {
  const folders = vscode.workspace.workspaceFolders;
  return folders && folders.length > 0 ? folders[0].name : 'Klasör Açık Değil';
}

function broadcast(msg) {
  if (sidebarView && sidebarView.webview) {
    sidebarView.webview.postMessage(msg);
  }
  if (editorPanel && editorPanel.webview) {
    editorPanel.webview.postMessage(msg);
  }
}

function updateStatusBar(text) {
  if (statusBarItem) {
    statusBarItem.text = `$(organization) ${text}`;
  }
}

function createApprovalPromise(agent, toolCall) {
  const cfg = vscode.workspace.getConfiguration('synaxOffice');
  if (cfg.get('autoApproveWrites', false)) {
    return Promise.resolve(true);
  }
  const id = `apr_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
  return new Promise((resolve) => {
    pendingApprovals.set(id, resolve);
    broadcast({
      type: 'requestApproval',
      id,
      agentName: `${agent.emoji} ${agent.name}`,
      tool: toolCall.tool,
      args: toolCall.args
    });
  });
}

function stopAllMissions() {
  for (const ctl of activeControllers) {
    ctl.cancelled = true;
  }
  activeControllers = [];
  for (const [, res] of pendingApprovals.entries()) {
    res(false);
  }
  pendingApprovals.clear();
  updateStatusBar('SYNAX Office: 5/5 Hazır');
  broadcast({ type: 'missionDone' });
}

async function handleWebviewMessage(msg) {
  if (!msg || typeof msg !== 'object') return;

  if (msg.type === 'approvalResult') {
    const resolver = pendingApprovals.get(msg.id);
    if (resolver) {
      pendingApprovals.delete(msg.id);
      resolver(Boolean(msg.approved));
    }
    return;
  }

  if (msg.type === 'stopAll') {
    stopAllMissions();
    broadcast({
      type: 'feed',
      title: '⏹ Sistem',
      meta: new Date().toLocaleTimeString(),
      text: 'Tüm aktif ajan görevleri durduruldu.',
      color: '#f43f5e'
    });
    return;
  }

  const cfg = vscode.workspace.getConfiguration('synaxOffice');
  const apiUrl = cfg.get('apiUrl', 'https://chat.synaxcode.com/api.php');
  const modelOverride = cfg.get('model', 'synax-omni-ultra');
  const workspaceRoot = getWorkspaceRoot();

  const ctl = { cancelled: false };
  activeControllers.push(ctl);

  const commonOpts = {
    workspaceRoot,
    apiUrl,
    modelOverride,
    isCancelled: () => ctl.cancelled,
    onStatus: (agentId, state, detail) => {
      broadcast({ type: 'agentStatus', agentId, state, detail });
      const ag = AGENTS.find((a) => a.id === agentId);
      if (ag && state !== 'done' && state !== 'idle') {
        updateStatusBar(`SYNAX Office: ${ag.name} çalışıyor...`);
      }
    },
    onLog: (agentId, line) => {
      const ag = AGENTS.find((a) => a.id === agentId);
      broadcast({
        type: 'feed',
        title: `${ag ? ag.emoji + ' ' + ag.name : agentId} · Araç`,
        meta: new Date().toLocaleTimeString(),
        text: line,
        color: ag ? ag.color : '#0ea5a4'
      });
    },
    requestApproval: (agent, toolCall) => createApprovalPromise(agent, toolCall)
  };

  try {
    if (msg.type === 'runSingleAgent') {
      const ag = AGENTS.find((a) => a.id === msg.agentId) || AGENTS[0];
      broadcast({
        type: 'feed',
        title: `🎯 Görev → ${ag.emoji} ${ag.name}`,
        meta: new Date().toLocaleTimeString(),
        text: msg.goal,
        color: ag.color
      });
      const res = await runAgentTask({ ...commonOpts, agentId: ag.id, goal: msg.goal });
      broadcast({
        type: 'feed',
        title: `${ag.emoji} ${ag.name} Raporu`,
        meta: `${(res.elapsedMs / 1000).toFixed(1)}s · ${res.toolsUsed.length} araç`,
        text: res.report,
        color: ag.color
      });
    } else if (msg.type === 'runTeamMission') {
      broadcast({
        type: 'feed',
        title: '🚀 Takım Görevi Başlatıldı (Mimar → Kodlayıcı → Güvenlik → Testçi)',
        meta: new Date().toLocaleTimeString(),
        text: msg.goal,
        color: '#8ee2db'
      });
      await runTeamMission({
        ...commonOpts,
        goal: msg.goal,
        onStageComplete: (res) => {
          const ag = AGENTS.find((a) => a.id === res.agentId);
          broadcast({
            type: 'feed',
            title: `${ag ? ag.emoji + ' ' + ag.name : res.agentId} Tamamladı`,
            meta: `${(res.elapsedMs / 1000).toFixed(1)}s · ${res.toolsUsed.length} araç`,
            text: res.report,
            color: ag ? ag.color : '#10b981'
          });
        }
      });
    }
  } finally {
    activeControllers = activeControllers.filter((c) => c !== ctl);
    updateStatusBar('SYNAX Office: 5/5 Hazır');
    broadcast({ type: 'missionDone' });
  }
}

function openFullScreenOffice(context) {
  if (editorPanel) {
    editorPanel.reveal(vscode.ViewColumn.One);
    return;
  }
  editorPanel = vscode.window.createWebviewPanel(
    'synaxAgentOfficePanel',
    '🏢 SYNAX Agent Office',
    vscode.ViewColumn.One,
    { enableScripts: true, retainContextWhenHidden: true }
  );
  editorPanel.webview.html = getOfficeWebviewHtml(AGENTS, getWorkspaceName());
  editorPanel.webview.onDidReceiveMessage(handleWebviewMessage, undefined, context.subscriptions);
  editorPanel.onDidDispose(() => {
    editorPanel = null;
  }, null, context.subscriptions);
}

function activate(context) {
  statusBarItem = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 98);
  statusBarItem.command = 'synaxOffice.openOffice';
  statusBarItem.tooltip = 'SYNAX Agent Office (5 Gerçek Çalışan Ajan)';
  updateStatusBar('SYNAX Office: 5/5 Hazır');
  statusBarItem.show();
  context.subscriptions.push(statusBarItem);

  const sidebarProvider = {
    resolveWebviewView(webviewView) {
      sidebarView = webviewView;
      webviewView.webview.options = { enableScripts: true };
      webviewView.webview.html = getOfficeWebviewHtml(AGENTS, getWorkspaceName());
      webviewView.webview.onDidReceiveMessage(handleWebviewMessage, undefined, context.subscriptions);
    }
  };

  context.subscriptions.push(
    vscode.window.registerWebviewViewProvider('synaxOffice.sidebarView', sidebarProvider, {
      webviewOptions: { retainContextWhenHidden: true }
    }),
    vscode.commands.registerCommand('synaxOffice.openOffice', () => openFullScreenOffice(context)),
    vscode.commands.registerCommand('synaxOffice.stopAllAgents', () => stopAllMissions()),
    vscode.commands.registerCommand('synaxOffice.runTeamMission', async () => {
      const goal = await vscode.window.showInputBox({
        prompt: 'SYNAX Agent Office Takım Görevi (Mimar → Kodlayıcı → Güvenlik → Testçi)',
        placeHolder: 'Örn: src/ klasörünü incele, hataları düzelt ve testleri çalıştır'
      });
      if (!goal) return;
      openFullScreenOffice(context);
      await handleWebviewMessage({ type: 'runTeamMission', goal });
    })
  );
}

function deactivate() {
  stopAllMissions();
}

module.exports = { activate, deactivate };
