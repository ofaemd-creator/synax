---
name: synax-nano-sovereign-media
description: "SYNAX Linux VPS server runbook ONLY (not for local macOS): documents the CPU-only zero-API fallback media stack (sd-cli SDXS-512, SmolVLM-500M + Tesseract 5.5, Piper TTS, FFmpeg MP4) running on the SYNAX server."
---

# SYNAX Server Runbook: Self-Hosted CPU Media Fallback (Linux VPS Only)

> **Scope:** Applies **only** to the SYNAX Linux x86_64 VPS (`$SYNAX_VPS_HOST` ortam değişkeni) where `/opt/synax-vision/` and `/opt/synax-media/` binaries are installed. Do **not** invoke on local macOS machines.
> **Quality Note:** This is a zero-API, zero-watermark CPU-only fallback stack. For flagship production quality, prefer GPU/high-fidelity image models and higher-grade Turkish TTS voices (e.g., Evren) when available.

1. **Image Fallback (`/v1/images/generate`):** On-demand `sd-cli` + `sdxs-512-tinySDdistilled_Q8_0.gguf` behind a mutex lock -> Lanczos upscale + JPEG (0 MB idle RAM).
2. **Local Vision + OCR (`/v1/ocr`):** `SmolVLM-500M` (`llama-mtmd-cli`) + `Tesseract 5.5 (tur+eng)` with RGB conversion and `2x` autocontrast.
3. **Local Voice Fallback (`/v1/tts`):** `Piper TTS (tr_TR-dfki-medium)` -> FFmpeg MP3.
4. **MP4 Reels Fallback (`/v1/reels/render`):** Local visual + Piper voiceover + FFmpeg H.264 Ken Burns (`libx264 -preset ultrafast -movflags +faststart`).
5. **Chat UI Guard:** Pre-extract large base64 images/MP3/MP4 before `marked.parse()` and avoid truncating media messages in thread sync.
