# 🧩 SYNAX Open-Source Agent Skill Packs (65+ Production Skills)

> **Compatible with:** Claude Code · OpenAI Codex · Google Antigravity · Cursor · Windsurf · SYNAX Agent Office

## ⚡ SYNAX-NANO: 10 Lightweight Engineering House Rules (`~11 KB` Total)
Complements your existing executable plugins and MCP servers with concise SYNAX security, planning, TDD, UI, and citation checklists:
```bash
curl -fsSL https://raw.githubusercontent.com/ofaemd-creator/synax/main/scripts/install_synax_nano.sh | bash
```
See the full guide in [**`SYNAX_NANO_VS_25_PLUGINS.md`**](./SYNAX_NANO_VS_25_PLUGINS.md).

## 🚀 Featured Sovereign AI & Multimodal Skill Packs

| Skill Pack | What It Does | Key Proof / Benchmark |
| --- | --- | --- |
| [**`synax-sovereign-vision`**](./synax-sovereign-vision/SKILL.md) | 100% self-hosted CPU-only AVX-512 Diffusion (`sd-cli` + `SDXS-512 Q8_0`), `0 MB` idle RAM, zero external APIs/watermarks | `1024×1024 JPEG` in **15–19 s** on 2 vCPU |
| [**`synax-sovereign-vlm-ocr`**](./synax-sovereign-vlm-ocr/SKILL.md) | Local **SmolVLM-500M** scene vision + **Tesseract 5.5 (`tur+eng`)** verbatim OCR pipeline | Full scene + text analysis in **8.3 s** |
| [**`synax-sovereign-voice-reels`**](./synax-sovereign-voice-reels/SKILL.md) | Local **Piper Turkish TTS** (`11×` real-time MP3) + **FFmpeg H.264** Ken Burns `.mp4` Reels studio | MP3 in **1.35 s** · `9:16` MP4 Reels in **17.5 s** |
| [**`synax-social-studio`**](./synax-social-studio/SKILL.md) | Self-hosted Metricool + ManyChat alternative (6-platform OAuth, Auto-Pilot cards, Comment-to-DM, SmartLinks) | **42/42** automated tests passing |
| [**`synax-os-unified-bar`**](./synax-os-unified-bar/SKILL.md) | Zero-CSS-leak Shadow-DOM macOS-style OS menu bar across multi-domain web apps | Active across **11 live pages** |

## 🧬 Biomedical, Academic Q1 & Compiler Skill Packs

- **Academic & Clinical Research:** `academic-publication-pipeline`, `academic-literature-discovery`, `academic-integrity-audit`, `academic-language-editing`, `academic-revision-response`, `academic-journal-selection`, `citation-management`, `literature-review`, `bayesian-meta-regression`, `clinical-trial-power-simulator`, `diagnostic-roc-delong-audit`, `equator-consort-ai-extension`, `survival-kaplan-meier-cox`, `propensity-score-causal-matching`, `network-meta-analysis-grade`
- **Biomedical Engineering & Hardware:** `synax-biomed-autocal`, `icu-waveform-kalman-denoiser`, `synax-compiler`, `multisilicon-simd-autotuner`
- **AI Engineering & Cost Reduction:** `synax-token-shield` (`-88.4%` tokens), `synax-context-vault` (`-99.7%` handoff tokens), `synax-agent-office`, `synax-vscode-chat`

## ⚡ 1-Line Install (Claude Code / Antigravity / Cursor)

```bash
git clone https://github.com/ofaemd-creator/synax.git /tmp/synax-skills && cp -r /tmp/synax-skills/skills/* ~/.claude/skills/
```
