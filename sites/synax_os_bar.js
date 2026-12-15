/* SYNAX OS — Universal Shadow-DOM Menu Bar (Pixel-Identical Across All Domains & Subdomains) */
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

  function mount() {
    if (!document.body) return;

    // Remove any legacy bars so there is NEVER a duplicate bar
    document.querySelectorAll("#synax-os-bar, .synax-suite-bar, synax-os-bar").forEach(function (el) {
      el.remove();
    });

    // Inject flagship SYNAX SVG favicon across every domain & subdomain
    var svgIcon = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><defs><linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#070B12"/><stop offset="100%" stop-color="#0F1F2E"/></linearGradient><linearGradient id="gem" x1="0%" y1="0%" x2="100%" y2="100%"><stop offset="0%" stop-color="#34D399"/><stop offset="100%" stop-color="#06B6D4"/></linearGradient></defs><rect width="64" height="64" rx="15" fill="url(#bg)"/><polygon points="32,9 51,32 32,55 13,32" fill="url(#gem)" fill-opacity="0.2" stroke="url(#gem)" stroke-width="2.6" stroke-linejoin="round"/><polyline points="11,33 21,33 25,25 30,41 35,19 40,36 44,33 53,33" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/></svg>';
    if (document.head && !document.getElementById("synax-flagship-favicon")) {
      document.querySelectorAll('link[rel="icon"], link[rel="shortcut icon"]').forEach(function (n) { n.remove(); });
      var fav = document.createElement("link");
      fav.id = "synax-flagship-favicon";
      fav.rel = "icon";
      fav.type = "image/svg+xml";
      fav.href = "data:image/svg+xml," + encodeURIComponent(svgIcon);
      document.head.appendChild(fav);
    }

    // Reserve exact 40px top space without breaking flex/grid body layouts
    if (!document.getElementById("synax-os-body-offset")) {
      var st = document.createElement("style");
      st.id = "synax-os-body-offset";
      st.textContent = "html{scroll-padding-top:48px!important;}body{padding-top:40px!important;box-sizing:border-box!important;}header.sx-topbar,header.nav{top:40px!important;}";
      document.head.appendChild(st);
    }

    var host = document.createElement("div");
    host.id = "synax-os-bar-host";
    host.style.cssText = "position:fixed!important;top:0!important;left:0!important;right:0!important;width:100%!important;height:40px!important;z-index:2147483647!important;margin:0!important;padding:0!important;display:block!important;pointer-events:auto!important;";
    document.body.insertBefore(host, document.body.firstChild);

    var shadow = host.attachShadow({ mode: "open" });
    var activeId = detectActive();

    var linksHtml = ITEMS.map(function (it) {
      var cls = it.id === activeId ? "item active" : "item";
      return '<a class="' + cls + '" href="' + it.href + '">' + it.label + "</a>";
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
      ".mark{" +
        "display:inline-flex;align-items:center;justify-content:center;width:24px;height:24px;border-radius:7px;" +
        "overflow:hidden;box-shadow:0 1px 4px rgba(15,23,42,0.22);flex-shrink:0;" +
      "}" +
      ".mark svg{width:24px;height:24px;display:block;}" +
      ".sep{width:1px;height:16px;background:rgba(15,23,42,0.14);margin:0 8px;flex-shrink:0;}" +
      ".item{" +
        "display:inline-flex;align-items:center;height:27px;padding:0 10px;border-radius:6px;" +
        "color:#334155;font-weight:500;font-size:12.5px;text-decoration:none;white-space:nowrap;flex-shrink:0;" +
        "transition:background .12s,color .12s;" +
      "}" +
      ".item:hover{background:rgba(15,23,42,0.06);color:#0f172a;}" +
      ".item.active{background:rgba(15,118,110,0.12);color:#0f766e;font-weight:600;}" +
      ".right{display:flex;align-items:center;gap:10px;flex-shrink:0;padding-left:12px;font-size:11.5px;color:#475569;font-weight:600;}" +
      ".status{display:inline-flex;align-items:center;gap:6px;white-space:nowrap;}" +
      ".dot{width:7px;height:7px;border-radius:50%;background:#10b981;box-shadow:0 0 0 2px rgba(16,185,129,0.22);}" +
      ".clock{font-variant-numeric:tabular-nums;color:#0f172a;white-space:nowrap;}" +
      "@media (max-width:860px){.right{display:none;}}" +
      "</style>" +
      '<div class="bar" role="navigation" aria-label="SYNAX OS Menu Bar">' +
        '<div class="left">' +
          '<a class="brand" href="https://synaxcode.com"><span class="mark">' + svgIcon + '</span><span>SYNAX</span></a>' +
          '<span class="sep" aria-hidden="true"></span>' +
          linksHtml +
        "</div>" +
        '<div class="right">' +
          '<span class="status"><span class="dot"></span>SYNAX OS v7.5</span>' +
          '<span class="clock" id="clk">--:--</span>' +
        "</div>" +
      "</div>";

    var clk = shadow.getElementById("clk");
    function tick() {
      if (!clk) return;
      clk.textContent = new Date().toLocaleTimeString("tr-TR", { hour: "2-digit", minute: "2-digit" });
    }
    tick();
    setInterval(tick, 30000);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", mount);
  } else {
    mount();
  }
})();
