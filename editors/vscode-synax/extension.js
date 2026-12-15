const { chatEnvironment, findChatScript } = require('./chat-config');
const vscode = require('vscode');
const child_process = require('child_process');
const https = require('https');
const os = require('os');
const path = require('path');
const fs = require('fs');

/**
 * SYNAX Chat & Studio IDE — Autonomous AI Chat Application & Zero-Drift Compiler
 * Version: 2.0.0
 */
function activate(context) {
    console.log('[SYNAX] VS Code Chat Application v2.0.0 activated.');

    const provider = new SynaxChatViewProvider(context.extensionUri, context);
    context.subscriptions.push(
        vscode.window.registerWebviewViewProvider(SynaxChatViewProvider.viewType, provider, {
            webviewOptions: { retainContextWhenHidden: true }
        }),
        vscode.window.registerWebviewViewProvider('synax.chatViewSecondary', provider, {
            webviewOptions: { retainContextWhenHidden: true }
        })
    );

    // ─────────────────────────────────────────────────────────────────
    // CodeLens Provider: Live inline action buttons above kernel & intent
    // ─────────────────────────────────────────────────────────────────
    context.subscriptions.push(
        vscode.languages.registerCodeLensProvider({ language: 'synax' }, {
            provideCodeLenses(document, token) {
                const lenses = [];
                const text = document.getText();
                const lines = text.split('\n');

                for (let i = 0; i < lines.length; i++) {
                    const line = lines[i];

                    // Kernel definition CodeLens
                    const mKernel = line.match(/^\s*kernel\s+([A-Za-z0-9_]+)/);
                    if (mKernel) {
                        const kName = mKernel[1];
                        const range = new vscode.Range(i, 0, i, line.length);
                        lenses.push(new vscode.CodeLens(range, {
                            title: `▶️ SYNAX Çalıştır & Doğrula (0-ULP Run)`,
                            command: 'synax.runKernel',
                            arguments: [document.uri.toString(), kName, i]
                        }));
                        lenses.push(new vscode.CodeLens(range, {
                            title: `⚡ SYNAX Evrimi Yarıştır: [ARM64 NEON / AVX2] [Arena]`,
                            command: 'synax.evolveKernel',
                            arguments: [document.uri.toString(), kName, i]
                        }));
                    }

                    // Intent declaration CodeLens
                    const mIntent = line.match(/^\s*intent\s+"([^"]+)"/);
                    if (mIntent) {
                        const intentDesc = mIntent[1];
                        const short = intentDesc.length > 32 ? intentDesc.slice(0, 32) + '...' : intentDesc;
                        const range = new vscode.Range(i, 0, i, line.length);
                        lenses.push(new vscode.CodeLens(range, {
                            title: `🧬 Niyetten Otonom Sentezle: "${short}"`,
                            command: 'synax.synthesizeFromIntent',
                            arguments: [document.uri.toString(), i, intentDesc]
                        }));
                    }
                }
                return lenses;
            }
        })
    );

    // ─────────────────────────────────────────────────────────────────
    // Completion Item Provider: Neuro-Symbolic intelligent completions
    // ─────────────────────────────────────────────────────────────────
    context.subscriptions.push(
        vscode.languages.registerCompletionItemProvider(
            { language: 'synax' },
            {
                provideCompletionItems(document, position, token, ctx) {
                    const items = [];

                    // intent snippet
                    const itemIntent = new vscode.CompletionItem('intent', vscode.CompletionItemKind.Snippet);
                    itemIntent.detail = 'SYNAX Nöro-Sembolik Niyet Deklarasyonu';
                    itemIntent.documentation = new vscode.MarkdownString('Doğal dilde klinik veya matematiksel niyeti belirtir; LLM ve genetik mutator 4 farklı kod varyantı üretir.');
                    itemIntent.insertText = new vscode.SnippetString('intent "${1:klinik veya sensör işlem niyeti}"\nsafety {\n    nonfinite = heal(0.0)\n    clamp = (${2:-50.0}, ${3:300.0})\n}\n');
                    items.push(itemIntent);

                    // kernel snippet
                    const itemKernel = new vscode.CompletionItem('kernel', vscode.CompletionItemKind.Snippet);
                    itemKernel.detail = 'SYNAX Soma Çekirdeği';
                    itemKernel.insertText = new vscode.SnippetString('kernel ${1:name}(${2:a: tensor<f32, N>}):\n    safety {\n        nonfinite = heal(0.0)\n    }\n    let ${3:result} = ${4:a}\n    return ${3:result}\n');
                    items.push(itemKernel);

                    // safety snippet
                    const itemSafety = new vscode.CompletionItem('safety', vscode.CompletionItemKind.Snippet);
                    itemSafety.detail = 'Ranvier Düğümü İmmün Kalkanı';
                    itemSafety.insertText = new vscode.SnippetString('safety {\n    nonfinite = ${1|heal(0.0),reject,zero_output|}\n    clamp = (${2:0.0}, ${3:300.0})\n}\n');
                    items.push(itemSafety);

                    // builtins
                    const funcs = [
                        ['select', 'select(cond, val_true, val_false) - Dallanmasız Koşullu Seçici (Branchless Mux)', 'select(${1:cond}, ${2:val_true}, ${3:val_false})'],
                        ['fma', 'fma(a, b, c) - Birleşik Çarpma-Toplama (a * b + c)', 'fma(${1:a}, ${2:b}, ${3:c})'],
                        ['clamp', 'clamp(x, lo, hi) - Akson Eşikleme', 'clamp(${1:x}, ${2:0.0}, ${3:300.0})'],
                        ['relu', 'relu(x) - Doğrultucu Eşik Fonksiyonu', 'relu(${1:x})'],
                        ['sigmoid', 'sigmoid(x) - Lojistik Nöral Kapı', 'sigmoid(${1:x})'],
                        ['tanh', 'tanh(x) - Hiperbolik Tanjant Aktivasyonu', 'tanh(${1:x})'],
                        ['sum', 'sum(x) - Dendritik Uzaysal & Zamansal Toplama', 'sum(${1:x})'],
                        ['mean', 'mean(x) - Dendritik Ortalama Potansiyel', 'mean(${1:x})'],
                        ['l2_norm', 'l2_norm(x) - Dendritik Sinyal Enerjisi (L2 Norm)', 'l2_norm(${1:x})'],
                        ['dot', 'dot(a, b) - Sinaptik Nokta Çarpımı', 'dot(${1:a}, ${2:b})'],
                    ];
                    for (const [name, detail, snip] of funcs) {
                        const it = new vscode.CompletionItem(name, vscode.CompletionItemKind.Function);
                        it.detail = detail;
                        it.insertText = new vscode.SnippetString(snip);
                        items.push(it);
                    }

                    return items;
                }
            },
            '"', '{', '(', ' '
        )
    );

    // ─────────────────────────────────────────────────────────────────
    // Commands Registration
    // ─────────────────────────────────────────────────────────────────
    context.subscriptions.push(
        vscode.commands.registerCommand('synax.openChat', () => {
            vscode.commands.executeCommand('workbench.view.extension.synax-sidebar');
            provider.switchTab('chat');
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('synax.openEvolutionArena', () => {
            vscode.commands.executeCommand('workbench.view.extension.synax-sidebar');
            provider.switchTab('arena');
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('synax.evolveKernel', async (uriStr, kernelName, line) => {
            vscode.commands.executeCommand('workbench.view.extension.synax-sidebar');
            provider.switchTab('arena');
            const editor = vscode.window.activeTextEditor;
            const code = editor ? editor.document.getText() : '';
            await provider.evolveActiveKernel(code, kernelName);
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('synax.synthesizeFromIntent', async (uriStr, line, intentDesc) => {
            let intent = intentDesc;
            if (!intent) {
                intent = await vscode.window.showInputBox({
                    prompt: 'Otonom Kod Sentezi İçin Klinik / Matematiksel Niyetinizi Girin:',
                    placeHolder: 'örn: kan basıncı ile intrakraniyal basınç farkının pozitif kısmını al'
                });
            }
            if (!intent) return;

            vscode.window.withProgress({
                location: vscode.ProgressLocation.Notification,
                title: `🧬 SYNAX: "${intent}" niyetinden 4 aday algoritma sentezleniyor...`,
                cancellable: false
            }, async () => {
                const res = await provider.synthesizeFromIntent(intent);
                if (res && res.best_code) {
                    const editor = vscode.window.activeTextEditor;
                    if (editor) {
                        editor.edit(editBuilder => {
                            const pos = editor.selection.active;
                            editBuilder.insert(pos, '\n' + res.best_code + '\n');
                        });
                        vscode.window.showInformationMessage(`✓ SYNAX: Sentezlenen doğrulanmış çekirdek editöre eklendi! (Varyant: ${res.winner_id})`);
                    }
                }
            });
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('synax.showArenaReport', () => {
            vscode.commands.executeCommand('workbench.view.extension.synax-sidebar');
            provider.switchTab('arena');
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('synax.toggleDreamMode', () => {
            provider.toggleDreamMode();
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('synax.teachSkill', async () => {
            const concept = await vscode.window.showInputBox({
                prompt: 'Edinilecek Yeni Becerinin / Kavramın Adı:',
                placeHolder: 'örn: serebral_oksijen_indeksi'
            });
            if (!concept) return;

            const formula = await vscode.window.showInputBox({
                prompt: `'${concept}' Becerisinin Matematiksel / Nöral Formülü:`,
                placeHolder: 'örn: relu(a - b) * 0.75 + bias'
            });
            if (!formula) return;

            provider.teachSkillDirect(concept, formula);
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('synax.runKernel', async () => {
            vscode.commands.executeCommand('workbench.view.extension.synax-sidebar');
            provider.switchTab('chat');
            const editor = vscode.window.activeTextEditor;
            const code = editor ? editor.document.getText() : '';
            await provider._handleUserMessage(code ? `/run ${code}` : '/run');
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('synax.compileCurrent', () => {
            const editor = vscode.window.activeTextEditor;
            if (!editor) {
                vscode.window.showWarningMessage('Aktif bir SYNAX (.sx) dosyası açık değil.');
                return;
            }
            provider.compileCurrentDocument(editor.document.getText());
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('synax.checkCurrent', () => {
            const editor = vscode.window.activeTextEditor;
            if (!editor) return;
            provider.checkCurrentDocument(editor.document.fileName);
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('synax.openAgent', () => {
            const { cwd } = provider._findSynaxPath();
            const folder = vscode.workspace.workspaceFolders?.[0]?.uri.fsPath || cwd;
            const term = vscode.window.createTerminal({
                name: 'SYNAX Code Agent', cwd: folder,
                env: { PYTHONPATH: [cwd, path.join(cwd, 'src')].join(path.delimiter) }
            });
            term.show();
            term.sendText(`"${provider._findPythonBin()}" -m synax.agent`);
        })
    );

    const chatStatusBar = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 101);
    chatStatusBar.text = '$(comment-discussion) SYNAX Chat';
    chatStatusBar.tooltip = 'SYNAX AI Sohbet Uygulamasını Aç (Cmd+Shift+Y | Biyomedikal Zero-Drift, Token Shield, Context Vault)';
    chatStatusBar.command = 'synax.openChatEditor';
    chatStatusBar.show();
    context.subscriptions.push(chatStatusBar);

    const studioStatusBar = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 100);
    studioStatusBar.text = '$(rocket) SYNAX Studio IDE';
    studioStatusBar.tooltip = 'Tam Ekran SYNAX Studio Uygulamasını Aç (E-Graph, Formel Kanıtlayıcı, Silikon Derleyici & Ajan)';
    studioStatusBar.command = 'synax.openStudio';
    studioStatusBar.show();
    context.subscriptions.push(studioStatusBar);

    context.subscriptions.push(
        vscode.commands.registerCommand('synax.openChatEditor', () => {
            provider.openFullChatEditorPanel();
        }),
        vscode.commands.registerCommand('synax.newChatSession', async () => {
            provider.openFullChatEditorPanel();
            await provider._handleUserMessage('/reset');
        }),
        vscode.commands.registerCommand('synax.runBiomedAutocal', async () => {
            provider.openFullChatEditorPanel();
            await provider._handleUserMessage('/calibrate ecg');
        }),
        vscode.commands.registerCommand('synax.runTokenShield', async () => {
            provider.openFullChatEditorPanel();
            await provider._handleUserMessage('/shield');
        }),
        vscode.commands.registerCommand('synax.runContextVault', async () => {
            provider.openFullChatEditorPanel();
            await provider._handleUserMessage('/vault');
        }),
        vscode.commands.registerCommand('synax.sovereignVision', async () => {
            const topic = await vscode.window.showInputBox({
                prompt: 'SYNAX Sovereign Vision 2.0 (Yerel 1024×1024 Görsel): Ne çizelim?',
                placeHolder: 'örn: İstanbul boğazında gün batımı'
            });
            if (!topic) return;
            provider.openFullChatEditorPanel();
            await provider._handleUserMessage(`/vision ${topic}`);
        }),
        vscode.commands.registerCommand('synax.sovereignVoice', async () => {
            const topic = await vscode.window.showInputBox({
                prompt: 'SYNAX Sovereign Voice 2.0 (Yerel Türkçe MP3): Ne seslendirelim?',
                placeHolder: 'örn: Acil serviste sepsis ilk 1 saat yaklaşımı'
            });
            if (!topic) return;
            provider.openFullChatEditorPanel();
            await provider._handleUserMessage(`/ses ${topic}`);
        }),
        vscode.commands.registerCommand('synax.sovereignReels', async () => {
            const topic = await vscode.window.showInputBox({
                prompt: 'SYNAX Sovereign Reels 2.0 (Yerel Görsel + Türkçe Ses + MP4): Konu nedir?',
                placeHolder: 'örn: Acil tıpta yapay zeka'
            });
            if (!topic) return;
            provider.openFullChatEditorPanel();
            await provider._handleUserMessage(`/reels ${topic}`);
        }),
        vscode.commands.registerCommand('synax.openStudio', () => {
            provider.openFullStudioPanel();
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('synax.reconnectBackend', () => {
            provider._restartBackend();
            vscode.window.showInformationMessage('🔄 SYNAX Backend bağlantısı yenilendi.');
        })
    );

    context.subscriptions.push(
        vscode.commands.registerCommand('synax.disconnectBackend', () => {
            provider._disconnectBackend();
            vscode.window.showInformationMessage('⏹️ SYNAX Backend bağlantısı kesildi.');
        })
    );
}

class SynaxChatViewProvider {
    static viewType = 'synax.chatView';

    constructor(extensionUri, context) {
        this._extensionUri = extensionUri;
        this._context = context;
        this._view = undefined;
        this._chatPanel = null;
        this._proc = null;
        this._rpcPending = new Map();
        this._rpcId = 0;
        this._dreamModeEnabled = true;
        this._manualDisconnect = false;
        this._lastHtml = '';
        this._pendingApprovals = new Map();
        this._autoApproveSession = false;
    }

    _attachWebviewListeners(webview) {
        webview.onDidReceiveMessage(async (data) => {
            switch (data.type) {
                case 'synaxChatSend':
                    if (data.payload && data.payload.computer_access) {
                        await this._runSynaxComputerAgent(webview, data.payload);
                    } else {
                        await this._streamSynaxCloudChat(webview, data.payload || {});
                    }
                    break;
                case 'toolApprovalResponse': {
                    const resolver = this._pendingApprovals.get(data.approvalId);
                    if (resolver) {
                        this._pendingApprovals.delete(data.approvalId);
                        if (data.autoApproveAll) this._autoApproveSession = true;
                        resolver(!!data.approved);
                    }
                    break;
                }
                case 'setAutoApprove':
                    this._autoApproveSession = !!data.enabled;
                    break;
                case 'sendMessage':
                    await this._handleUserMessage(data.text);
                    break;
                case 'insertCode':
                    await this._insertCodeToActiveEditor(data.code);
                    break;
                case 'compileCode':
                    await this.compileCurrentDocument(data.code);
                    break;
                case 'evolveCode':
                    await this.evolveActiveKernel(data.code, data.kernelName);
                    break;
                case 'synthesizeIntent':
                    await this.synthesizeFromIntent(data.intent);
                    break;
                case 'toggleDream':
                    this.toggleDreamMode();
                    break;
                case 'ready':
                    if (this._proc && !this._proc.killed) {
                        this._postToWebview({ type: 'status', connected: true });
                    } else if (!this._manualDisconnect) {
                        this._ensureBackend();
                    } else {
                        this._postToWebview({ type: 'status', connected: false });
                    }
                    break;
                case 'reconnect':
                    this._restartBackend();
                    break;
                case 'disconnect':
                    this._disconnectBackend();
                    break;
                case 'openStudio':
                    this.openFullStudioPanel();
                    break;
                case 'openChatEditor':
                    this.openFullChatEditorPanel();
                    break;
                case 'getAuthState':
                    this._sendAuthState(webview);
                    break;
                case 'founderLogin':
                    await this._handleFounderLogin(webview, data.passkey || '', data.totp || '');
                    break;
                case 'founderLogout':
                    await this._handleFounderLogout(webview);
                    break;
                case 'refreshCredits':
                    await this._handleRefreshCredits(webview);
                    break;
            }
        });
    }

    _getFounderToken() {
        return this._context ? String(this._context.globalState.get('synax.sovereignToken', '') || '') : '';
    }

    _getGuestId() {
        if (!this._context) return 'synax_vscode_ext_v7';
        let gid = String(this._context.globalState.get('synax.guestId', '') || '');
        if (!gid) {
            gid = 'synax_vsc_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 8);
            this._context.globalState.update('synax.guestId', gid);
        }
        return gid;
    }

    _sendAuthState(webview, extra = {}) {
        const token = this._getFounderToken();
        const isFounder = token.length > 10;
        webview.postMessage({
            type: 'authState',
            isFounder,
            guestId: this._getGuestId(),
            ...extra
        });
    }

    async _handleFounderLogin(webview, passkey, totp) {
        try {
            const res = await this._callSynaxCloudJson({
                action: 'verify_sovereign',
                sovereign_passkey: String(passkey || ''),
                totp_code: String(totp || '').trim()
            });
            if (res && res.authorized && res.sovereign_token) {
                if (this._context) {
                    await this._context.globalState.update('synax.sovereignToken', String(res.sovereign_token));
                }
                vscode.window.showInformationMessage('👑 SYNAX Kurucu oturumu açıldı (Sınırsız Kredi aktif).');
                this._sendAuthState(webview, { loginOk: true, message: 'Kurucu oturumu aktif (Sınırsız Kredi).' });
            } else {
                const errMsg = (res && res.error) ? res.error : 'Kurucu doğrulaması başarısız.';
                this._sendAuthState(webview, { loginOk: false, error: errMsg });
            }
        } catch (err) {
            this._sendAuthState(webview, { loginOk: false, error: err.message || 'Bağlantı hatası.' });
        }
    }

    async _handleFounderLogout(webview) {
        if (this._context) {
            await this._context.globalState.update('synax.sovereignToken', '');
        }
        vscode.window.showInformationMessage('SYNAX Kurucu oturumu kapatıldı.');
        this._sendAuthState(webview, { message: 'Kurucu oturumu kapatıldı.' });
    }

    async _handleRefreshCredits(webview) {
        const newGid = 'synax_vsc_' + Date.now().toString(36) + '_' + Math.random().toString(36).slice(2, 8);
        if (this._context) {
            await this._context.globalState.update('synax.guestId', newGid);
        }
        const isFounder = this._getFounderToken().length > 10;
        const msg = isFounder
            ? '👑 Kurucu oturumu zaten sınırsız krediye sahip.'
            : '🔄 Kredi oturumu yenilendi! Yeni ücretsiz kullanım kotanız hazır.';
        vscode.window.showInformationMessage(msg);
        this._sendAuthState(webview, { creditsRefreshed: true, message: msg });
    }

    resolveWebviewView(webviewView, context, _token) {
        this._view = webviewView;

        webviewView.webview.options = {
            enableScripts: true,
            localResourceRoots: [this._extensionUri]
        };

        this._lastHtml = this._getHtmlForWebview();
        webviewView.webview.html = this._lastHtml;
        this._attachWebviewListeners(webviewView.webview);
    }

    openFullChatEditorPanel() {
        if (this._chatPanel) {
            this._chatPanel.reveal(vscode.ViewColumn.One);
            return;
        }
        const panel = vscode.window.createWebviewPanel(
            'synaxChatEditorPanel',
            'SYNAX Chat 2.0',
            vscode.ViewColumn.One,
            { enableScripts: true, retainContextWhenHidden: true, localResourceRoots: [this._extensionUri] }
        );
        const iconPath = vscode.Uri.joinPath(this._extensionUri, 'media', 'synax-logo-color.svg');
        panel.iconPath = { light: iconPath, dark: iconPath };
        panel.webview.html = this._getHtmlForWebview();
        this._chatPanel = panel;
        this._attachWebviewListeners(panel.webview);
        panel.onDidDispose(() => {
            this._chatPanel = null;
        });
    }

    async _streamSynaxCloudChat(webview, payload) {
        let prompt = String(payload.prompt || '').trim();
        if (payload.include_editor_context) {
            const ed = vscode.window.activeTextEditor;
            if (ed && ed.document) {
                const fileName = path.basename(ed.document.fileName || 'untitled');
                const langId = ed.document.languageId || 'plaintext';
                const selText = ed.selection && !ed.selection.isEmpty ? ed.document.getText(ed.selection) : '';
                const codeText = (selText || ed.document.getText() || '').slice(0, 10000);
                if (codeText.trim()) {
                    prompt = `Aktif VS Code Dosyası: ${fileName} (${langId})${selText ? ' [Seçili Kod]' : ''}\n\`\`\`${langId}\n${codeText}\n\`\`\`\n\nKullanıcı İsteği: ${prompt}`;
                }
            }
        }

        const founderToken = this._getFounderToken();
        const bodyStr = JSON.stringify({
            prompt,
            messages: Array.isArray(payload.messages) ? payload.messages : [],
            user_model: payload.user_model || 'synax-silicon-code',
            web_search: !!payload.web_search,
            deep_think: !!payload.deep_think,
            image_data_url: payload.image_data_url || '',
            guest_id: this._getGuestId(),
            sovereign_token: founderToken,
            stream: true
        });

        const reqHeaders = {
            'Content-Type': 'application/json',
            'Accept': 'text/event-stream, application/json',
            'Origin': 'https://code.synaxcode.com',
            'Content-Length': Buffer.byteLength(bodyStr)
        };
        if (founderToken) reqHeaders['X-Synax-Sovereign-Token'] = founderToken;

        const req = https.request({
            hostname: 'chat.synaxcode.com',
            path: '/api.php',
            method: 'POST',
            headers: reqHeaders,
            timeout: 110000
        }, (res) => {
            const ct = String(res.headers['content-type'] || '').toLowerCase();
            if (ct.includes('text/event-stream')) {
                let buf = '';
                let evName = 'message';
                let acc = '';
                let modelLabel = 'SYNAX 2.0';
                let finished = false;
                res.setEncoding('utf8');
                res.on('data', (chunk) => {
                    buf += chunk;
                    let idx;
                    while ((idx = buf.indexOf('\n')) !== -1) {
                        const line = buf.slice(0, idx).trim();
                        buf = buf.slice(idx + 1);
                        if (line.startsWith('event:')) {
                            evName = line.slice(6).trim();
                        } else if (line.startsWith('data:')) {
                            try {
                                const d = JSON.parse(line.slice(5).trim());
                                if (evName === 'meta' && d.model_label) modelLabel = d.model_label;
                                else if (evName === 'delta' && d.token) {
                                    acc += d.token;
                                    webview.postMessage({ type: 'chatDelta', token: d.token });
                                } else if (evName === 'done') {
                                    finished = true;
                                    webview.postMessage({ type: 'chatDone', reply: d.reply || acc, model_label: d.model_label || modelLabel, quota: d.quota || null });
                                } else if (evName === 'error') {
                                    finished = true;
                                    webview.postMessage({ type: 'chatError', error: d.reply || d.error || 'Yanıt alınamadı.' });
                                }
                            } catch (_) {}
                        }
                    }
                });
                res.on('end', () => {
                    if (!finished) {
                        if (acc.trim()) webview.postMessage({ type: 'chatDone', reply: acc, model_label: modelLabel });
                        else webview.postMessage({ type: 'chatError', error: 'Sunucu yanıtı boş döndü.' });
                    }
                });
            } else {
                let raw = '';
                res.setEncoding('utf8');
                res.on('data', (c) => { raw += c; });
                res.on('end', () => {
                    try {
                        const d = JSON.parse(raw);
                        if (d.reply) webview.postMessage({ type: 'chatDone', reply: d.reply, model_label: d.model_label || 'SYNAX 2.0' });
                        else webview.postMessage({ type: 'chatError', error: d.error || `HTTP ${res.statusCode}` });
                    } catch (e) {
                        webview.postMessage({ type: 'chatError', error: `HTTP ${res.statusCode}` });
                    }
                });
            }
        });
        req.on('timeout', () => { req.destroy(); webview.postMessage({ type: 'chatError', error: 'İstek zaman aşımına uğradı.' }); });
        req.on('error', (err) => { webview.postMessage({ type: 'chatError', error: err.message }); });
        req.write(bodyStr);
        req.end();
    }

    _getWorkspaceRoot() {
        const folders = vscode.workspace.workspaceFolders;
        if (folders && folders.length > 0) return folders[0].uri.fsPath;
        const ed = vscode.window.activeTextEditor;
        if (ed && ed.document && ed.document.fileName && !ed.document.isUntitled) {
            return path.dirname(ed.document.fileName);
        }
        return os.homedir();
    }

    _resolveSafePath(rootDir, relPath) {
        const clean = String(relPath || '.').trim();
        const target = path.isAbsolute(clean) ? path.normalize(clean) : path.resolve(rootDir, clean);
        return target;
    }

    _isDangerousCommand(cmd) {
        const s = String(cmd || '').toLowerCase();
        const blocked = [
            /\brm\s+-[a-z]*r[a-z]*f[a-z]*\s+(\/|~|\$home|\*)/i,
            /\bsudo\b/i,
            /\bmkfs\b/i,
            /\bdd\s+if=/i,
            /:\(\)\s*\{/,
            /\b(shutdown|reboot|halt|poweroff)\b/i,
            /\bchmod\s+-r\s+777\s+\//i,
            /\bcurl\b.*\|\s*(sh|bash|zsh)\b/i
        ];
        return blocked.some((rx) => rx.test(s));
    }

    _requestToolApproval(webview, toolName, summary, detail) {
        if (this._autoApproveSession) return Promise.resolve(true);
        const approvalId = 'apr_' + Date.now() + '_' + Math.random().toString(36).slice(2, 7);
        return new Promise((resolve) => {
            this._pendingApprovals.set(approvalId, resolve);
            webview.postMessage({
                type: 'toolApprovalRequest',
                approvalId,
                tool: toolName,
                summary,
                detail: String(detail || '').slice(0, 600)
            });
        });
    }

    async _execLocalTool(webview, toolName, args, rootDir) {
        args = args || {};
        if (toolName === 'list_files') {
            const dir = this._resolveSafePath(rootDir, args.dir || '.');
            if (!fs.existsSync(dir)) return { ok: false, output: `Dizin bulunamadı: ${dir}` };
            const items = [];
            const walk = (cur, depth) => {
                if (depth > 2 || items.length >= 120) return;
                let entries = [];
                try { entries = fs.readdirSync(cur, { withFileTypes: true }); } catch (_) { return; }
                for (const ent of entries) {
                    if (items.length >= 120) break;
                    if (ent.name === '.git' || ent.name === 'node_modules' || ent.name === '__pycache__' || ent.name === '.venv') continue;
                    const full = path.join(cur, ent.name);
                    const rel = path.relative(rootDir, full) || ent.name;
                    items.push(ent.isDirectory() ? rel + '/' : rel);
                    if (ent.isDirectory()) walk(full, depth + 1);
                }
            };
            walk(dir, 0);
            return { ok: true, output: items.join('\n') || '(boş dizin)' };
        }

        if (toolName === 'read_file') {
            const fp = this._resolveSafePath(rootDir, args.path || '');
            if (!args.path || !fs.existsSync(fp)) return { ok: false, output: `Dosya bulunamadı: ${args.path}` };
            const stat = fs.statSync(fp);
            if (stat.isDirectory()) return { ok: false, output: `Bu bir dizin, dosya değil: ${args.path}` };
            const raw = fs.readFileSync(fp, 'utf8');
            return { ok: true, output: raw.length > 14000 ? raw.slice(0, 14000) + '\n...[kısaltıldı]' : raw };
        }

        if (toolName === 'search_text') {
            const q = String(args.query || '').trim().toLowerCase();
            if (!q) return { ok: false, output: 'Arama sorgusu boş.' };
            const dir = this._resolveSafePath(rootDir, args.dir || '.');
            const hits = [];
            const scan = (cur, depth) => {
                if (depth > 3 || hits.length >= 35) return;
                let entries = [];
                try { entries = fs.readdirSync(cur, { withFileTypes: true }); } catch (_) { return; }
                for (const ent of entries) {
                    if (hits.length >= 35) break;
                    if (ent.name === '.git' || ent.name === 'node_modules' || ent.name === '__pycache__') continue;
                    const full = path.join(cur, ent.name);
                    if (ent.isDirectory()) { scan(full, depth + 1); continue; }
                    try {
                        const st = fs.statSync(full);
                        if (st.size > 250000) continue;
                        const lines = fs.readFileSync(full, 'utf8').split('\n');
                        lines.forEach((ln, idx) => {
                            if (hits.length < 35 && ln.toLowerCase().includes(q)) {
                                hits.push(`${path.relative(rootDir, full)}:${idx + 1}: ${ln.trim().slice(0, 120)}`);
                            }
                        });
                    } catch (_) {}
                }
            };
            scan(dir, 0);
            return { ok: true, output: hits.join('\n') || 'Eşleşme bulunamadı.' };
        }

        if (toolName === 'edit_file') {
            const fp = this._resolveSafePath(rootDir, args.path || '');
            const target = String(args.target ?? '');
            const replacement = String(args.replacement ?? '');
            const rel = path.relative(rootDir, fp) || fp;
            if (!args.path || !fs.existsSync(fp)) return { ok: false, output: `Dosya bulunamadı: ${args.path}` };
            if (!target) return { ok: false, output: 'edit_file için `target` metni gereklidir.' };
            const original = fs.readFileSync(fp, 'utf8');
            if (!original.includes(target)) {
                return { ok: false, output: `Hedef metin dosyada birebir bulunamadı (${rel}). Önce read_file ile güncel içeriği okuyun.` };
            }
            const diffPreview = target.split('\n').slice(0, 8).map(l => '- ' + l).join('\n')
                + '\n'
                + replacement.split('\n').slice(0, 8).map(l => '+ ' + l).join('\n');
            const approved = await this._requestToolApproval(
                webview, 'edit_file',
                `Cerrahi yama uygulanacak: ${rel}`,
                diffPreview
            );
            if (!approved) return { ok: false, output: 'Kullanıcı cerrahi yamayı reddetti.' };
            const updated = original.replace(target, () => replacement);
            fs.writeFileSync(fp, updated, 'utf8');
            try {
                const doc = await vscode.workspace.openTextDocument(fp);
                await vscode.window.showTextDocument(doc, { preview: false, preserveFocus: true });
            } catch (_) {}
            return { ok: true, output: `✓ Cerrahi yama uygulandı: ${rel}` };
        }

        if (toolName === 'write_file') {
            const fp = this._resolveSafePath(rootDir, args.path || '');
            const content = String(args.content ?? '');
            const rel = path.relative(rootDir, fp) || fp;
            const approved = await this._requestToolApproval(
                webview, 'write_file',
                `Dosya yazılacak: ${rel} (${content.length} karakter)`,
                content.slice(0, 400)
            );
            if (!approved) return { ok: false, output: 'Kullanıcı dosya yazma işlemini reddetti.' };
            fs.mkdirSync(path.dirname(fp), { recursive: true });
            fs.writeFileSync(fp, content, 'utf8');
            try {
                const doc = await vscode.workspace.openTextDocument(fp);
                await vscode.window.showTextDocument(doc, { preview: false, preserveFocus: true });
            } catch (_) {}
            return { ok: true, output: `✓ Dosya yazıldı: ${rel} (${content.length} karakter)` };
        }

        if (toolName === 'run_command') {
            const cmd = String(args.command || '').trim();
            if (!cmd) return { ok: false, output: 'Boş komut.' };
            if (this._isDangerousCommand(cmd)) {
                return { ok: false, output: `🛡️ Güvenlik Kalkanı: Tehlikeli komut engellendi (${cmd})` };
            }
            const approved = await this._requestToolApproval(
                webview, 'run_command',
                `Terminal komutu çalıştırılacak`,
                `$ ${cmd}\n(dizin: ${rootDir})`
            );
            if (!approved) return { ok: false, output: 'Kullanıcı terminal komutunu reddetti.' };
            const tokens = cmd.match(/(?:[^\s"']+|"[^"]*"|'[^']*')+/g) || [];
            if (!tokens.length) return { ok: false, output: 'Geçersiz komut.' };
            const rawExe = tokens[0].replace(/^["']|["']$/g, '');
            const ALLOWED_BINS = Object.freeze({
                python3: 'python3', python: 'python', node: 'node', npm: 'npm', npx: 'npx',
                git: 'git', pytest: 'pytest', php: 'php', cargo: 'cargo', go: 'go',
                ls: 'ls', pwd: 'pwd', grep: 'grep', rg: 'rg', make: 'make', cmake: 'cmake',
                clang: 'clang', gcc: 'gcc', tsc: 'tsc', eslint: 'eslint', ruff: 'ruff'
            });
            const safeExe = Object.prototype.hasOwnProperty.call(ALLOWED_BINS, rawExe) ? ALLOWED_BINS[rawExe] : null;
            if (!safeExe) {
                return { ok: false, output: `🛡️ Güvenlik Kalkanı: İzin listesi dışındaki ikili engellendi (${rawExe})` };
            }
            const argv = tokens.slice(1).map(a => a.replace(/^["']|["']$/g, ''));
            return await new Promise((resolve) => {
                child_process.execFile(safeExe, argv, { cwd: rootDir, shell: false, timeout: 20000, maxBuffer: 512 * 1024 }, (err, stdout, stderr) => {
                    const out = ((stdout || '') + (stderr ? '\n[stderr]\n' + stderr : '')).trim();
                    const clipped = out.length > 8000 ? out.slice(0, 8000) + '\n...[kısaltıldı]' : out;
                    resolve({
                        ok: !err,
                        output: (err ? `[exit ${err.code || 1}]\n` : '[exit 0]\n') + (clipped || '(çıktı yok)')
                    });
                });
            });
        }

        return { ok: false, output: `Bilinmeyen araç: ${toolName}` };
    }

    _callSynaxCloudJson(reqPayload) {
        return new Promise((resolve, reject) => {
            const founderToken = this._getFounderToken();
            const enriched = { ...reqPayload };
            if (!enriched.guest_id && !enriched.action) enriched.guest_id = this._getGuestId();
            if (founderToken && !enriched.sovereign_token) enriched.sovereign_token = founderToken;
            const bodyStr = JSON.stringify(enriched);
            const hdrs = {
                'Content-Type': 'application/json',
                'Accept': 'application/json',
                'Origin': 'https://code.synaxcode.com',
                'Content-Length': Buffer.byteLength(bodyStr)
            };
            if (founderToken) hdrs['X-Synax-Sovereign-Token'] = founderToken;
            const req = https.request({
                hostname: 'chat.synaxcode.com',
                path: '/api.php',
                method: 'POST',
                headers: hdrs,
                timeout: 90000
            }, (res) => {
                let raw = '';
                res.setEncoding('utf8');
                res.on('data', (c) => { raw += c; });
                res.on('end', () => {
                    try { resolve(JSON.parse(raw)); }
                    catch (e) { reject(new Error(`HTTP ${res.statusCode}: geçersiz yanıt`)); }
                });
            });
            req.on('timeout', () => { req.destroy(); reject(new Error('İstek zaman aşımına uğradı.')); });
            req.on('error', reject);
            req.write(bodyStr);
            req.end();
        });
    }

    async _runSynaxComputerAgent(webview, payload) {
        const rootDir = this._getWorkspaceRoot();
        const userGoal = String(payload.prompt || '').trim();
        let activeFileHint = '';
        const ed = vscode.window.activeTextEditor;
        if (ed && ed.document && !ed.document.isUntitled) {
            activeFileHint = `\nAktif açık dosya: ${path.relative(rootDir, ed.document.fileName)}`;
        }

        const toolSystem = [
            `Sen VS Code içinde kullanıcının Mac bilgisayarına doğrudan erişebilen SYNAX 2.0 Yerel Kodlama Ajanısın.`,
            `Çalışma dizini: ${rootDir}${activeFileHint}`,
            `KULLANABİLECEĞİN YEREL ARAÇLAR (bir araç çağırmak istediğinde SADECE şu etiketi yaz):`,
            `<synax_tool>{"tool":"list_files","args":{"dir":"."}}</synax_tool>`,
            `<synax_tool>{"tool":"read_file","args":{"path":"dosya.py"}}</synax_tool>`,
            `<synax_tool>{"tool":"search_text","args":{"query":"aranacak","dir":"."}}</synax_tool>`,
            `<synax_tool>{"tool":"edit_file","args":{"path":"dosya.py","target":"eski satırlar","replacement":"yeni satırlar"}}</synax_tool>`,
            `<synax_tool>{"tool":"write_file","args":{"path":"dosya.py","content":"tam dosya içeriği"}}</synax_tool>`,
            `<synax_tool>{"tool":"run_command","args":{"command":"python3 --version"}}</synax_tool>`,
            `KURALLAR:`,
            `- Her adımda en fazla 1 <synax_tool> çağrısı yap ve sonucu bekle.`,
            `- Mevcut bir dosyada küçük değişiklik yaparken tüm dosyayı baştan yazmak yerine öncelikle edit_file (cerrahi yama) kullan; öncesinde read_file ile oku.`,
            `- İşin bittiğinde veya araç gerekmiyorsa <synax_tool> yazmadan doğrudan net Türkçe final yanıtını ver.`
        ].join('\n');

        const loopMessages = Array.isArray(payload.messages)
            ? payload.messages.slice(-8).map(m => ({ role: m.role, content: String(m.content || '') }))
            : [];
        let currentPrompt = `${toolSystem}\n\nKULLANICI GÖREVİ: ${userGoal}`;
        let finalReply = '';
        let modelLabel = 'SYNAX 2.0 Local Agent';

        try {
            for (let step = 1; step <= 8; step++) {
                const res = await this._callSynaxCloudJson({
                    prompt: currentPrompt,
                    messages: loopMessages,
                    user_model: payload.user_model || 'synax-silicon-code',
                    web_search: !!payload.web_search,
                    deep_think: !!payload.deep_think,
                    image_data_url: step === 1 ? (payload.image_data_url || '') : '',
                    guest_id: 'synax_vscode_agent_v71',
                    stream: false
                });
                const reply = String(res.reply || '').trim();
                if (res.model_label) modelLabel = res.model_label + ' · Yerel Erişim';
                if (!reply) throw new Error(res.error || 'Model boş yanıt döndü.');

                const match = reply.match(/<synax_tool>\s*(\{[\s\S]*?\})\s*<\/synax_tool>/i);
                if (!match) {
                    finalReply = reply;
                    break;
                }

                let toolCall;
                try { toolCall = JSON.parse(match[1]); }
                catch (_) { finalReply = reply.replace(/<\/?synax_tool>/gi, ''); break; }

                const tName = String(toolCall.tool || '').trim();
                const tArgs = toolCall.args || {};
                const argPreview = tArgs.path || tArgs.command || tArgs.query || tArgs.dir || '.';
                webview.postMessage({ type: 'toolStep', step, tool: tName, status: 'running', summary: `${tName}(${argPreview})` });

                const execRes = await this._execLocalTool(webview, tName, tArgs, rootDir);
                webview.postMessage({
                    type: 'toolStep', step, tool: tName,
                    status: execRes.ok ? 'ok' : 'err',
                    summary: `${tName}(${argPreview})`,
                    preview: String(execRes.output || '').slice(0, 260)
                });

                loopMessages.push({ role: 'user', content: step === 1 ? userGoal : currentPrompt });
                loopMessages.push({ role: 'assistant', content: reply });
                currentPrompt = `[YEREL ARAÇ SONUCU — ${tName} (${execRes.ok ? 'BAŞARILI' : 'HATA'})]:\n${execRes.output}\n\nŞimdi bir sonraki araç çağrısını yap veya görev tamamlandıysa kullanıcıya net Türkçe özet ver.`;
                if (step === 8) finalReply = `İşlem 8 adımda tamamlandı.\n\nSon araç çıktısı:\n\`\`\`\n${String(execRes.output || '').slice(0, 1500)}\n\`\`\``;
            }
            webview.postMessage({ type: 'chatDone', reply: finalReply || 'Tamamlandı.', model_label: modelLabel });
        } catch (err) {
            webview.postMessage({ type: 'chatError', error: err.message || 'Yerel ajan hatası.' });
        }
    }

    openFullStudioPanel() {
        const panel = vscode.window.createWebviewPanel(
            'synaxStudioApp',
            '🧬 SYNAX Studio IDE (v1.0.0)',
            vscode.ViewColumn.One,
            { enableScripts: true, retainContextWhenHidden: true }
        );
        const studioPath = path.join(this._extensionUri.fsPath, 'media', 'studio.html');
        if (fs.existsSync(studioPath)) {
            panel.webview.html = fs.readFileSync(studioPath, 'utf8');
        }
        const { cwd } = this._findSynaxPath();
        const pyBin = this._findPythonBin();
        const env = { ...process.env, PYTHONPATH: [cwd, path.join(cwd, 'src')].join(path.delimiter) };

        panel.webview.onDidReceiveMessage((msg) => {
            if (msg.type === 'studioCompile') {
                const script = `import json, sys; from synax.studio_app import evaluate_studio_payload; print(json.dumps(evaluate_studio_payload(sys.stdin.read())))`;
                const p = cp.spawn(pyBin, ['-c', script], { cwd, env });
                let out = '';
                p.stdout.on('data', d => out += d.toString());
                p.on('close', () => {
                    try { panel.webview.postMessage({ type: 'studioCompileResult', data: JSON.parse(out.trim()) }); }
                    catch (e) { panel.webview.postMessage({ type: 'studioCompileResult', data: { ok: false, error: out || e.message } }); }
                });
                p.stdin.write(msg.code || '');
                p.stdin.end();
            } else if (msg.type === 'studioEcosystem') {
                const script = `import json; from synax.ecosystem import install_all_ecosystem_integrations; print(json.dumps(install_all_ecosystem_integrations()))`;
                cp.execFile(pyBin, ['-c', script], { cwd, env }, (err, stdout) => {
                    try { panel.webview.postMessage({ type: 'studioEcosystemResult', data: JSON.parse(stdout.trim()) }); }
                    catch (e) { panel.webview.postMessage({ type: 'studioEcosystemResult', data: { ok: false, error: err?.message } }); }
                });
            } else if (msg.type === 'studioAgent') {
                const logs = [];
                const script = `import json, sys; from pathlib import Path; from synax.agent import Agent, Workspace, http_chat, resolve_backend; req=json.loads(sys.stdin.read()); b,m,k=resolve_backend(); logs=[]; ag=Agent(Workspace(Path('.')), http_chat(b,m,k), approve=(lambda *_: bool(req.get('allow_writes'))), log=lambda s: logs.append(str(s)), max_steps=15); r=ag.run(req['task']); print(json.dumps({'ok':True,'model':m,'logs':logs,'reply':r}))`;
                const p = cp.spawn(pyBin, ['-c', script], { cwd, env });
                let out = '';
                p.stdout.on('data', d => out += d.toString());
                p.on('close', () => {
                    try { panel.webview.postMessage({ type: 'studioAgentResult', data: JSON.parse(out.trim().split('\\n').pop()) }); }
                    catch (e) { panel.webview.postMessage({ type: 'studioAgentResult', data: { ok: false, error: out || e.message, logs } }); }
                });
                p.stdin.write(JSON.stringify({ task: msg.task, allow_writes: msg.allow_writes }));
                p.stdin.end();
            }
        });
    }

    switchTab(tabName) {
        this._postToWebview({ type: 'switchTab', tab: tabName });
    }

    toggleDreamMode() {
        this._dreamModeEnabled = !this._dreamModeEnabled;
        const msg = this._dreamModeEnabled ? '🌙 Dream Mode (Boş Zaman Evrimi) Aktifleştirildi.' : '🌙 Dream Mode Duraklatıldı.';
        vscode.window.showInformationMessage(msg);
        this._postToWebview({ type: 'dreamStatus', enabled: this._dreamModeEnabled });
    }

    _findPythonBin() {
        const customPy = vscode.workspace.getConfiguration('synax').get('chat.pythonPath');
        if (customPy && typeof customPy === 'string' && customPy.trim() && fs.existsSync(customPy.trim())) {
            return customPy.trim();
        }

        const configPython = vscode.workspace.getConfiguration('python').get('defaultInterpreterPath');
        if (configPython && typeof configPython === 'string' && !configPython.includes('.venv-chat') && fs.existsSync(configPython)) {
            return configPython;
        }

        const candidates = [
            '/Users/o.farukaydin/.local/bin/python3',
            '/opt/homebrew/bin/python3',
            '/usr/local/bin/python3',
            '/usr/bin/python3',
            'python3'
        ];
        for (const c of candidates) {
            try {
                if (c.startsWith('/') && fs.existsSync(c)) return c;
            } catch (e) {}
        }
        return 'python3';
    }

    _findSynaxPath() {
        return findChatScript(vscode.workspace.getConfiguration('synax'),
            vscode.workspace.workspaceFolders, this._extensionUri.fsPath);
    }

    _disconnectBackend() {
        this._manualDisconnect = true;
        if (this._proc) {
            try { this._proc.kill(); } catch (e) {}
            this._proc = null;
        }
        this._postToWebview({ type: 'status', connected: false });
    }

    _restartBackend() {
        this._manualDisconnect = true;
        if (this._proc) {
            try { this._proc.kill(); } catch (e) {}
            this._proc = null;
        }
        const freshHtml = this._getHtmlForWebview();
        if (this._view && freshHtml !== this._lastHtml) {
            this._lastHtml = freshHtml;
            this._view.webview.html = freshHtml + `\n<!-- refresh:${Date.now()} -->`;
        }
        this._manualDisconnect = false;
        this._ensureBackend(true);
    }

    _ensureBackend(isReconnect = false) {
        if (this._proc && !this._proc.killed) return;
        this._manualDisconnect = false;

        const info = this._findSynaxPath();
        const pythonBin = this._findPythonBin();

        try {
            // Spawn with unbuffered stdio (-u)
            this._proc = child_process.spawn(pythonBin, ['-u', info.script, '--json-rpc'], {
                cwd: info.cwd,
                env: {
                    ...chatEnvironment(vscode.workspace.getConfiguration('synax'), process.env),
                    PYTHONUNBUFFERED: '1',
                    PYTHONPYCACHEPREFIX: path.join(this._context.globalStorageUri.fsPath, 'python-cache'),
                    PYTHONPATH: `${info.cwd}:${path.join(info.cwd, 'src')}:${process.env.PYTHONPATH || ''}`
                }
            });

            this._proc.on('error', (err) => {
                console.error('[SYNAX Backend Process Error]', err);
                this._proc = null;
                this._postToWebview({
                    type: 'status',
                    connected: false,
                    error: `Python işlemi başlatılamadı: ${err.message} (${pythonBin})`
                });
            });

            let buffer = '';
            this._proc.stdout.on('data', (chunk) => {
                buffer += chunk.toString('utf-8');
                const lines = buffer.split('\n');
                buffer = lines.pop(); // keep remainder

                for (const line of lines) {
                    if (!line.trim()) continue;
                    try {
                        const json = JSON.parse(line);
                        this._handleRpcResponse(json);
                    } catch (e) {
                        console.error('[SYNAX RPC Parse Error]', e, line);
                    }
                }
            });

            this._proc.stderr.on('data', (err) => {
                console.error('[SYNAX Backend stderr]', err.toString());
            });

            this._proc.on('close', (code) => {
                console.log(`[SYNAX Backend exited with ${code}]`);
                this._proc = null;
                const wasManual = this._manualDisconnect;
                this._postToWebview({
                    type: 'status',
                    connected: false,
                    error: (!wasManual && code !== 0 && code !== null) ? `SYNAX motoru kapandı (çıkış kodu: ${code})` : undefined
                });
            });

            this._postToWebview({ type: 'status', connected: true, reconnected: isReconnect });
        } catch (e) {
            console.error('[SYNAX Backend Launch Failed]', e);
            this._postToWebview({ type: 'status', connected: false, error: e.message });
        }
    }

    _sendRpc(method, params) {
        this._ensureBackend();
        return new Promise((resolve, reject) => {
            const id = ++this._rpcId;
            this._rpcPending.set(id, { resolve, reject });
            const payload = JSON.stringify({ id, method, params }) + '\n';
            try {
                this._proc.stdin.write(payload);
            } catch (err) {
                this._rpcPending.delete(id);
                reject(err);
            }
        });
    }

    _handleRpcResponse(resp) {
        const id = resp.id;
        if (id && this._rpcPending.has(id)) {
            const { resolve, reject } = this._rpcPending.get(id);
            this._rpcPending.delete(id);
            if (resp.error) {
                reject(new Error(resp.error));
            } else {
                resolve(resp.result);
            }
        }
    }

    async _handleUserMessage(text) {
        if (!text || !text.trim()) return;

        this._postToWebview({ type: 'addMessage', sender: 'user', text: text });
        this._postToWebview({ type: 'setTyping', typing: true });

        const activeEditor = vscode.window.activeTextEditor;
        const editorText = activeEditor ? activeEditor.document.getText() : '';
        const selectionText = activeEditor && !activeEditor.selection.isEmpty ? activeEditor.document.getText(activeEditor.selection) : '';

        try {
            const result = await this._sendRpc('chat', {
                message: text,
                context: {
                    editorText: editorText,
                    selectionText: selectionText,
                    fileName: activeEditor ? activeEditor.document.fileName : ''
                }
            });

            this._postToWebview({
                type: 'addMessage',
                sender: 'assistant',
                text: result.text || '',
                code: result.code || null,
                language: result.language || 'synax',
                action: result.action || null
            });
        } catch (err) {
            this._postToWebview({
                type: 'addMessage',
                sender: 'assistant',
                text: `❌ Hata: ${err.message}`,
                action: 'error'
            });
        } finally {
            this._postToWebview({ type: 'setTyping', typing: false });
        }
    }

    async evolveActiveKernel(code, kernelName) {
        this._postToWebview({ type: 'arenaStatus', status: 'evaluating', message: 'Nöral adaylar üretiliyor ve silikonda yarışıyor...' });
        try {
            const res = await this._sendRpc('evolve', {
                target: code || kernelName || 'cerebral_perfusion_pressure'
            });
            if (res && res.report) {
                this._postToWebview({
                    type: 'arenaReport',
                    report: res.report,
                    markdown: res.markdown
                });
                const w = res.report.winner;
                if (w) {
                    vscode.window.showInformationMessage(`🏆 SYNAX Evrimi Kazandı: ${w.label} (${res.report.peak_throughput_gbs} GB/s | ${res.report.speedup}x Hızlanma)`);
                }
            }
        } catch (err) {
            vscode.window.showErrorMessage(`Evrim Arenası Hatası: ${err.message}`);
            this._postToWebview({ type: 'arenaStatus', status: 'error', message: err.message });
        }
    }

    async synthesizeFromIntent(intent) {
        try {
            const res = await this._sendRpc('synthesize', { intent: intent });
            if (res && res.candidates) {
                this._postToWebview({
                    type: 'synthesisResult',
                    intent: intent,
                    best_code: res.best_code,
                    winner_id: res.winner_id,
                    candidates: res.candidates
                });
            }
            return res;
        } catch (err) {
            vscode.window.showErrorMessage(`Sentez Hatası: ${err.message}`);
            return null;
        }
    }

    async teachSkillDirect(concept, formula) {
        const command = `kendine şu beceriyi edin: ${concept} = ${formula}`;
        await this._handleUserMessage(command);
    }

    async compileCurrentDocument(sxCode) {
        const command = `derle:\n${sxCode}`;
        await this._handleUserMessage(command);
    }

    async checkCurrentDocument(filePath) {
        const command = `kontrol et: ${filePath}`;
        await this._handleUserMessage(command);
    }

    async _insertCodeToActiveEditor(code) {
        const editor = vscode.window.activeTextEditor;
        if (!editor) {
            const doc = await vscode.workspace.openTextDocument({ content: code, language: 'synax' });
            await vscode.window.showTextDocument(doc);
            return;
        }

        editor.edit(editBuilder => {
            const selection = editor.selection;
            if (selection.isEmpty) {
                editBuilder.insert(selection.active, '\n' + code + '\n');
            } else {
                editBuilder.replace(selection, code);
            }
        });
        vscode.window.showInformationMessage('✓ Kod aktif SYNAX editörüne başarıyla eklendi.');
    }

    _postToWebview(msg) {
        if (this._view) {
            this._view.webview.postMessage(msg);
        }
        if (this._chatPanel) {
            this._chatPanel.webview.postMessage(msg);
        }
    }

    _getHtmlForWebview() {
        const candidates = [
            path.join(this._extensionUri.fsPath, 'media', 'index.html')
        ];

        // If VS Code upgraded the extension in-place and removed the old version directory
        // before window reload, automatically discover the newest installed synax-lang-* folder.
        try {
            const extRoot = path.dirname(this._extensionUri.fsPath);
            if (fs.existsSync(extRoot)) {
                const dirs = fs.readdirSync(extRoot)
                    .filter(d => d.startsWith('synaxcode.synax-lang-'))
                    .sort()
                    .reverse();
                for (const d of dirs) {
                    candidates.push(path.join(extRoot, d, 'media', 'index.html'));
                }
            }
        } catch (e) {}

        candidates.push(
            '/Users/o.farukaydin/.gemini/antigravity/scratch/synax/editors/vscode-synax/media/index.html',
            '/Users/o.farukaydin/Desktop/AI modeller/SYNAX/proje/editors/vscode-synax/media/index.html'
        );

        for (const htmlPath of candidates) {
            try {
                if (fs.existsSync(htmlPath)) {
                    return fs.readFileSync(htmlPath, 'utf-8');
                }
            } catch (e) {}
        }
        return '<html><body><p>SYNAX UI yüklenemedi: media/index.html bulunamadı.</p></body></html>';
    }
}

function deactivate() {
    console.log('[SYNAX] VS Code Extension deactivated.');
}

module.exports = {
    activate,
    deactivate
};
