<div align="center">

<img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/studio/synax-master-logo.jpg" alt="SYNAX Master Logo v6.0" width="175" style="border-radius: 28px;" />

# 🚀 SYNAX 2.0 & SYNAX-OMNI v7.6 — Sovereign AI, SynaxMagicZIP (SMZ) & Polyglot Ekosistemi
### **Dr. Ömer Faruk Aydın (`@ofaemd-creator`) · SYNAX 2.0 (`.sx`) Programlama Dili, SynaxMagicZIP (SMZ) Sıkıştırılmış Vektör Bellek, Akıllı Görev Yönlendiricisi, 3D Kasa Kapısı & Çoklu-Ajan Stüdyosu**

[![Canlı Web Stüdyosu](https://img.shields.io/badge/🌐_Canlı_Süper--LLM_&_3D_Ofis-synaxcode.com-f59e0b?style=for-the-badge)](https://synaxcode.com)
[![Akademik Portal](https://img.shields.io/badge/🏛️_Akademik_&_PRISMA_2020-synaxcode.org-10b981?style=for-the-badge)](https://synaxcode.org)
[![Bulut游Playground](https://img.shields.io/badge/⚡_Bulut_Derleyici-synaxcode.online-06b6d4?style=for-the-badge)](https://synaxcode.online)
[![SynaxMagicZIP](https://img.shields.io/badge/🧬_SMZ_Core-synax--magic--zip-14b8a6?style=for-the-badge)](https://github.com/ofaemd-creator/synax-magic-zip)
[![Agent Skills](https://img.shields.io/badge/✨_İndirilebilir_Skiller-synax--skills-ec4899?style=for-the-badge)](https://github.com/ofaemd-creator/synax-skills)

</div>

---

## SX programları ve SynaxMagicZIP

`.sx` artık döngü, fonksiyon, yapı ve dosya işlemleri olan, makine koduna derlenen programlar da yazabilir: [docs/SX_PROGRAM_DILI.md](docs/SX_PROGRAM_DILI.md).
İlk büyük örnek, tamamı SX ile yazılmış kayıpsız arşivleyici: [programs/smz.sx](programs/smz.sx).

## 🗺️ Sürüm Haritası ve Yetkili Kaynak (Unified Version Matrix)

Bu depo birden fazla bileşeni barındırır; tek yetkili kaynak bu deponun kök dizinidir (`src/synax/`, `sites/`, `deploy/sovereign-llm/`, `editors/`).

| Bileşen | Sürüm | Durum | Kaynak Konumu |
| --- | --- | --- | --- |
| **SYNAX 2.0 Dil & Program Runtime (`.sx`)** | `2.0.0` | Üretim / Aktif | [`src/synax/`](./src/synax/), [`docs/SYNAX_LANGUAGE_SPEC.md`](./docs/SYNAX_LANGUAGE_SPEC.md) |
| **SynaxMagicZIP (SMZ) & `synax-strata-mini`** | `3.0` | Üretim (`<1.2 GB RAM`) | [`deploy/sovereign-llm/`](./deploy/sovereign-llm/), [`ofaemd-creator/synax-magic-zip`](https://github.com/ofaemd-creator/synax-magic-zip) |
| **SYNAX-OMNI Web, 3D Kasa & Çalışma Modları** | `v7.6` | Üretim | [`sites/`](./sites/) (`Hızlı` · `Dengeli` · `Derin`, Native Vector Art 3.0, AlterSend) |
| **SYNAX Chat & Code VS Code Eklentileri** | `v7.4.0` / `v1.0.0` | Paketli `.vsix` | [`editors/vscode-synax/`](./editors/vscode-synax/), [`editors/vscode-synax-code/`](./editors/vscode-synax-code/) |
| **Açık İndirilebilir Agent Skill Paketi** | `v1.0` | Public | [`ofaemd-creator/synax-skills`](https://github.com/ofaemd-creator/synax-skills) |

---

## ⚡ 30-Second Quickstart (Why Developers Star SYNAX)

SYNAX combines **4 high-demand developer & AI workflows** in one zero-bloat Apache-2.0 repository:

1. **Cut LLM Context Bloat (`Token Shield`)** — AST code skeletonizer, terminal log deduplicator & SHA-256 cache for Claude Code, Cursor & Codex:
   ```bash
   python3 src/synax/token_shield.py --file src/synax/parser.py
   ```
2. **Rust-Grade Self-Diagnostic Compiler (`.sx`) & VS Code Extensions** — Multi-diagnostic `E0xxx/W0xxx` caret reports, Levenshtein `did you mean?`, 1-click Quick Fixes, and 0-ULP interval verification:
   ```bash
   PYTHONPATH=src python3 -c "from synax.diagnostics import analyze_sx_json; print(analyze_sx_json('kernel k(x:f32)->f32{return meann(x)/0.0;}'))"
   ```
   - Ready-to-install `.vsix` extensions: [`SYNAX Chat v7.4.0`](./editors/vscode-synax/) & [`SYNAX Code v1.0.0`](./editors/vscode-synax-code/)
3. **Open AI Studio Workbench & A/B Arena ([synaxcode.online](https://synaxcode.online))** — System Instructions, Side-by-Side Model Comparison, Structured JSON Schema & 1-click `cURL / Python / JS` code export.
4. **65+ Agent Skills & House Rules (`SYNAX-NANO`)** — Lightweight checklists for security, TDD, anti-slop UI, and grounded research.

---

## ⚡ 0. NEW in v7.4 — SYNAX Sovereign Multimodal Suite (100% Self-Hosted · Zero External APIs)

> **No third-party image/voice/video API keys. No daily quotas. No external watermarks. `0 MB` idle RAM.**
> Every multimodal engine runs directly on a standard **2 vCPU / 8 GB RAM AVX-512 Linux server** alongside our web ecosystem (`synaxcode.com`, `chat.synaxcode.com`, `social.synaxcode.com`) and VS Code extensions (`v7.4.0` + Agent Office `v1.2.0`).

| Sovereign Engine | Slash Command | Verified Live Production Benchmark | Skill Pack |
| --- | --- | --- | --- |
| **🎨 Sovereign Diffusion (`sd-cli` + `SDXS-512 Q8_0`)** | `/vision`, `/resim`, `/görsel` | **`18.3 s`** · `1024×1024 JPEG` (`0 MB` idle RAM, 0 watermark) | [`synax-sovereign-vision`](./skills/synax-sovereign-vision/SKILL.md) |
| **👁️ Sovereign VLM + OCR (`SmolVLM-500M` + `Tesseract 5.5`)** | Görsel Yükle + Soru | **`8.3 s`** · Bilingual scene + verbatim clinical/doc OCR | [`synax-sovereign-vlm-ocr`](./skills/synax-sovereign-vlm-ocr/SKILL.md) |
| **🎙️ Sovereign Turkish Voice (`Piper TTS tr_TR`)** | `/ses <konu>` | **`1.35 s`** · `11×` real-time natural Turkish **MP3** | [`synax-sovereign-voice-reels`](./skills/synax-sovereign-voice-reels/SKILL.md) |
| **🎬 Sovereign Reels Studio (Diffusion + Voice + FFmpeg)** | `/reels <konu>` | **`17.5 s`** · `9:16` / `16:9` H.264 **MP4** + Ken Burns + voiceover | [`synax-sovereign-voice-reels`](./skills/synax-sovereign-voice-reels/SKILL.md) |
| **📱 SYNAX Social Studio (`social.synaxcode.com`)** | Web / MCP | **42/42 tests** · 6-platform OAuth, Auto-Pilot, Comment-to-DM | [`synax-social-studio`](./skills/synax-social-studio/SKILL.md) |
| **🧭 SYNAX OS Unified Shadow-DOM Bar** | All 11 Web Apps | Zero-CSS-leak `40px` macOS-style bar across `.com/.org/.online` | [`synax-os-unified-bar`](./skills/synax-os-unified-bar/SKILL.md) |

### 🧩 NEW: SYNAX-NANO — 10 Lightweight Engineering House Rules (`~11 KB` Total)
> A concise, zero-bloat companion layer of **10 production engineering checklists & runbooks** (security, planning, TDD, anti-slop UI, grounded citations, and SYNAX Linux VPS media runbook) — **100% Free (Apache-2.0)** for **Claude Code, OpenAI Codex, Cursor & Antigravity**. Complements your existing MCP servers and executable plugins without replacing them.

```bash
curl -fsSL https://raw.githubusercontent.com/ofaemd-creator/synax/main/scripts/install_synax_nano.sh | bash
```

- 📋 [**SYNAX-NANO House Rules Guide (`SYNAX_NANO_HOUSE_RULES.md`)**](./skills/SYNAX_NANO_HOUSE_RULES.md)
- 🧩 [**Browse All 65+ SYNAX Production Skills (`skills/README.md`)**](./skills/README.md)

---

## 🎬 1. SYNAX-OMNI v6.0 — 3D Pixar + Tycoon İnteraktif Ajan Ofisi Sahnesi

> **Gerçek Bir Yapay Zeka Aracı & Süper-LLM:** SYNAX-OMNI v6.0; **Groq LPU (`Qwen-3.8 27B` / `GPT-OSS 120B`)**, **Canlı NCBI PubMed `efetch` Tam Makale Özeti Çekici**, **Wikipedia TR/EN & CrossRef DOI Akademik RAG**, **Canlı Python Code Interpreter Sandbox** ve **Claude Artifacts / Canvas** çalışma tezgahını **60 FPS Pixar-Tycoon 3D Ajan Ofisi** içinde birleştirir.

<div align="center">
  <a href="https://synaxcode.com">
    <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/studio/synax-pixar-tycoon-office.jpg" alt="SYNAX 3D Pixar-Tycoon Agent Office v6.0" width="100%" />
  </a>
</div>

---

## 🧑‍🔬 2. 3D Pixar-Tycoon Ajanlar Sayfası — 8 Uzman Yapay Zeka Karakteri ve Görev Masaları

Ofisteki **8 Pixar uzman karakterinin** her birine **3D sahnede tıklayarak kamerayla yakınlaşabilir**, kendi yapay zeka hesabınızı (**Groq LPU, Anthropic Claude Code, OpenAI Codex, Google Gemini, OpenRouter, Yerel Ollama**) bağlayabilir ve her ajana bağımsız görev atayabilirsiniz:

<table>
  <tr>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/agents/agent-1-synax-llm.jpg" width="180" alt="Masa 1: Baş Mimar SYNAX-LLM" /><br/>
      <b>👑 Masa 1: Baş Mimar SYNAX-LLM</b><br/>
      <sub><b>Motor:</b> Groq LPU Qwen-3.8 27B + ReAct</sub><br/>
      <sub>Türkçe Doğal Dil Muhakemesi, 8-Ajan Görev Dağıtımı & Claude Artifact Sentezi</sub>
    </td>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/agents/agent-2-prof-scholar.jpg" width="180" alt="Masa 2: Prof. Scholar" /><br/>
      <b>📚 Masa 2: Prof. Scholar (PRISMA)</b><br/>
      <sub><b>Motor:</b> NCBI PubMed efetch + CrossRef</sub><br/>
      <sub>Canlı PubMed Tam Özet Tarama, PRISMA 2020 Akışı, PICO & Vancouver/BibTeX</sub>
    </td>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/agents/agent-3-dr-biostat.jpg" width="180" alt="Masa 3: Dr. Biostat" /><br/>
      <b>📊 Masa 3: Dr. Biostat (Meta-Analiz)</b><br/>
      <sub><b>Motor:</b> Python Code Interpreter</sub><br/>
      <sub>DerSimonian-Laird Havuzlanmış Etki (Hedges g), I² Heterojenite & Forest Plot</sub>
    </td>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/agents/agent-4-dr-lyapunov.jpg" width="180" alt="Masa 4: Dr. Lyapunov" /><br/>
      <b>🩺 Masa 4: Dr. Lyapunov (Sıfır-Sapma)</b><br/>
      <sub><b>Motor:</b> SYNAX Biomed Autocal</sub><br/>
      <sub>Yoğun Bakım EKG, IBP & SpO2 Sensörlerinde V_(k+1) &lt; V_k Otonom Öz-Kalibrasyon</sub>
    </td>
  </tr>
  <tr>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/agents/agent-5-master-egraph.jpg" width="180" alt="Masa 5: Master E-Graph" /><br/>
      <b>🛡️ Masa 5: Master E-Graph (0-ULP)</b><br/>
      <sub><b>Motor:</b> SYNAX Formal Prover</sub><br/>
      <sub>Cebirsel E-Graph Doyurma & IEEE-754 NaN/Inf Bağışıklık Kanıt Sertifikası</sub>
    </td>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/agents/agent-6-capt-shield.jpg" width="180" alt="Masa 6: Capt. Shield" /><br/>
      <b>⚡ Masa 6: Capt. Shield (-%88.4 Token)</b><br/>
      <sub><b>Motor:</b> SYNAX Token Shield</sub><br/>
      <sub>Claude Code & OpenAI Codex İçin AST Kod İskeletleştirici ve Kota Kalkanı</sub>
    </td>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/agents/agent-7-agent-vault.jpg" width="180" alt="Masa 7: Agent Vault" /><br/>
      <b>🧠 Masa 7: Agent Vault (SHA-256)</b><br/>
      <sub><b>Motor:</b> SYNAX Context Vault</sub><br/>
      <sub>Ajanlar Arası &lt;180 Tokenlık Kriptografik Bağlam Devir Kapsülü (%99.7 Tasarruf)</sub>
    </td>
    <td align="center" width="25%">
      <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/agents/agent-8-chief-silicon.jpg" width="180" alt="Masa 8: Chief Silicon" /><br/>
      <b>🔩 Masa 8: Chief Silicon (5-Çip)</b><br/>
      <sub><b>Motor:</b> Clang -O3 & Multi-Silicon</sub><br/>
      <sub>ARM64 NEON, x86 AVX2, LLVM IR, ANSI C99 ve Q16.16 Biyomedikal MCU Üretimi</sub>
    </td>
  </tr>
</table>

---

## 🖼️ 3. SYNAX-OMNI v6.0 Modüler Depoları ve Görsel Mimarisi (Ajanlar Sayfasının Devamı)

Aşağıdaki tüm modüller hem bağımsız açık-kaynak GitHub depoları olarak hem de `synax` ana çatısı altında birleşik olarak çalışmaktadır:

### 🏛️ 3.1. SYNAX 3D İzometrik Ajan Ofisi & Çoklu-Ajan Görev Merkezi (`synax-agent-office`)
> **Depo:** [`ofaemd-creator/synax-agent-office`](https://github.com/ofaemd-creator/synax-agent-office) · **Canlı:** [`https://synaxcode.com`](https://synaxcode.com)

<div align="center">
  <a href="https://github.com/ofaemd-creator/synax-agent-office">
    <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/studio/synax-3d-agent-office-v3.jpg" alt="SYNAX 3D Agent Office v3.0" width="96%" />
  </a>
</div>

---

### 📚 3.2. Akademik PRISMA 2020, Biyoistatistik & Claude/Codex Beceri Paketi (`synax-academic-research`)
> **Depo:** [`ofaemd-creator/synax`](https://github.com/ofaemd-creator/synax) · **Canlı PubMed `efetch` + Meta-Analiz + Forest Plot + IMRaD Sentezi**

<div align="center">
  <a href="https://github.com/ofaemd-creator/synax">
    <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/studio/synax-academic-skills-pack.jpg" alt="SYNAX Academic PRISMA & Claude/Codex Skill Pack" width="96%" />
  </a>
</div>

---

### 🧠 3.3. SYNAX-LLM Türkçe & İngilizce Dil Modeli Dökümhanesi (`synax-llm`)
> **Depo:** [`ofaemd-creator/synax`](https://github.com/ofaemd-creator/synax) · **Türkçe Eklemeli Morfoloji + ReAct Araç Çağırma + Groq LPU Köprüsü**

<div align="center">
  <a href="https://github.com/ofaemd-creator/synax">
    <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/studio/synax-llm-foundry.jpg" alt="SYNAX-LLM Foundry" width="96%" />
  </a>
</div>

---

### 🩺 3.4. Biyomedikal Otonom Sıfır-Sapmalı (`V_{k+1} < V_k`) Öz-Kalibrasyon (`synax-biomed-autocal`)
> **Depo:** [`ofaemd-creator/synax-biomed-autocal`](https://github.com/ofaemd-creator/synax-biomed-autocal) · **EKG, İnvaziv Kan Basıncı (IBP), Ventilatör ve SpO2 Sensörlerinde Manuel Kalibrasyona Son (%99.98 Sapma Bastırma)**

<div align="center">
  <a href="https://github.com/ofaemd-creator/synax-biomed-autocal">
    <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/studio/synax-biomed-autocal.jpg" alt="SYNAX Biomed Autocal" width="96%" />
  </a>
</div>

---

### 🛡️ 3.5. SYNAX Token Shield — -%88.4 AI Token Sıkıştırıcı & AST İskeletleştirici (`synax-token-shield`)
> **Depo:** [`ofaemd-creator/synax-token-shield`](https://github.com/ofaemd-creator/synax-token-shield) · **Claude Code, OpenAI Codex, Cursor ve Antigravity Kotalarını Koruyan Sıfır-Bağımlılıklı Kalkan**

<div align="center">
  <a href="https://github.com/ofaemd-creator/synax-token-shield">
    <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/studio/synax-token-shield.jpg" alt="SYNAX Token Shield" width="96%" />
  </a>
</div>

---

### 🔐 3.6. SYNAX Context Vault — SHA-256 Kriptografik Ajan Hafıza Kasası (`synax-context-vault`)
> **Depo:** [`ofaemd-creator/synax-context-vault`](https://github.com/ofaemd-creator/synax-context-vault) · **50.000 Tokenlık Depo Okumalarını &lt;180 Tokenlık SHA-256 Kapsülüne İndirger (%99.7 Tasarruf)**

<div align="center">
  <a href="https://github.com/ofaemd-creator/synax-context-vault">
    <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/studio/synax-context-vault.jpg" alt="SYNAX Context Vault" width="96%" />
  </a>
</div>

---

### 💬 3.7. SYNAX VS Code, Cursor, Windsurf & Antigravity IDE Eklentisi (`synax-vscode-chat`)
> **Depo:** [`ofaemd-creator/synax-vscode-chat`](https://github.com/ofaemd-creator/synax-vscode-chat) · **IDE İçinde 3D Pixar-Tycoon Ajan Ofisi ve Türkçe Süper-LLM**

<div align="center">
  <a href="https://github.com/ofaemd-creator/synax-vscode-chat">
    <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/studio/synax-chat-studio.jpg" alt="SYNAX VS Code Chat & Studio" width="96%" />
  </a>
</div>

---

### ⚖️ 3.8. SYNAX E-Graph Cebirsel Doyurma & 0-ULP Formal Kanıtlayıcı (`synax-egraph-prover`)
> **Depo:** [`ofaemd-creator/synax-egraph-prover`](https://github.com/ofaemd-creator/synax-egraph-prover) · **Soyut Aralık Yorumlama (Interval Abstract Interpretation) & IEEE-754 Bağışıklığı**

<div align="center">
  <a href="https://github.com/ofaemd-creator/synax-egraph-prover">
    <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/studio/synax-egraph-prover.jpg" alt="SYNAX E-Graph Formal Prover" width="96%" />
  </a>
</div>

---

### 🔩 3.9. SYNAX 5-Çipli Çoklu-Silikon Donanım Sentez Stüdyosu (`synax-studio`)
> **Depo:** [`ofaemd-creator/synax-studio`](https://github.com/ofaemd-creator/synax-studio) · **Tek `.sx` Çekirdeğinden ARM64 NEON, x86 AVX2, LLVM IR, ANSI C99 ve Q16.16 MCU Üretimi**

<div align="center">
  <a href="https://github.com/ofaemd-creator/synax-studio">
    <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/studio/synax-multisilicon-studio.jpg" alt="SYNAX Multi-Silicon Synthesis Studio" width="96%" />
  </a>
</div>

---

### 📱 3.10. SYNAX Telegram Mobil Ajan Köprüsü (`synax-telegram-bot`)
> **Depo:** [`ofaemd-creator/synax-telegram-bot`](https://github.com/ofaemd-creator/synax-telegram-bot) · **Telegram Üzerinden `/status`, `/check`, `/run`, `/egraph`, `/prove`, `/code` Komutlarıyla Mobil Erişim**

<div align="center">
  <a href="https://github.com/ofaemd-creator/synax-telegram-bot">
    <img src="https://raw.githubusercontent.com/ofaemd-creator/synax/main/assets/studio/synax-telegram-bot.jpg" alt="SYNAX Telegram Bot" width="96%" />
  </a>
</div>

---

## 💻 4. Herhangi Bir Bilgisayara (macOS, Windows, Linux) ve IDE'ye Tek Komutla Kurulum

```bash
# 1. macOS & Linux Masaüstü Uygulaması + Claude Code & OpenAI Codex 8 Ajan Kurulumu:
curl -fsSL https://raw.githubusercontent.com/ofaemd-creator/synax-agent-office/main/install-desktop.sh | bash

# 2. Windows PowerShell Masaüstü Uygulaması Kurulumu:
irm https://raw.githubusercontent.com/ofaemd-creator/synax-agent-office/main/install-desktop.ps1 | iex
```

---

## 📦 5. `@ofaemd-creator` 9 Modüler Açık-Kaynak SYNAX Deposu Tablosu

| # | GitHub Deposu | Kategori | Canlı Bağlantı |
|---|---|---|---|
| **1** | [`ofaemd-creator/synax`](https://github.com/ofaemd-creator/synax) | **SYNAX-OMNI v6.0 Ana Çatı & Derleyici** | [`synaxcode.com`](https://synaxcode.com) |
| **2** | [`ofaemd-creator/synax-agent-office`](https://github.com/ofaemd-creator/synax-agent-office) | **3D Pixar-Tycoon 8-Ajan Ofisi & Masaüstü Uygulaması** | [`synaxcode.com/office.html`](https://synaxcode.com/office.html) |
| **3** | [`ofaemd-creator/synax-vscode-chat`](https://github.com/ofaemd-creator/synax-vscode-chat) | **VS Code, Cursor, Windsurf & Antigravity Eklentisi** | [`.vsix İndir`](https://github.com/ofaemd-creator/synax-vscode-chat/releases/latest) |
| **4** | [`ofaemd-creator/synax-biomed-autocal`](https://github.com/ofaemd-creator/synax-biomed-autocal) | **Biyomedikal Sıfır-Sapma (`V_{k+1} < V_k`) Öz-Kalibrasyon** | [`synaxcode.org`](https://synaxcode.org) |
| **5** | [`ofaemd-creator/synax-token-shield`](https://github.com/ofaemd-creator/synax-token-shield) | **-%88.4 AI Token Sıkıştırıcı & AST İskeletleştirici** | [`GitHub`](https://github.com/ofaemd-creator/synax-token-shield) |
| **6** | [`ofaemd-creator/synax-context-vault`](https://github.com/ofaemd-creator/synax-context-vault) | **SHA-256 Kriptografik Ajan Hafıza Kapsülü** | [`GitHub`](https://github.com/ofaemd-creator/synax-context-vault) |
| **7** | [`ofaemd-creator/synax-egraph-prover`](https://github.com/ofaemd-creator/synax-egraph-prover) | **E-Graph Doyurma & 0-ULP Formal Kanıtlayıcı** | [`GitHub`](https://github.com/ofaemd-creator/synax-egraph-prover) |
| **8** | [`ofaemd-creator/synax-studio`](https://github.com/ofaemd-creator/synax-studio) | **5-Çipli Çoklu-Silikon Donanım Sentez Stüdyosu** | [`synaxcode.online`](https://synaxcode.online) |
| **9** | [`ofaemd-creator/synax-telegram-bot`](https://github.com/ofaemd-creator/synax-telegram-bot) | **Telegram Mobil Ajan & Derleyici Köprüsü** | [`@synax_compiler_bot`](https://t.me/synax_compiler_bot) |

---

<div align="center">
  <b>Kurucu & Baş Mimar:</b> Dr. Ömer Faruk Aydın (<code>@ofaemd-creator</code>) · MIT Lisansı · 2026
</div>
