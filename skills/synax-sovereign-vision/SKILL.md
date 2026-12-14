---
name: synax-sovereign-vision
description: Deploy and operate a 100% self-hosted, CPU-only AVX-512 local Diffusion image generation engine (SDXS-512 Q8_0 via stable-diffusion.cpp) with 0 MB idle RAM, zero external APIs, zero rate limits, and zero third-party watermarks.
---

# SYNAX Sovereign Vision — 100% Self-Hosted CPU Diffusion (`0 MB Idle RAM`)

Generate real `1024×1024` photographic images on a standard **2 vCPU / 8 GB RAM** Linux VPS without a GPU, without third-party API keys, without daily quotas, and without external watermarks.

## Verified Production Benchmarks (`AMD EPYC 9354P Zen4 AVX-512`)

| Metric | Measured Production Result |
| --- | --- |
| **Model** | `sdxs-512-tinySDdistilled_Q8_0.gguf` (`652 MB`) |
| **Runtime** | `stable-diffusion.cpp` (`sd-cli` + `libggml-cpu-zen4.so`) |
| **Generation Time** | **15–19 s** (1-step distilled + 2× Lanczos upscale + UnsharpMask) |
| **Output** | `1024×1024 RGB JPEG` (~170–240 KB, zero external watermark) |
| **Idle RAM Footprint** | **0 MB** (on-demand process with concurrency lock) |

## Quick Setup (Ubuntu / Debian x86_64)

```bash
mkdir -p /opt/synax-vision && cd /opt/synax-vision
curl -sL "https://github.com/leejet/stable-diffusion.cpp/releases/latest/download/sd-master-bb5af6a-bin-Linux-Ubuntu-24.04-x86_64.zip" -o sd.zip
unzip -o sd.zip && rm -f sd.zip && chmod +x sd-cli
curl -sL "https://huggingface.co/concedo/sdxs-512-tinySDdistilled-GGUF/resolve/main/sdxs-512-tinySDdistilled_Q8_0.gguf" -o sdxs-512-tinySDdistilled_Q8_0.gguf
```

## On-Demand Generation Command

```bash
LD_LIBRARY_PATH=/opt/synax-vision /opt/synax-vision/sd-cli \
  -m /opt/synax-vision/sdxs-512-tinySDdistilled_Q8_0.gguf \
  -p "photorealistic golden hour sunset over Istanbul Bosphorus, ultra sharp, studio photography" \
  --steps 1 --cfg-scale 1.0 -W 512 -H 512 -s 42 -t 2 -o out.png
```

## Production Guardrails
1. **Concurrency Lock:** Always wrap `sd-cli` inside a mutex (`threading.Lock()`) on 8 GB RAM servers so two parallel requests never swap-thrash.
2. **Post-Processing:** Upscale `512×512 → 1024×1024` via `Image.Resampling.LANCZOS` + `ImageFilter.UnsharpMask(radius=1.2, percent=115, threshold=2)` and encode JPEG (`quality=93`) for universal Safari/iOS/Chrome compatibility.
3. **Art-Director Prompting:** Translate non-English user prompts into crisp English photography prompts before invoking `sd-cli`.
4. **Never strip `data:image/` with `crossorigin="anonymous"`** in web UIs — Safari/WebKit rejects CORS attributes on `data:` URIs.
