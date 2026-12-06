#!/usr/bin/env python3
"""
SYNAX Sovereign Core LLM Gateway (`deploy/sovereign-llm/server.py`)
===================================================================
Production OpenAI-compatible gateway that exposes your self-hosted Ollama or
vLLM engine to `synaxcode.com` / `chat.synaxcode.com` (`api.php` Tier-0) and
external clients over HTTPS with Bearer token auth, rate limiting, and health
monitoring.
"""

from __future__ import annotations

import hmac
import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.request
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Deque, Dict, List, Tuple

HOST = os.environ.get("SYNAX_LLM_HOST", "127.0.0.1")
PORT = int(os.environ.get("SYNAX_LLM_PORT", "8088"))
API_KEY = os.environ.get("SYNAX_LLM_API_KEY", "").strip()
ENGINE = os.environ.get("SYNAX_LLM_ENGINE", "ollama").strip().lower()  # ollama | vllm
BACKEND_URL = os.environ.get(
    "SYNAX_LLM_BACKEND_URL",
    "http://127.0.0.1:11434/v1/chat/completions"
    if ENGINE == "ollama"
    else "http://127.0.0.1:8000/v1/chat/completions",
).strip()
DEFAULT_MODEL = os.environ.get("SYNAX_LLM_MODEL", "synax-core").strip()
RATE_LIMIT_PER_MIN = int(os.environ.get("SYNAX_LLM_RPM", "30"))
BACKEND_TIMEOUT_SEC = int(os.environ.get("SYNAX_LLM_TIMEOUT", "120"))
MAX_BODY_BYTES = int(os.environ.get("SYNAX_LLM_MAX_BODY", str(512 * 1024)))

_rate_buckets: Dict[str, Deque[float]] = defaultdict(deque)
_rate_lock = threading.Lock()
_stats_lock = threading.Lock()
_started_at = time.time()
_latencies_ms: Deque[float] = deque(maxlen=200)
_stats: Dict[str, Any] = {
    "requests_total": 0,
    "requests_ok": 0,
    "requests_err": 0,
    "stream_requests": 0,
    "active_inflight": 0,
}


def generate_request_id() -> str:
    return f"req_{secrets.token_hex(8)}"


def _record_latency(ms: float) -> None:
    with _stats_lock:
        _latencies_ms.append(ms)


def _latency_summary() -> Dict[str, float]:
    with _stats_lock:
        vals = sorted(_latencies_ms)
    if not vals:
        return {"avg_ms": 0.0, "p50_ms": 0.0, "p95_ms": 0.0}
    n = len(vals)
    return {
        "avg_ms": round(sum(vals) / n, 1),
        "p50_ms": round(vals[int(n * 0.50)], 1),
        "p95_ms": round(vals[min(n - 1, int(n * 0.95))], 1),
    }


def verify_bearer_token(auth_header: str, expected_key: str) -> bool:
    """Constant-time Bearer token verification. Fails closed if key is configured."""
    if not expected_key:
        return False
    if not auth_header or not auth_header.startswith("Bearer "):
        return False
    provided = auth_header[7:].strip()
    if not provided:
        return False
    return hmac.compare_digest(provided, expected_key)


def check_rate_limit(client_ip: str, now: float | None = None, limit: int = RATE_LIMIT_PER_MIN) -> bool:
    """Thread-safe sliding-window 60-second per-IP rate limiter."""
    t = time.time() if now is None else now
    with _rate_lock:
        bucket = _rate_buckets[client_ip]
        cutoff = t - 60.0
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= limit:
            return False
        bucket.append(t)
        return True


def normalize_chat_payload(body: Dict[str, Any], default_model: str = DEFAULT_MODEL) -> Dict[str, Any]:
    """Sanitize and normalize OpenAI-compatible chat/completions payload."""
    messages = body.get("messages")
    if not isinstance(messages, list) or not messages:
        raise ValueError("`messages` must be a non-empty list.")
    clean_msgs: List[Dict[str, str]] = []
    for m in messages[-32:]:
        if not isinstance(m, dict):
            continue
        role = str(m.get("role", "")).strip()
        content = str(m.get("content", "")).strip()
        if role in ("system", "user", "assistant") and content:
            # Keep system prompt compact because synax-core Modelfile already bakes SYNAX identity
            if role == "system" and len(content) > 450:
                content = content[:450]
            clean_msgs.append({"role": role, "content": content[:24000]})
    if not clean_msgs:
        raise ValueError("No valid messages provided.")

    temp_raw = body.get("temperature", 0.5)
    try:
        temp = max(0.0, min(1.2, float(temp_raw)))
    except (TypeError, ValueError):
        temp = 0.5

    max_tok_raw = body.get("max_tokens", 4096)
    try:
        max_tokens = max(64, min(8192, int(max_tok_raw)))
    except (TypeError, ValueError):
        max_tokens = 4096

    req_model = str(body.get("model", "")).strip()
    model = default_model if (not req_model or req_model.startswith("synax")) else req_model

    return {
        "model": model,
        "messages": clean_msgs,
        "temperature": temp,
        "max_tokens": max_tokens,
        "stream": bool(body.get("stream", False)),
    }


def forward_to_backend(payload: Dict[str, Any], backend_url: str | None = None, timeout: int | None = None) -> Tuple[int, Dict[str, Any]]:
    """Forward normalized payload to local Ollama or vLLM OpenAI-compatible server."""
    target_url = BACKEND_URL if backend_url is None else backend_url
    req_timeout = BACKEND_TIMEOUT_SEC if timeout is None else timeout
    raw = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        target_url,
        data=raw,
        headers={"Content-Type": "application/json", "User-Agent": "SYNAX-Sovereign-Gateway/1.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=req_timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            return resp.status, data
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        return e.code, {"error": {"message": f"Backend HTTP {e.code}: {err_body[:300]}"}}
    except Exception as e:
        return 503, {"error": {"message": f"Sovereign LLM backend unreachable: {e}"}}


class SynaxGatewayHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def _send_json(self, status: int, obj: Dict[str, Any], req_id: str | None = None, extra_headers: Dict[str, str] | None = None) -> None:
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        rid = req_id or generate_request_id()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Request-Id", rid)
        self.send_header("X-Synax-Gateway", "sovereign-2.0")
        if extra_headers:
            for k, v in extra_headers.items():
                self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _send_text(self, status: int, text: str, content_type: str = "text/plain; version=0.0.4; charset=utf-8") -> None:
        body = text.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _proxy_sse_stream(self, payload: Dict[str, Any], req_id: str) -> bool:
        """True end-to-end SSE streaming proxy to local Ollama/vLLM backend."""
        raw = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            BACKEND_URL,
            data=raw,
            headers={"Content-Type": "application/json", "User-Agent": "SYNAX-Sovereign-Gateway/2.0"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=BACKEND_TIMEOUT_SEC) as resp:
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache, no-store")
                self.send_header("Connection", "close")
                self.send_header("X-Accel-Buffering", "no")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.send_header("X-Request-Id", req_id)
                self.send_header("X-Synax-Gateway", "sovereign-2.0")
                self.end_headers()
                while True:
                    line = resp.readline()
                    if not line:
                        break
                    self.wfile.write(line)
                    self.wfile.flush()
                return True
        except Exception as e:
            self._send_json(503, {"error": {"message": f"Sovereign stream error: {e}"}}, req_id=req_id)
            return False

    def _client_ip(self) -> str:
        fwd = self.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        return fwd or (self.client_address[0] if self.client_address else "unknown")

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0]
        if path in ("/healthz", "/health"):
            with _stats_lock:
                st = dict(_stats)
            self._send_json(200, {
                "status": "ok",
                "gateway": "sovereign-2.0",
                "engine": ENGINE,
                "model": DEFAULT_MODEL,
                "streaming": True,
                "uptime_sec": int(time.time() - _started_at),
                "auth_configured": bool(API_KEY),
                "stats": st,
                "latency": _latency_summary(),
            })
            return
        if path == "/metrics":
            if not verify_bearer_token(self.headers.get("Authorization", ""), API_KEY):
                self._send_json(401, {"error": {"message": "Unauthorized"}})
                return
            with _stats_lock:
                st = dict(_stats)
            lat = _latency_summary()
            prom = (
                "# TYPE synax_requests_total counter\n"
                f"synax_requests_total {st['requests_total']}\n"
                "# TYPE synax_requests_ok_total counter\n"
                f"synax_requests_ok_total {st['requests_ok']}\n"
                "# TYPE synax_requests_err_total counter\n"
                f"synax_requests_err_total {st['requests_err']}\n"
                "# TYPE synax_stream_requests_total counter\n"
                f"synax_stream_requests_total {st['stream_requests']}\n"
                "# TYPE synax_active_inflight gauge\n"
                f"synax_active_inflight {st['active_inflight']}\n"
                "# TYPE synax_latency_p50_ms gauge\n"
                f"synax_latency_p50_ms {lat['p50_ms']}\n"
                "# TYPE synax_latency_p95_ms gauge\n"
                f"synax_latency_p95_ms {lat['p95_ms']}\n"
                "# TYPE synax_uptime_seconds gauge\n"
                f"synax_uptime_seconds {int(time.time() - _started_at)}\n"
            )
            self._send_text(200, prom)
            return
        if path == "/v1/models":
            if not verify_bearer_token(self.headers.get("Authorization", ""), API_KEY):
                self._send_json(401, {"error": {"message": "Unauthorized"}})
                return
            self._send_json(200, {
                "object": "list",
                "data": [{
                    "id": DEFAULT_MODEL,
                    "object": "model",
                    "owned_by": "synax-sovereign",
                }],
            })
            return
        self._send_json(404, {"error": {"message": "Not found"}})

    def do_POST(self) -> None:
        req_id = generate_request_id()
        path = self.path.split("?", 1)[0]
        if path != "/v1/chat/completions":
            self._send_json(404, {"error": {"message": "Not found"}}, req_id=req_id)
            return

        if not verify_bearer_token(self.headers.get("Authorization", ""), API_KEY):
            self._send_json(401, {"error": {"message": "Invalid or missing Bearer token"}}, req_id=req_id)
            return

        if not check_rate_limit(self._client_ip()):
            self._send_json(429, {"error": {"message": "Rate limit exceeded"}}, req_id=req_id, extra_headers={"Retry-After": "60"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": {"message": "Invalid Content-Length"}}, req_id=req_id)
            return
        if length <= 0 or length > MAX_BODY_BYTES:
            self._send_json(413, {"error": {"message": "Payload too large or empty"}}, req_id=req_id)
            return

        try:
            raw_body = self.rfile.read(length)
            body = json.loads(raw_body.decode("utf-8"))
            normalized = normalize_chat_payload(body)
        except Exception as e:
            self._send_json(400, {"error": {"message": str(e)}}, req_id=req_id)
            return

        t0 = time.time()
        with _stats_lock:
            _stats["requests_total"] += 1
            _stats["active_inflight"] += 1
            if normalized.get("stream"):
                _stats["stream_requests"] += 1
        try:
            if normalized.get("stream"):
                ok = self._proxy_sse_stream(normalized, req_id)
                with _stats_lock:
                    if ok:
                        _stats["requests_ok"] += 1
                    else:
                        _stats["requests_err"] += 1
                _record_latency((time.time() - t0) * 1000.0)
                return

            code, result = forward_to_backend(normalized)
            with _stats_lock:
                if code == 200:
                    _stats["requests_ok"] += 1
                else:
                    _stats["requests_err"] += 1
            _record_latency((time.time() - t0) * 1000.0)
            self._send_json(code, result, req_id=req_id)
        finally:
            with _stats_lock:
                _stats["active_inflight"] = max(0, _stats["active_inflight"] - 1)


def main() -> None:
    if not API_KEY:
        raise SystemExit("ERROR: Set SYNAX_LLM_API_KEY before starting the Sovereign Gateway.")
    srv = ThreadingHTTPServer((HOST, PORT), SynaxGatewayHandler)
    print(f"SYNAX Sovereign LLM Gateway listening on http://{HOST}:{PORT} (engine={ENGINE}, model={DEFAULT_MODEL})")
    srv.serve_forever()


if __name__ == "__main__":
    main()
