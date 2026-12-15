---
name: synax-nano-sovereign-media
description: "Ultra-compact replacement for HyperFrames + Collage + paid image/TTS/video APIs: 100% self-hosted CPU Diffusion (1024x1024 zero watermark), SmolVLM+OCR, Piper TTS (11x real-time MP3), and FFmpeg H.264 MP4 Reels with 0 MB idle RAM."
---

# SYNAX-NANO Sovereign Media (Replaces HyperFrames + Collage + Paid Media APIs)

Run a complete multimodal media studio on a standard 2 vCPU / 8 GB RAM server with **0 external APIs, 0 rate limits, 0 third-party watermarks, and 0 MB idle RAM**:

1. **Image Generation (`sd-cli` + `SDXS-512 Q8_0`, ~15–19s):** Spawn on demand behind a mutex lock -> 2x Lanczos upscale to `1024x1024` + UnsharpMask -> JPEG.
2. **Vision + OCR (`SmolVLM-500M` + `Tesseract 5.5`, ~8s):** Combine local scene/object vision with verbatim bilingual OCR (`2x` autocontrast grayscale).
3. **Natural TTS (`Piper TTS`, 11x real-time, ~1.3s):** Local ONNX voice -> FFmpeg MP3 (`audio/mpeg`).
4. **H.264 MP4 Reels (`FFmpeg`, ~17s):** Cover-crop generated visual to `9:16` (`720x1280`) or `16:9` (`1280x720`) + lower-third caption + Piper voiceover + `zoompan` Ken Burns -> `-c:v libx264 -preset ultrafast -movflags +faststart`.
5. **Web UI Rule:** Pre-extract large base64 images/MP3/MP4 before `marked.parse()` and never truncate media messages in cloud/localStorage sync.
