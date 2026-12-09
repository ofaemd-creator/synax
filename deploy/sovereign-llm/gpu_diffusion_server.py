#!/usr/bin/env python3
"""
SYNAX Core 3.0 — Optional Local GPU Photorealistic Image Server (Flux.1-schnell / SDXL-Turbo)
Run on any NVIDIA CUDA GPU VPS (16GB+ VRAM):
  pip install torch diffusers transformers accelerate pillow
  SYNAX_DIFFUSION_MODEL=stabilityai/sdxl-turbo python3 gpu_diffusion_server.py
Then set in /etc/synax-llm/env:
  SYNAX_DIFFUSION_URL=http://127.0.0.1:8089/generate
"""
import base64
import io
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = os.environ.get("SYNAX_DIFFUSION_HOST", "127.0.0.1")
PORT = int(os.environ.get("SYNAX_DIFFUSION_PORT", "8089"))
MODEL_ID = os.environ.get("SYNAX_DIFFUSION_MODEL", "stabilityai/sdxl-turbo")
_pipe = None


def get_pipeline():
    global _pipe
    if _pipe is None:
        import torch
        from diffusers import AutoPipelineForText2Image
        dtype = torch.float16 if torch.cuda.is_available() else torch.float32
        _pipe = AutoPipelineForText2Image.from_pretrained(MODEL_ID, torch_dtype=dtype)
        _pipe.to("cuda" if torch.cuda.is_available() else "cpu")
    return _pipe


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def _send(self, code, obj):
        raw = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        if self.path == "/healthz":
            self._send(200, {"status": "ok", "model": MODEL_ID})
            return
        self._send(404, {"error": "not found"})

    def do_POST(self):
        if self.path != "/generate":
            self._send(404, {"error": "not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8"))
            prompt = str(body.get("prompt", "futuristic turquoise AI core")).strip()[:500]
            steps = int(body.get("steps", 4))
            pipe = get_pipeline()
            img = pipe(prompt=prompt, num_inference_steps=steps, guidance_scale=0.0).images[0]
            buf = io.BytesIO()
            img.save(buf, format="PNG")
            self._send(200, {"status": "ok", "b64_png": base64.b64encode(buf.getvalue()).decode("ascii")})
        except Exception as e:
            self._send(500, {"error": str(e)})


if __name__ == "__main__":
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    print(f"SYNAX Core 3.0 GPU Diffusion Server listening on http://{HOST}:{PORT} ({MODEL_ID})")
    srv.serve_forever()
