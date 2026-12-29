/* SYNAX OS — Universal Shadow-DOM Menu Bar & 3D Rotating Sovereign Vault Gate */
(function () {
  if (window.__SYNAX_OS_BAR_MOUNTED__) return;
  window.__SYNAX_OS_BAR_MOUNTED__ = true;

  var ITEMS = [
    { id: "home",     label: "Ana Portal",    href: "https://synaxcode.com" },
    { id: "chat",     label: "Chat",          href: "https://chat.synaxcode.com" },
    { id: "code",     label: "Code IDE",      href: "https://code.synaxcode.com" },
    { id: "social",   label: "Social Studio", href: "https://social.synaxcode.com" },
    { id: "office",   label: "Ajan Ofisi",    href: "https://office.synaxcode.com" },
    { id: "terminal", label: "Terminal",      href: "https://terminal.synaxcode.com" },
    { id: "org",      label: "Akademik",      href: "https://synaxcode.org" },
    { id: "online",   label: "Studio",        href: "https://synaxcode.online" },
    { id: "bench",    label: "Benchmarks",    href: "https://synaxcode.com/benchmarks.html" },
    { id: "news",     label: "Haberler",      href: "https://synaxcode.com/news.html" },
    { id: "legal",    label: "Lisans",        href: "https://synaxcode.com/legal.html" }
  ];

  var TOKEN_KEY = "synax_founder_token";
  var TIER_KEY = "synax_vault_tier";
  var OPENED_KEY = "synax_vault_opened_once";
  var COOKIE_NAME = "synax_founder_token";
  var TIER_COOKIE = "synax_vault_tier";
  var VISITOR_ALLOWED = { home: true, chat: true, bench: true, news: true, legal: true };

  var DEMO_MODULES = {
    code:     { title: "SYNAX Code IDE", tag: "IDE · .SX Derleyici", desc: "ARM64 NEON / AVX2 hedefli .sx çekirdek geliştirme, 0-ULP aralık doğrulaması ve canlı hata tanı editörü.", sample: "/kod .sx ile sıfır-hata sensör kalibrasyon çekirdeği yaz" },
    office:   { title: "3D Ajan Ofisi", tag: "8 Otonom Ajan", desc: "Tek görevle araştırma, mimari, kodlama ve kalite denetimini paralel yürüten 3 boyutlu ajan çalışma alanı.", sample: "8 ajanlı görev planı gibi kapsamlı bir proje yol haritası çıkar" },
    terminal: { title: "SYNAX Terminal", tag: "CLI & Telemetri", desc: "Komut paleti, canlı ajan telemetrisi ve derleme akış kontrolü sunan tarayıcı terminali.", sample: "/kod Python ile hızlı sistem sağlık kontrolü betiği yaz" },
    online:   { title: "SYNAX AI Studio 4.0", tag: "Workbench & Build", desc: "Sistem talimatları, A/B model arenası, JSON şema doğrulama ve bölünmüş Canlı Build önizleme stüdyosu.", sample: "/kod Tek dosya interaktif bir pomodoro zamanlayıcı HTML uygulaması yap" },
    org:      { title: "SYNAX Akademik", tag: "Q1 SCIE & PubMed", desc: "Canlı PubMed / CrossRef taraması, PRISMA 2020, DerSimonian-Laird meta-analiz ve Q1 makale editörü.", sample: "Sepsis resüsitasyonunda güncel literatür özeti çıkar" },
    social:   { title: "SYNAX Social Studio", tag: "Otonom Medya", desc: "Çoklu kanal içerik planlama, onaylı yayın akışı ve marka uyumlu görsel/metin üretimi.", sample: "Yeni ürün lansmanı için kısa ve etkili 3 sosyal medya metni yaz" }
  };

  var SVG_ICON = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><defs><linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#070B12"/><stop offset="100%" stop-color="#0F1F2E"/></linearGradient><linearGradient id="gem" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#34D399"/><stop offset="100%" stop-color="#06B6D4"/></linearGradient></defs><rect width="64" height="64" rx="15" fill="url(#bg)"/><polygon points="32,9 51,32 32,55 13,32" fill="url(#gem)" fill-opacity="0.2" stroke="url(#gem)" stroke-width="2.6" stroke-linejoin="round"/><polyline points="11,33 21,33 25,25 30,41 35,19 40,36 44,33 53,33" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>';

  function getVaultApiBase() {
    var h = (window.location.hostname || "").toLowerCase();
    if (h === "localhost" || h === "127.0.0.1") {
      return "/api.php";
    }
    return "https://synaxcode.com/api.php";
  }

  function getCookieDomain() {
    var h = (window.location.hostname || "").toLowerCase();
    if (h === "synaxcode.com" || h.endsWith(".synaxcode.com")) return ".synaxcode.com";
    if (h === "synaxcode.org" || h.endsWith(".synaxcode.org")) return ".synaxcode.org";
    if (h === "synaxcode.online" || h.endsWith(".synaxcode.online")) return ".synaxcode.online";
    return "";
  }

  function readCookie(name) {
    var parts = (document.cookie || "").split(";");
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i].trim();
      if (p.indexOf(name + "=") === 0) {
        try {
          return decodeURIComponent(p.slice(name.length + 1));
        } catch (_) {
          return p.slice(name.length + 1);
        }
      }
    }
    return "";
  }

  function writeToken(token) {
    if (!token) return;
    try { sessionStorage.setItem(TOKEN_KEY, token); } catch (_) {}
    var domain = getCookieDomain();
    var secure = window.location.protocol === "https:" ? "; Secure" : "";
    var domAttr = domain ? "; Domain=" + domain : "";
    document.cookie = COOKIE_NAME + "=" + encodeURIComponent(token) + "; Path=/" + domAttr + "; Max-Age=43200; SameSite=Lax" + secure;
  }

  function writeTier(tier) {
    try { sessionStorage.setItem(TIER_KEY, tier); } catch (_) {}
    var domain = getCookieDomain();
    var secure = window.location.protocol === "https:" ? "; Secure" : "";
    var domAttr = domain ? "; Domain=" + domain : "";
    document.cookie = TIER_COOKIE + "=" + encodeURIComponent(tier) + "; Path=/" + domAttr + "; Max-Age=43200; SameSite=Lax" + secure;
  }

  function readTier() {
    var s = "";
    try { s = sessionStorage.getItem(TIER_KEY) || ""; } catch (_) {}
    if (s) return s;
    return readCookie(TIER_COOKIE) || "";
  }

  function clearToken() {
    try { sessionStorage.removeItem(TOKEN_KEY); } catch (_) {}
    try { sessionStorage.removeItem(TIER_KEY); } catch (_) {}
    try { sessionStorage.removeItem(OPENED_KEY); } catch (_) {}
    try { sessionStorage.removeItem("synax_founder_threads_session"); } catch (_) {}
    try { sessionStorage.removeItem("synax_founder_active_thread_id"); } catch (_) {}
    try { localStorage.removeItem("synax_chat_threads_v67"); } catch (_) {}
    var domain = getCookieDomain();
    var secure = window.location.protocol === "https:" ? "; Secure" : "";
    var domAttr = domain ? "; Domain=" + domain : "";
    document.cookie = COOKIE_NAME + "=; Path=/; Max-Age=0; SameSite=Lax" + secure;
    document.cookie = TIER_COOKIE + "=; Path=/; Max-Age=0; SameSite=Lax" + secure;
    if (domAttr) {
      document.cookie = COOKIE_NAME + "=; Path=/" + domAttr + "; Max-Age=0; SameSite=Lax" + secure;
      document.cookie = TIER_COOKIE + "=; Path=/" + domAttr + "; Max-Age=0; SameSite=Lax" + secure;
    }
  }

  function readGuestFromHash() {
    var h = window.location.hash || "";
    if (h.indexOf("svt=") === -1) return;
    var m = h.match(/svt=([^&]+)/);
    if (!m || !m[1]) return;
    var tok = "";
    try { tok = decodeURIComponent(m[1]); } catch (_) { tok = m[1]; }
    if (tok === "guest") writeTier("guest");
    if (tok) {
      try {
        var cleanHash = h.replace(/([#&])svt=[^&]*/g, "$1").replace(/^#&/, "#").replace(/^#$/, "");
        window.history.replaceState(null, "", window.location.pathname + window.location.search + cleanHash);
      } catch (_) {}
    }
  }

  // Tek kullanımlık, 60 saniyelik geçiş kodu; kurucu anahtarı adrese hiç yazılmaz.
  function takeHandoffCode() {
    var m = (window.location.hash || "").match(/svc=([a-f0-9]{64})/);
    if (!m) return "";
    try { window.history.replaceState(null, "", window.location.pathname + window.location.search); } catch (_) {}
    return m[1];
  }

  function vaultCall(action, extra, token) {
    var headers = { "Content-Type": "application/json" };
    if (token) headers["X-SYNAX-SOVEREIGN-TOKEN"] = token;
    var body = { action: action };
    for (var k in extra) body[k] = extra[k];
    return fetch(getVaultApiBase() + "?action=" + action, { method: "POST", headers: headers, body: JSON.stringify(body) })
      .then(function (r) { return r.json(); });
  }

  function cookieDomainOf(host) {
    var m = (host || "").toLowerCase().match(/synaxcode\.(com|org|online)$/);
    return m ? m[0] : "";
  }

  function needsHandoff(href) {
    if (!isSynaxUrl(href)) return false;
    try { return cookieDomainOf(new URL(href).hostname) !== cookieDomainOf(window.location.hostname); } catch (_) { return false; }
  }

  function goWithHandoff(href, token) {
    vaultCall("vault_handoff", {}, token)
      .then(function (d) { window.location.href = d && d.code ? href.split("#")[0] + "#svc=" + d.code : href; })
      .catch(function () { window.location.href = href; });
  }

  function getStoredToken() {
    readGuestFromHash();
    var fromSession = "";
    try { fromSession = sessionStorage.getItem(TOKEN_KEY) || ""; } catch (_) {}
    if (fromSession) return fromSession;
    var fromCookie = readCookie(COOKIE_NAME);
    if (fromCookie) {
      try { sessionStorage.setItem(TOKEN_KEY, fromCookie); } catch (_) {}
      return fromCookie;
    }
    return "";
  }

  function isSynaxUrl(href) {
    return /^https:\/\/([a-z0-9-]+\.)?synaxcode\.(com|org|online)(\/|$|#|\?)/i.test(href || "");
  }

  function appendGuestToUrl(href) {
    if (!isSynaxUrl(href)) return href;
    try {
      var u = new URL(href);
      if (u.hostname === window.location.hostname) return href;
      var cleanHash = (u.hash || "").replace(/([#&])svt=[^&]*/g, "$1").replace(/^#&/, "#").replace(/^#$/, "");
      u.hash = (cleanHash ? cleanHash + "&" : "#") + "svt=guest";
      return u.toString();
    } catch (_) {
      return href;
    }
  }

  function detectActive() {
    var h = (window.location.hostname || "").toLowerCase();
    var p = (window.location.pathname || "/").toLowerCase();
    if (h.indexOf("chat.") === 0 || p.indexOf("/chat") === 0) return "chat";
    if (h.indexOf("code.") === 0 || p.indexOf("/code") === 0) return "code";
    if (h.indexOf("social.") === 0) return "social";
    if (h.indexOf("office.") === 0 || p.indexOf("/office") === 0) return "office";
    if (h.indexOf("terminal.") === 0 || p.indexOf("/terminal") === 0) return "terminal";
    if (h === "synaxcode.org" || h.endsWith(".synaxcode.org")) return "org";
    if (h === "synaxcode.online" || h.endsWith(".synaxcode.online")) return "online";
    if (p.indexOf("benchmarks") !== -1) return "bench";
    if (p.indexOf("news") !== -1) return "news";
    if (p.indexOf("legal") !== -1) return "legal";
    return "home";
  }

  function buildDialTicks() {
    var out = "";
    for (var i = 0; i < 60; i++) {
      var angle = i * 6;
      var major = i % 5 === 0;
      var y1 = major ? 6 : 11;
      var y2 = 19;
      var sw = major ? 2 : 1;
      var op = major ? "0.75" : "0.28";
      out += '<line x1="100" y1="' + y1 + '" x2="100" y2="' + y2 + '" stroke="#34D399" stroke-opacity="' + op + '" stroke-width="' + sw + '" transform="rotate(' + angle + ' 100 100)"/>';
    }
    return out;
  }

  function buildHandwheelSpokes() {
    var out = "";
    for (var i = 0; i < 6; i++) {
      var a = i * 60;
      out += '<line x1="100" y1="100" x2="100" y2="26" stroke="url(#steelGrad)" stroke-width="8" stroke-linecap="round" transform="rotate(' + a + ' 100 100)"/>';
    }
    return out;
  }

  function buildRadialBolts() {
    var out = "";
    for (var i = 0; i < 8; i++) {
      var deg = i * 45;
      out += '<div class="rbolt-wrap" style="transform:rotate(' + deg + 'deg)"><span class="rbolt"></span></div>';
    }
    return out;
  }

  var vaultHost = null;
  var vaultShadow = null;
  var barStatusEl = null;
  var barLockBtn = null;
  var barP2pBtn = null;
  var p2pModalHost = null;
  var demoModalHost = null;
  var isVaultUnlocked = false;
  var currentAccessTier = "locked";
  var prevHtmlOverflow = "";

  function setBarVaultState(unlocked, tier) {
    isVaultUnlocked = unlocked;
    currentAccessTier = unlocked ? (tier || "founder") : "locked";
    if (barStatusEl) {
      if (unlocked && currentAccessTier === "guest") {
        barStatusEl.innerHTML = '<span class="dot guest"></span>ZİYARETÇİ · DEMO';
      } else if (unlocked) {
        barStatusEl.innerHTML = '<span class="dot"></span>KASA AÇIK · KURUCU';
      } else {
        barStatusEl.innerHTML = '<span class="dot locked"></span>KASA MÜHÜRLÜ';
      }
    }
    if (barLockBtn) {
      barLockBtn.style.display = unlocked ? "inline-flex" : "none";
      barLockBtn.textContent = (currentAccessTier === "guest") ? "Kurucu Girişi" : "Kilitle";
    }
    if (barP2pBtn) {
      barP2pBtn.style.display = (unlocked && currentAccessTier === "founder") ? "inline-flex" : "none";
    }
  }

  function openDemoModuleModal(modId) {
    var info = DEMO_MODULES[modId];
    if (!info) return;
    if (demoModalHost && document.documentElement.contains(demoModalHost)) {
      demoModalHost.remove();
    }
    demoModalHost = document.createElement("div");
    demoModalHost.id = "synax-demo-host";
    demoModalHost.style.cssText = "position:fixed!important;inset:0!important;z-index:2147483647!important;display:block!important;";
    document.documentElement.appendChild(demoModalHost);
    var sh = demoModalHost.attachShadow({ mode: "open" });
    var chatHref = "https://chat.synaxcode.com/?prompt=" + encodeURIComponent(info.sample) + "#svt=guest";
    sh.innerHTML =
      "<style>" +
      ":host{all:initial;font-family:-apple-system,BlinkMacSystemFont,'SF Pro Text','Inter',sans-serif;color:#e2e8f0;}" +
      "*{box-sizing:border-box;margin:0;padding:0;}" +
      ".bg{position:fixed;inset:0;background:rgba(4,7,12,0.78);backdrop-filter:blur(10px);display:flex;align-items:center;justify-content:center;padding:16px;}" +
      ".box{width:min(460px,94vw);background:#0b121e;border:1px solid rgba(56,189,248,0.3);border-radius:18px;padding:22px;box-shadow:0 24px 64px rgba(0,0,0,0.75);}" +
      ".pill{display:inline-block;padding:3px 9px;border-radius:999px;background:rgba(56,189,248,0.14);color:#38bdf8;font-family:ui-monospace,monospace;font-size:10.5px;font-weight:700;margin-bottom:10px;}" +
      ".ttl{font-size:18px;font-weight:800;color:#f8fafc;margin-bottom:6px;}" +
      ".desc{font-size:13px;color:#94a3b8;line-height:1.5;margin-bottom:16px;}" +
      ".note{font-size:11.5px;color:#cbd5e1;background:rgba(15,23,42,0.85);border:1px solid rgba(148,163,184,0.18);border-radius:10px;padding:10px 12px;margin-bottom:16px;}" +
      ".row{display:flex;gap:8px;flex-wrap:wrap;}" +
      ".btn1{flex:1;min-width:160px;height:40px;border-radius:10px;background:linear-gradient(135deg,#059669,#0891b2);color:#fff;font-size:12.5px;font-weight:700;text-decoration:none;display:inline-flex;align-items:center;justify-content:center;}" +
      ".btn2{height:40px;padding:0 14px;border-radius:10px;border:1px solid rgba(148,163,184,0.25);background:transparent;color:#e2e8f0;font-size:12px;font-weight:600;cursor:pointer;}" +
      "</style>" +
      '<div class="bg" id="dbg">' +
        '<div class="box">' +
          '<span class="pill">DEMO ÖNİZLEME · ' + info.tag + '</span>' +
          '<div class="ttl">' + info.title + '</div>' +
          '<p class="desc">' + info.desc + '</p>' +
          '<div class="note">🔒 Tam modül erişimi Kurucu kasasına özeldir. Ziyaretçi modunda bu yeteneği <strong>Canlı Sohbet</strong> üzerinden hemen deneyebilirsiniz.</div>' +
          '<div class="row">' +
            '<a class="btn1" href="' + chatHref + '">Sohbette Demo Dene →</a>' +
            '<button type="button" class="btn2" id="dUnlock">Kurucu Girişi</button>' +
            '<button type="button" class="btn2" id="dClose">Kapat</button>' +
          '</div>' +
        '</div>' +
      '</div>';
    sh.getElementById("dClose").addEventListener("click", function () { demoModalHost.remove(); });
    sh.getElementById("dUnlock").addEventListener("click", function () { demoModalHost.remove(); lockVaultNow(); });
    sh.getElementById("dbg").addEventListener("click", function (e) { if (e.target.id === "dbg") demoModalHost.remove(); });
  }

  function openP2PModal() {
    if (p2pModalHost && document.documentElement.contains(p2pModalHost)) {
      p2pModalHost.style.display = "block";
      return;
    }
    p2pModalHost = document.createElement("div");
    p2pModalHost.id = "synax-p2p-host";
    p2pModalHost.style.cssText = "position:fixed!important;inset:0!important;z-index:2147483647!important;display:block!important;";
    document.documentElement.appendChild(p2pModalHost);
    var sh = p2pModalHost.attachShadow({ mode: "open" });
    sh.innerHTML =
      "<style>" +
      ":host{all:initial;font-family:-apple-system,BlinkMacSystemFont,'SF Pro Text','Inter',sans-serif;color:#e2e8f0;}" +
      "*{box-sizing:border-box;margin:0;padding:0;}" +
      ".bg{position:fixed;inset:0;background:rgba(4,7,12,0.78);backdrop-filter:blur(10px);display:flex;align-items:center;justify-content:center;padding:16px;}" +
      ".box{width:min(520px,94vw);background:#0b121e;border:1px solid rgba(52,211,153,0.28);border-radius:18px;padding:22px;box-shadow:0 24px 64px rgba(0,0,0,0.75);}" +
      ".hd{display:flex;align-items:center;justify-content:space-between;margin-bottom:10px;}" +
      ".ttl{font-size:16px;font-weight:800;color:#f8fafc;letter-spacing:-0.02em;}" +
      ".cls{height:28px;padding:0 10px;border-radius:7px;border:1px solid rgba(148,163,184,0.22);background:transparent;color:#94a3b8;font-size:12px;cursor:pointer;}" +
      ".cls:hover{color:#fff;border-color:#fff;}" +
      ".sub{font-size:12.5px;color:#94a3b8;line-height:1.5;margin-bottom:16px;}" +
      ".cta{display:flex;align-items:center;justify-content:center;width:100%;height:42px;border-radius:10px;background:linear-gradient(135deg,#059669,#0891b2);color:#fff;font-size:13px;font-weight:700;text-decoration:none;margin-bottom:14px;}" +
      ".cta:hover{filter:brightness(1.08);}" +
      ".sec{font-size:11px;font-weight:700;letter-spacing:0.06em;text-transform:uppercase;color:#64748b;margin-bottom:8px;}" +
      ".grid{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin-bottom:14px;}" +
      ".dl{display:flex;align-items:center;justify-content:space-between;padding:9px 11px;border-radius:9px;background:rgba(15,23,42,0.9);border:1px solid rgba(148,163,184,0.18);color:#e2e8f0;font-size:12px;font-weight:600;text-decoration:none;}" +
      ".dl:hover{border-color:#34d399;color:#34d399;}" +
      ".note{font-family:ui-monospace,'SF Mono',Menlo,monospace;font-size:11px;color:#94a3b8;background:rgba(15,23,42,0.8);border:1px solid rgba(148,163,184,0.14);border-radius:9px;padding:10px;line-height:1.45;}" +
      "</style>" +
      '<div class="bg" id="bg">' +
        '<div class="box">' +
          '<div class="hd"><span class="ttl">SYNAX × AlterSend P2P Aktarım</span><button type="button" class="cls" id="clsBtn">Kapat</button></div>' +
          '<p class="sub">Buluta yükleme olmadan, boyut sınırı olmaksızın cihazdan cihaza uçtan uca şifreli (E2EE · Apache-2.0) dosya aktarımı.</p>' +
          '<a class="cta" href="https://altersend.com/" target="_blank" rel="noopener">Tarayıcıdan P2P Gönder / Al (altersend.com) ↗</a>' +
          '<div class="sec">Yerel Uygulama İndir (v2.1.0)</div>' +
          '<div class="grid">' +
            '<a class="dl" href="https://github.com/denislupookov/altersend/releases/download/v2.1.0/AlterSend-2.1.0-arm64.dmg" target="_blank" rel="noopener"><span>macOS (Apple Silicon)</span><span>.dmg</span></a>' +
            '<a class="dl" href="https://github.com/denislupookov/altersend/releases/download/v2.1.0/AlterSend-x86_64.AppImage" target="_blank" rel="noopener"><span>Linux (x86_64)</span><span>.AppImage</span></a>' +
            '<a class="dl" href="https://github.com/denislupookov/altersend/releases/download/v2.1.0/AlterSend-2.1.0.Setup.exe" target="_blank" rel="noopener"><span>Windows</span><span>.exe</span></a>' +
            '<a class="dl" href="https://github.com/denislupookov/altersend/releases/download/v2.1.0/altersend-2.1.0.apk" target="_blank" rel="noopener"><span>Android</span><span>.apk</span></a>' +
          '</div>' +
          '<div class="note">Mac ↔ srv1995409 doğrudan aktarım için:<br>python3 scripts/synax_altersend.py send &lt;dosya&gt;</div>' +
        '</div>' +
      '</div>';
    sh.getElementById("clsBtn").addEventListener("click", function () { p2pModalHost.style.display = "none"; });
    sh.getElementById("bg").addEventListener("click", function (e) { if (e.target.id === "bg") p2pModalHost.style.display = "none"; });
  }

  function createVaultOverlay() {
    if (vaultHost && document.documentElement.contains(vaultHost)) return;

    prevHtmlOverflow = document.documentElement.style.overflow || "";
    document.documentElement.style.overflow = "hidden";

    vaultHost = document.createElement("div");
    vaultHost.id = "synax-vault-host";
    vaultHost.style.cssText = "position:fixed!important;inset:0!important;width:100vw!important;height:100vh!important;z-index:2147483647!important;display:block!important;margin:0!important;padding:0!important;pointer-events:auto!important;";
    document.documentElement.appendChild(vaultHost);

    vaultShadow = vaultHost.attachShadow({ mode: "open" });

    vaultShadow.innerHTML =
      "<style>" +
      ":host{all:initial;display:block;width:100%;height:100%;font-family:-apple-system,BlinkMacSystemFont,'SF Pro Display','Inter','Segoe UI',sans-serif;color:#e2e8f0;}" +
      "*{box-sizing:border-box;margin:0;padding:0;}" +
      ".vault-stage{" +
        "position:relative;width:100%;height:100%;overflow:hidden;" +
        "perspective:2200px;perspective-origin:50% 50%;display:flex;align-items:center;justify-content:center;" +
        "background:radial-gradient(circle at 50% 50%, rgba(16,185,129,0.06), transparent 65%), rgba(3,6,11,0.96);" +
        "transition:background 0.7s ease;" +
      "}" +
      ".vault-stage.doors-open{background:radial-gradient(circle at 75% 50%, rgba(20,184,166,0.16), rgba(3,6,11,0) 68%);pointer-events:none;}" +
      /* Heavy 3D Rotating Bank-Vault Door Hinged on Left with Physical Edge Thickness */
      ".vault-door{" +
        "position:relative;width:100%;height:100%;transform-style:preserve-3d;" +
        "transform-origin:left center;" +
        "transform:rotateY(0deg) translateZ(0px);" +
        "transition:transform 1.18s cubic-bezier(0.22,1,0.36,1), box-shadow 0.9s ease;" +
        "background:linear-gradient(145deg,#131e2e 0%,#09101a 52%,#04070d 100%);" +
        "box-shadow:inset 0 0 120px rgba(0,0,0,0.88), 28px 0 90px rgba(0,0,0,0.92);" +
        "display:flex;align-items:center;justify-content:center;overflow:visible;" +
      "}" +
      ".door-edge{" +
        "position:absolute;top:0;right:0;width:44px;height:100%;transform-origin:right center;" +
        "transform:rotateY(90deg);pointer-events:none;" +
        "background:repeating-linear-gradient(180deg,#334155 0px,#64748b 18px,#1e293b 36px);" +
        "border-left:1px solid rgba(255,255,255,0.22);border-right:1px solid rgba(0,0,0,0.8);" +
        "box-shadow:inset 0 0 18px rgba(0,0,0,0.8);" +
      "}" +
      ".side-bolts{position:absolute;top:0;right:-26px;height:100%;width:28px;display:flex;flex-direction:column;justify-content:space-evenly;pointer-events:none;z-index:5;}" +
      ".sbolt{width:34px;height:22px;border-radius:4px 8px 8px 4px;background:linear-gradient(180deg,#e2e8f0,#64748b 55%,#334155);border:1px solid rgba(255,255,255,0.35);box-shadow:0 4px 12px rgba(0,0,0,0.8);transition:transform 0.44s cubic-bezier(0.4,0,0.2,1);}" +
      ".vault-stage.bolts-retracted .sbolt{transform:translateX(-30px);}" +
      ".vault-stage.doors-open .vault-door{" +
        "transform:rotateY(-112deg) translateZ(18px);" +
        "box-shadow:48px 0 110px rgba(0,0,0,0.96);" +
      "}" +
      ".door-grid{" +
        "position:absolute;inset:0;opacity:0.13;pointer-events:none;" +
        "background-image:linear-gradient(rgba(52,211,153,0.2) 1px,transparent 1px),linear-gradient(90deg,rgba(52,211,153,0.2) 1px,transparent 1px);" +
        "background-size:46px 46px;" +
      "}" +
      ".door-frame{" +
        "position:absolute;inset:18px;border:2px solid rgba(148,163,184,0.14);border-radius:18px;pointer-events:none;" +
        "box-shadow:inset 0 0 50px rgba(0,0,0,0.7);" +
      "}" +
      ".hinge{position:absolute;left:0;width:22px;height:86px;background:linear-gradient(90deg,#334155,#64748b,#1e293b);border-radius:0 6px 6px 0;border:1px solid rgba(255,255,255,0.2);z-index:4;box-shadow:4px 0 16px rgba(0,0,0,0.8);}" +
      ".hinge-top{top:16%;}" +
      ".hinge-bot{bottom:16%;}" +
      ".serial{position:absolute;bottom:28px;left:36px;font-family:ui-monospace,'SF Mono',Menlo,monospace;font-size:10.5px;letter-spacing:0.16em;color:rgba(148,163,184,0.45);text-transform:uppercase;pointer-events:none;}" +
      ".serial-r{left:auto;right:36px;}" +
      /* Circular Armored Bulkhead Ring + 8 Radial Bolts + 6-Spoke Handwheel */
      ".vault-wheel-ring{" +
        "position:absolute;width:min(540px,88vmin);height:min(540px,88vmin);border-radius:50%;" +
        "background:radial-gradient(circle at 35% 30%, rgba(30,41,59,0.55), rgba(7,11,18,0.92) 72%);" +
        "border:3px solid rgba(148,163,184,0.22);" +
        "box-shadow:0 0 0 14px rgba(15,23,42,0.75), 0 0 0 16px rgba(52,211,153,0.14), inset 0 0 60px rgba(0,0,0,0.9);" +
        "display:flex;align-items:center;justify-content:center;pointer-events:none;" +
      "}" +
      ".rbolt-wrap{position:absolute;inset:0;pointer-events:none;}" +
      ".rbolt{" +
        "position:absolute;top:-22px;left:50%;width:22px;height:44px;margin-left:-11px;border-radius:5px;" +
        "background:linear-gradient(90deg,#475569,#cbd5e1 45%,#334155);" +
        "border:1px solid rgba(255,255,255,0.28);box-shadow:0 4px 14px rgba(0,0,0,0.8);" +
        "transition:transform 0.44s cubic-bezier(0.4,0,0.2,1);" +
      "}" +
      ".vault-stage.bolts-retracted .rbolt{transform:translateY(34px);}" +
      ".handwheel-svg{" +
        "width:min(360px,62vmin);height:min(360px,62vmin);" +
        "filter:drop-shadow(0 12px 32px rgba(0,0,0,0.85));" +
        "transition:transform 0.78s cubic-bezier(0.22,1,0.36,1);" +
      "}" +
      ".vault-stage.verifying .handwheel-svg{animation:spinWheel 1.2s linear infinite;}" +
      ".vault-stage.wheel-turned .handwheel-svg{transform:rotate(270deg);}" +
      "@keyframes spinWheel{from{transform:rotate(0deg);}to{transform:rotate(360deg);}}" +
      /* Center Console Card */
      ".center-console{" +
        "position:relative;z-index:6;width:min(420px,90vw);max-height:calc(100vh - 24px);overflow-y:auto;display:flex;flex-direction:column;align-items:center;gap:14px;" +
        "transition:opacity 0.28s ease, transform 0.32s ease;" +
      "}" +
      ".vault-stage.console-hidden .center-console{opacity:0;transform:scale(0.92);pointer-events:none;}" +
      ".card{" +
        "width:100%;padding:24px 24px 20px;border-radius:18px;" +
        "background:rgba(7,11,18,0.88);backdrop-filter:blur(20px);-webkit-backdrop-filter:blur(20px);" +
        "border:1px solid rgba(52,211,153,0.26);" +
        "box-shadow:0 28px 70px rgba(0,0,0,0.85), 0 0 0 1px rgba(255,255,255,0.04) inset;" +
      "}" +
      ".card.shake{animation:vaultShake 0.4s ease;}" +
      "@keyframes vaultShake{0%,100%{transform:translateX(0);}20%{transform:translateX(-8px);}40%{transform:translateX(8px);}60%{transform:translateX(-5px);}80%{transform:translateX(5px);}}" +
      ".head-row{display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px;}" +
      ".badge{" +
        "display:inline-flex;align-items:center;gap:7px;padding:4px 10px;border-radius:999px;" +
        "background:rgba(16,185,129,0.12);border:1px solid rgba(16,185,129,0.32);" +
        "font-family:ui-monospace,'SF Mono',Menlo,monospace;font-size:10.5px;font-weight:700;letter-spacing:0.1em;color:#34d399;text-transform:uppercase;" +
      "}" +
      ".badge-dot{width:6px;height:6px;border-radius:50%;background:#34d399;box-shadow:0 0 8px #34d399;}" +
      ".vault-stage.error .badge{background:rgba(244,63,94,0.14);border-color:rgba(244,63,94,0.38);color:#fda4af;}" +
      ".vault-stage.error .badge-dot{background:#f43f5e;box-shadow:0 0 8px #f43f5e;}" +
      ".mini-logo{width:28px;height:28px;border-radius:7px;overflow:hidden;box-shadow:0 2px 10px rgba(6,182,212,0.25);flex-shrink:0;}" +
      ".mini-logo svg{width:28px;height:28px;display:block;}" +
      "h1{font-size:19px;font-weight:800;letter-spacing:-0.02em;color:#f8fafc;margin-bottom:4px;}" +
      ".sub{font-size:12px;color:#94a3b8;line-height:1.45;margin-bottom:16px;}" +
      ".field{margin-bottom:12px;}" +
      ".label{display:flex;justify-content:space-between;align-items:center;font-size:11px;font-weight:600;letter-spacing:0.04em;color:#cbd5e1;margin-bottom:6px;text-transform:uppercase;}" +
      ".label-hint{font-weight:500;color:#64748b;text-transform:none;letter-spacing:0;}" +
      ".input-wrap{position:relative;display:flex;align-items:center;}" +
      "input{" +
        "width:100%;height:41px;padding:0 13px;border-radius:10px;" +
        "background:rgba(15,23,42,0.9);border:1px solid rgba(148,163,184,0.24);" +
        "color:#f8fafc;font-size:14px;font-family:ui-monospace,'SF Mono',Menlo,monospace;outline:none;" +
        "transition:border-color 0.15s, box-shadow 0.15s;" +
      "}" +
      "input:focus{border-color:#10b981;box-shadow:0 0 0 3px rgba(16,185,129,0.18);}" +
      ".pass-input{padding-right:54px;}" +
      ".toggle-eye{" +
        "position:absolute;right:8px;height:27px;padding:0 8px;border-radius:6px;border:none;" +
        "background:rgba(148,163,184,0.14);color:#94a3b8;font-size:11px;font-weight:600;cursor:pointer;" +
      "}" +
      ".toggle-eye:hover{background:rgba(148,163,184,0.24);color:#f8fafc;}" +
      ".btn-open{" +
        "width:100%;height:43px;margin-top:6px;border:none;border-radius:11px;cursor:pointer;" +
        "background:linear-gradient(135deg,#059669 0%,#0891b2 100%);" +
        "color:#ffffff;font-size:13px;font-weight:800;letter-spacing:0.08em;text-transform:uppercase;" +
        "box-shadow:0 8px 24px rgba(6,182,212,0.28);transition:transform 0.12s, filter 0.15s, opacity 0.15s;" +
      "}" +
      ".btn-open:hover{filter:brightness(1.08);}" +
      ".btn-open:active{transform:scale(0.99);}" +
      ".btn-open:disabled{opacity:0.6;cursor:not-allowed;}" +
      ".msg{min-height:18px;margin-top:10px;font-family:ui-monospace,'SF Mono',Menlo,monospace;font-size:11.5px;color:#94a3b8;text-align:center;}" +
      ".msg.err{color:#fda4af;}" +
      ".msg.ok{color:#34d399;}" +
      ".tier-foot{" +
        "margin-top:12px;padding-top:10px;border-top:1px solid rgba(148,163,184,0.12);" +
        "display:flex;align-items:center;justify-content:space-between;gap:8px;font-size:11px;color:#64748b;" +
      "}" +
      ".tier-pill{padding:3px 8px;border-radius:6px;background:rgba(15,23,42,0.9);border:1px solid rgba(148,163,184,0.18);color:#94a3b8;font-weight:600;}" +
      ".guest-sep{display:flex;align-items:center;gap:8px;margin:12px 0 8px;font-size:10.5px;color:#64748b;text-transform:uppercase;letter-spacing:0.08em;}" +
      ".guest-sep::before,.guest-sep::after{content:'';flex:1;height:1px;background:rgba(148,163,184,0.15);}" +
      ".btn-guest{width:100%;height:42px;border-radius:10px;border:1px solid rgba(56,189,248,0.48);background:linear-gradient(135deg,rgba(20,184,166,0.16),rgba(56,189,248,0.16));color:#e0f2fe;font-size:12.5px;font-weight:700;cursor:pointer;transition:background 0.15s,border-color 0.15s,transform 0.12s;}" +
      ".btn-guest:hover{background:linear-gradient(135deg,rgba(20,184,166,0.28),rgba(56,189,248,0.28));border-color:#38bdf8;color:#ffffff;transform:translateY(-1px);}" +
      "@media (max-width:520px){.hinge{display:none;}.card{padding:20px 16px;}}" +
      "</style>" +
      '<div class="vault-stage" id="stage">' +
        '<div class="vault-door" id="vaultDoor">' +
          '<div class="door-edge"></div>' +
          '<div class="side-bolts"><div class="sbolt"></div><div class="sbolt"></div><div class="sbolt"></div><div class="sbolt"></div></div>' +
          '<div class="door-grid"></div><div class="door-frame"></div>' +
          '<div class="hinge hinge-top"></div><div class="hinge hinge-bot"></div>' +
          '<span class="serial">SYNAX-VAULT // ZERO-TRUST</span>' +
          '<span class="serial serial-r">SOVEREIGN-7.5 // HINGE-LOCK</span>' +
          '<div class="vault-wheel-ring">' +
            buildRadialBolts() +
            '<svg class="handwheel-svg" viewBox="0 0 200 200">' +
              '<defs>' +
                '<linearGradient id="steelGrad" x1="0%" y1="0%" x2="100%" y2="100%">' +
                  '<stop offset="0%" stop-color="#cbd5e1"/><stop offset="50%" stop-color="#64748b"/><stop offset="100%" stop-color="#334155"/>' +
                '</linearGradient>' +
              '</defs>' +
              buildDialTicks() +
              '<circle cx="100" cy="100" r="74" fill="none" stroke="url(#steelGrad)" stroke-width="11"/>' +
              '<circle cx="100" cy="100" r="74" fill="none" stroke="rgba(52,211,153,0.35)" stroke-width="1.5" stroke-dasharray="28 18"/>' +
              buildHandwheelSpokes() +
              '<circle cx="100" cy="100" r="24" fill="#0b121e" stroke="url(#steelGrad)" stroke-width="5"/>' +
              '<circle cx="100" cy="100" r="9" fill="#34d399" fill-opacity="0.85"/>' +
            '</svg>' +
          '</div>' +
          '<div class="center-console">' +
            '<form class="card" id="vaultForm" autocomplete="off">' +
              '<div class="head-row">' +
                '<div class="badge" id="vaultBadge"><span class="badge-dot"></span><span id="badgeText">SYNAX ANA KASA · MÜHÜRLÜ</span></div>' +
                '<span class="mini-logo">' + SVG_ICON + '</span>' +
              '</div>' +
              '<h1>Kurucu Kasa Girişi</h1>' +
              '<p class="sub">Dr. Ömer Faruk Aydın — Tüm SYNAX alan adları ve alt modüller şifreli kasa koruması altındadır.</p>' +
              '<div class="field">' +
                '<label class="label" for="passInput">Kurucu Anahtarı <span class="label-hint">PBKDF2-SHA256</span></label>' +
                '<div class="input-wrap">' +
                  '<input id="passInput" class="pass-input" type="password" placeholder="Ana kasa parolası..." required />' +
                  '<button type="button" class="toggle-eye" id="toggleEye">Göster</button>' +
                '</div>' +
              '</div>' +
              '<div class="field" id="totpField">' +
                '<label class="label" for="totpInput">2FA Doğrulama Kodu <span class="label-hint">6 haneli TOTP</span></label>' +
                '<input id="totpInput" type="text" inputmode="numeric" maxlength="6" placeholder="000000" />' +
              '</div>' +
              '<button type="submit" class="btn-open" id="unlockBtn">KASAYI AÇ</button>' +
              '<div class="guest-sep">veya</div>' +
              '<button type="button" class="btn-guest" id="guestEnterBtn">Misafir / Ziyaretçi Girişi (Sohbet &amp; Demo Alanı)</button>' +
              '<div class="msg" id="vaultMsg">Oturum doğrulanıyor...</div>' +
              '<div class="tier-foot">' +
                '<span>Mod: Kişisel Kasa</span>' +
                '<span class="tier-pill">Katman: Kurucu (Üyelikler Yakında)</span>' +
              '</div>' +
            '</form>' +
          '</div>' +
        '</div>' +
      '</div>';

    var passInput = vaultShadow.getElementById("passInput");
    var toggleEye = vaultShadow.getElementById("toggleEye");
    var form = vaultShadow.getElementById("vaultForm");
    var guestBtn = vaultShadow.getElementById("guestEnterBtn");

    toggleEye.addEventListener("click", function () {
      var isPw = passInput.type === "password";
      passInput.type = isPw ? "text" : "password";
      toggleEye.textContent = isPw ? "Gizle" : "Göster";
    });

    if (guestBtn) {
      guestBtn.addEventListener("click", function () {
        writeTier("guest");
        var act = detectActive();
        if (!VISITOR_ALLOWED[act]) {
          window.location.href = "https://synaxcode.com/#svt=guest";
          return;
        }
        playOpenAnimation(false, "", "guest");
      });
    }

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      handleUnlockSubmit();
    });
  }

  function setVaultMessage(text, type) {
    if (!vaultShadow) return;
    var msg = vaultShadow.getElementById("vaultMsg");
    if (!msg) return;
    msg.textContent = text || "";
    msg.className = "msg" + (type ? " " + type : "");
  }

  function playOpenAnimation(fastMode, token, tier) {
    var effTier = tier || "founder";
    setBarVaultState(true, effTier);
    try { sessionStorage.setItem(OPENED_KEY, "1"); } catch (_) {}
    try {
      window.dispatchEvent(new CustomEvent("synax:vault-unlocked", { detail: { token: token, tier: effTier } }));
    } catch (_) {}

    if (!vaultHost || !vaultShadow) {
      document.documentElement.style.overflow = prevHtmlOverflow;
      return;
    }

    var stage = vaultShadow.getElementById("stage");
    var badgeText = vaultShadow.getElementById("badgeText");
    if (badgeText) badgeText.textContent = (effTier === "guest") ? "ZİYARETÇİ DEMO ALANI AÇILIYOR" : "KİMLİK DOĞRULANDI · KASA AÇILIYOR";
    setVaultMessage((effTier === "guest") ? "Ziyaretçi demo alanı açılıyor..." : "Mühür çözülüyor...", "ok");

    if (fastMode) {
      stage.classList.add("console-hidden", "wheel-turned", "bolts-retracted", "doors-open");
      setTimeout(function () {
        if (vaultHost) vaultHost.style.display = "none";
        document.documentElement.style.overflow = prevHtmlOverflow;
      }, 650);
      return;
    }

    stage.classList.remove("verifying", "error");
    stage.classList.add("console-hidden");

    setTimeout(function () {
      if (stage) stage.classList.add("wheel-turned");
    }, 180);

    setTimeout(function () {
      if (stage) stage.classList.add("bolts-retracted");
    }, 620);

    setTimeout(function () {
      if (stage) stage.classList.add("doors-open");
    }, 920);

    setTimeout(function () {
      if (vaultHost) vaultHost.style.display = "none";
      document.documentElement.style.overflow = prevHtmlOverflow;
    }, 1980);
  }

  function lockVaultNow() {
    clearToken();
    setBarVaultState(false);
    createVaultOverlay();

    var stage = vaultShadow.getElementById("stage");
    var badgeText = vaultShadow.getElementById("badgeText");
    var passInput = vaultShadow.getElementById("passInput");
    var totpInput = vaultShadow.getElementById("totpInput");

    // Start from swung-open door and animate rotating shut -> bolts slamming -> wheel locking
    stage.className = "vault-stage console-hidden wheel-turned bolts-retracted doors-open";
    vaultHost.style.display = "block";
    if (passInput) passInput.value = "";
    if (totpInput) totpInput.value = "";
    if (badgeText) badgeText.textContent = "SYNAX ANA KASA · MÜHÜRLÜ";

    void stage.offsetWidth;

    setTimeout(function () {
      if (stage) stage.classList.remove("doors-open");
    }, 30);

    setTimeout(function () {
      if (stage) stage.classList.remove("bolts-retracted");
    }, 780);

    setTimeout(function () {
      if (stage) stage.classList.remove("wheel-turned");
    }, 980);

    setTimeout(function () {
      if (stage) stage.classList.remove("console-hidden");
      setVaultMessage("Kasa mühürlendi. Erişim için kurucu anahtarını girin.", "");
      if (passInput) passInput.focus();
    }, 1350);
  }

  function handleUnlockSubmit() {
    if (!vaultShadow) return;
    var stage = vaultShadow.getElementById("stage");
    var card = vaultShadow.getElementById("vaultForm");
    var btn = vaultShadow.getElementById("unlockBtn");
    var passInput = vaultShadow.getElementById("passInput");
    var totpInput = vaultShadow.getElementById("totpInput");

    var passVal = passInput ? passInput.value : "";
    var totpVal = totpInput ? totpInput.value.trim() : "";
    if (!passVal) {
      setVaultMessage("Kurucu anahtarı boş bırakılamaz.", "err");
      return;
    }

    stage.classList.remove("error");
    stage.classList.add("verifying");
    card.classList.remove("shake");
    btn.disabled = true;
    btn.textContent = "DOĞRULANIYOR...";
    setVaultMessage("Kriptografik doğrulama yapılıyor...", "");

    fetch(getVaultApiBase() + "?action=verify_sovereign", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        action: "verify_sovereign",
        sovereign_passkey: passVal,
        totp_code: totpVal
      })
    })
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (d) {
          return { ok: r.ok, data: d };
        });
      })
      .then(function (res) {
        stage.classList.remove("verifying");
        btn.disabled = false;
        btn.textContent = "KASAYI AÇ";

        if (res.ok && res.data && res.data.authorized && res.data.sovereign_token) {
          writeToken(res.data.sovereign_token);
          writeTier("founder");
          playOpenAnimation(false, res.data.sovereign_token, "founder");
        } else {
          stage.classList.add("error");
          void card.offsetWidth;
          card.classList.add("shake");
          setVaultMessage((res.data && res.data.error) || "Doğrulama başarısız.", "err");
        }
      })
      .catch(function () {
        stage.classList.remove("verifying");
        stage.classList.add("error");
        btn.disabled = false;
        btn.textContent = "KASAYI AÇ";
        setVaultMessage("Kasa doğrulama sunucusuna ulaşılamadı.", "err");
      });
  }

  function verifyInitialSession(handoffDone) {
    createVaultOverlay();
    var code = handoffDone ? "" : takeHandoffCode();
    if (code) {
      vaultCall("vault_handoff_redeem", { code: code })
        .then(function (d) { if (d && d.sovereign_token) writeToken(d.sovereign_token); })
        .catch(function () {})
        .then(function () { verifyInitialSession(true); });
      return;
    }
    var token = getStoredToken();
    var savedTier = readTier();
    var act = detectActive();
    var alreadyOpened = false;
    try { alreadyOpened = sessionStorage.getItem(OPENED_KEY) === "1"; } catch (_) {}

    if (!token && savedTier === "guest") {
      if (VISITOR_ALLOWED[act]) {
        playOpenAnimation(alreadyOpened, "", "guest");
      } else {
        setBarVaultState(false, "locked");
        setVaultMessage("Bu modül yalnızca Kurucu içindir. Sohbet/Vitrin için Ziyaretçi Girişi'ni kullanın.", "err");
      }
      return;
    }

    if (!token) {
      setBarVaultState(false, "locked");
      setVaultMessage(VISITOR_ALLOWED[act] ? "Kurucu anahtarını girin veya Ziyaretçi olarak deneyin." : "Bu modül Kurucu kilidi altındadır.", "");
      var p = vaultShadow && vaultShadow.getElementById("passInput");
      if (p) setTimeout(function () { p.focus(); }, 60);
      return;
    }

    fetch(getVaultApiBase() + "?action=verify_vault_session", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-SYNAX-SOVEREIGN-TOKEN": token
      },
      body: JSON.stringify({ action: "verify_vault_session", sovereign_token: token })
    })
      .then(function (r) { return r.json().catch(function () { return {}; }); })
      .then(function (d) {
        if (d && d.authorized) {
          writeToken(token);
          writeTier("founder");
          playOpenAnimation(alreadyOpened, token, "founder");
        } else {
          clearToken();
          setBarVaultState(false, "locked");
          setVaultMessage("Oturum süresi doldu. Kasayı yeniden açın.", "err");
        }
      })
      .catch(function () {
        setBarVaultState(false, "locked");
        setVaultMessage("Sunucu doğrulaması bekleniyor...", "err");
      });
  }

  function mountBar() {
    if (!document.body) return;

    document.querySelectorAll("#synax-os-bar, .synax-suite-bar, synax-os-bar").forEach(function (el) {
      el.remove();
    });

    if (document.head && !document.getElementById("synax-flagship-favicon")) {
      document.querySelectorAll('link[rel="icon"], link[rel="shortcut icon"]').forEach(function (n) { n.remove(); });
      var fav = document.createElement("link");
      fav.id = "synax-flagship-favicon";
      fav.rel = "icon";
      fav.type = "image/svg+xml";
      fav.href = "data:image/svg+xml," + encodeURIComponent(SVG_ICON);
      document.head.appendChild(fav);
    }

    if (!document.getElementById("synax-os-body-offset")) {
      var st = document.createElement("style");
      st.id = "synax-os-body-offset";
      st.textContent = "html{scroll-padding-top:48px!important;}body{padding-top:40px!important;box-sizing:border-box!important;}header.sx-topbar,header.nav{top:40px!important;}";
      document.head.appendChild(st);
    }

    var host = document.createElement("div");
    host.id = "synax-os-bar-host";
    host.style.cssText = "position:fixed!important;top:0!important;left:0!important;right:0!important;width:100%!important;height:40px!important;z-index:2147483646!important;margin:0!important;padding:0!important;display:block!important;pointer-events:auto!important;";
    document.body.insertBefore(host, document.body.firstChild);

    var shadow = host.attachShadow({ mode: "open" });
    var activeId = detectActive();

    var linksHtml = ITEMS.map(function (it) {
      var cls = it.id === activeId ? "item active" : "item";
      return '<a class="' + cls + '" data-item-id="' + it.id + '" href="' + it.href + '">' + it.label + "</a>";
    }).join("");

    shadow.innerHTML =
      "<style>" +
      ":host{all:initial;display:block;width:100%;height:40px;}" +
      "*{box-sizing:border-box;margin:0;padding:0;}" +
      ".bar{" +
        "width:100%;height:40px;padding:0 16px;" +
        "display:flex;align-items:center;justify-content:space-between;" +
        "background:rgba(255,255,255,0.92);" +
        "backdrop-filter:blur(24px) saturate(180%);-webkit-backdrop-filter:blur(24px) saturate(180%);" +
        "border-bottom:1px solid rgba(15,23,42,0.09);" +
        "box-shadow:0 1px 2px rgba(15,23,42,0.04);" +
        'font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text","Segoe UI",Inter,sans-serif;' +
        "font-size:12.5px;line-height:1;color:#0f172a;user-select:none;-webkit-user-select:none;" +
      "}" +
      ".left{display:flex;align-items:center;gap:2px;overflow-x:auto;scrollbar-width:none;min-width:0;}" +
      ".left::-webkit-scrollbar{display:none;}" +
      ".brand{" +
        "display:inline-flex;align-items:center;gap:7px;height:28px;padding:0 9px 0 4px;border-radius:7px;" +
        "color:#0f172a;font-weight:800;font-size:13px;letter-spacing:-0.02em;text-decoration:none;white-space:nowrap;flex-shrink:0;" +
      "}" +
      ".brand:hover{background:rgba(15,23,42,0.06);}" +
      ".mark{display:inline-flex;align-items:center;justify-content:center;width:24px;height:24px;border-radius:7px;overflow:hidden;box-shadow:0 1px 4px rgba(15,23,42,0.22);flex-shrink:0;}" +
      ".mark svg{width:24px;height:24px;display:block;}" +
      ".sep{width:1px;height:16px;background:rgba(15,23,42,0.14);margin:0 8px;flex-shrink:0;}" +
      ".item{display:inline-flex;align-items:center;height:27px;padding:0 10px;border-radius:6px;color:#334155;font-weight:500;font-size:12.5px;text-decoration:none;white-space:nowrap;flex-shrink:0;transition:background .12s,color .12s;}" +
      ".item:hover{background:rgba(15,23,42,0.06);color:#0f172a;}" +
      ".item.active{background:rgba(15,118,110,0.12);color:#0f766e;font-weight:600;}" +
      ".right{display:flex;align-items:center;gap:10px;flex-shrink:0;padding-left:12px;font-size:11.5px;color:#475569;font-weight:600;}" +
      ".status{display:inline-flex;align-items:center;gap:6px;white-space:nowrap;}" +
      ".dot{width:7px;height:7px;border-radius:50%;background:#10b981;box-shadow:0 0 0 2px rgba(16,185,129,0.22);}" +
      ".dot.locked{background:#f59e0b;box-shadow:0 0 0 2px rgba(245,158,11,0.22);}" +
      ".dot.guest{background:#38bdf8;box-shadow:0 0 0 2px rgba(56,189,248,0.22);}" +
      ".lock-btn{display:none;align-items:center;height:24px;padding:0 8px;border-radius:6px;border:1px solid rgba(15,23,42,0.14);background:rgba(15,23,42,0.04);color:#0f172a;font-size:11px;font-weight:600;cursor:pointer;}" +
      ".lock-btn:hover{background:rgba(244,63,94,0.1);border-color:rgba(244,63,94,0.3);color:#be123c;}" +
      ".p2p-btn{display:none;align-items:center;height:24px;padding:0 8px;border-radius:6px;border:1px solid rgba(15,118,110,0.22);background:rgba(15,118,110,0.08);color:#0f766e;font-size:11px;font-weight:600;cursor:pointer;white-space:nowrap;}" +
      ".p2p-btn:hover{background:rgba(15,118,110,0.16);}" +
      ".clock{font-variant-numeric:tabular-nums;color:#0f172a;white-space:nowrap;}" +
      "@media (max-width:860px){.right{display:none;}}" +
      "</style>" +
      '<div class="bar" role="navigation" aria-label="SYNAX OS Menu Bar">' +
        '<div class="left">' +
          '<a class="brand" href="https://synaxcode.com"><span class="mark">' + SVG_ICON + '</span><span>SYNAX</span></a>' +
          '<span class="sep" aria-hidden="true"></span>' +
          linksHtml +
        "</div>" +
        '<div class="right">' +
          '<span class="status" id="vaultStatus"><span class="dot locked"></span>KASA MÜHÜRLÜ</span>' +
          '<button type="button" class="p2p-btn" id="p2pBtn" title="AlterSend Şifreli P2P Dosya Aktarımı">P2P Aktarım</button>' +
          '<button type="button" class="lock-btn" id="lockBtn" title="Ana Kasayı Kilitle">Kilitle</button>' +
          '<span class="clock" id="clk">--:--</span>' +
        "</div>" +
      "</div>";

    barStatusEl = shadow.getElementById("vaultStatus");
    barLockBtn = shadow.getElementById("lockBtn");
    barP2pBtn = shadow.getElementById("p2pBtn");
    setBarVaultState(isVaultUnlocked, currentAccessTier);

    if (barLockBtn) {
      barLockBtn.addEventListener("click", lockVaultNow);
    }
    if (barP2pBtn) {
      barP2pBtn.addEventListener("click", openP2PModal);
    }

    shadow.querySelectorAll("a[href]").forEach(function (a) {
      a.addEventListener("click", function (e) {
        var itemId = a.getAttribute("data-item-id") || "";
        if (currentAccessTier === "guest" && itemId && !VISITOR_ALLOWED[itemId] && DEMO_MODULES[itemId]) {
          e.preventDefault();
          openDemoModuleModal(itemId);
          return;
        }
        var tok = getStoredToken();
        if (!tok && currentAccessTier === "guest") {
          var nextGuestHref = appendGuestToUrl(a.href);
          if (nextGuestHref !== a.href) {
            e.preventDefault();
            window.location.href = nextGuestHref;
          }
          return;
        }
        if (!tok || !needsHandoff(a.href)) return;
        e.preventDefault();
        goWithHandoff(a.href, tok);
      });
    });

    var clk = shadow.getElementById("clk");
    function tick() {
      if (!clk) return;
      clk.textContent = new Date().toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
    }
    tick();
    setInterval(tick, 30000);
  }

  document.addEventListener("click", function (e) {
    var a = e.target && e.target.closest ? e.target.closest("a[href]") : null;
    if (!a) return;
    var tok = getStoredToken();
    if (!tok || !needsHandoff(a.href)) return;
    e.preventDefault();
    e.stopPropagation();
    goWithHandoff(a.href, tok);
  }, true);

  verifyInitialSession();

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mountBar);
  } else {
    mountBar();
  }

  window.SYNAX_VAULT = {
    lock: lockVaultNow,
    openTransfer: openP2PModal,
    openDemo: openDemoModuleModal,
    getToken: getStoredToken,
    getTier: function () { return currentAccessTier; },
    isUnlocked: function () { return isVaultUnlocked; }
  };
})();
