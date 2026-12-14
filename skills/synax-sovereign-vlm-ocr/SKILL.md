---
name: synax-sovereign-vlm-ocr
description: Run a 100% local bilingual Vision + OCR pipeline combining SmolVLM-500M (llama-mtmd-cli) for scene/object understanding with Tesseract 5.5 (tur+eng) for verbatim document, lab, and ECG text extraction.
---

# SYNAX Sovereign VLM + OCR — Local Scene Understanding & Bilingual Document Extraction

Combine **SmolVLM-500M-Instruct (`Q8_0`, 521 MB)** with **Tesseract 5.5 (`tur+eng`)** on a CPU-only server so your AI agent both *sees* photographs/medical images and *reads* verbatim text with zero external vision API costs.

## Verified Production Benchmarks

| Stage | Engine | Latency | Output |
| --- | --- | --- | --- |
| **Scene & Object Vision** | `SmolVLM-500M-Instruct-Q8_0` (`llama-mtmd-cli`) | **~6–7 s** | Natural scene/object/color description |
| **Verbatim OCR** | `Tesseract 5.5` (`-l tur+eng --psm 6` + 2× autocontrast) | **~0.8 s** | Exact Turkish & English numbers, units, labels |
| **End-to-End Streaming** | VLM + OCR → Reasoning LLM | **~8.3 s** | Grounded multimodal clinical/technical answer |

## Installation

```bash
apt-get update && apt-get install -y tesseract-ocr tesseract-ocr-tur tesseract-ocr-eng
mkdir -p /opt/synax-vision/vlm /opt/synax-vision/llama
curl -sL "https://huggingface.co/ggml-org/SmolVLM-500M-Instruct-GGUF/resolve/main/SmolVLM-500M-Instruct-Q8_0.gguf" -o /opt/synax-vision/vlm/SmolVLM-500M-Instruct-Q8_0.gguf
curl -sL "https://huggingface.co/ggml-org/SmolVLM-500M-Instruct-GGUF/resolve/main/mmproj-SmolVLM-500M-Instruct-Q8_0.gguf" -o /opt/synax-vision/vlm/mmproj-SmolVLM-500M-Instruct-Q8_0.gguf
```

## Key Implementation Rules
1. Always convert incoming PNG/WebP uploads to `RGB` before saving temporary JPEGs (`im.convert("RGB").save(...)`) to avoid `RGBA → JPEG` errors.
2. Upscale low-resolution screenshots (`width < 1000`) by `2×` with `ImageOps.autocontrast` prior to Tesseract OCR for accurate decimal/unit extraction (e.g. `6.4 mmol/L`).
3. Guard `llama-mtmd-cli` with a mutex lock and `timeout=25s`, and clean up temporary files in `finally:`.
