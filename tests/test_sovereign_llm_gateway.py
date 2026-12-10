import importlib.util
import json
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SERVER_PATH = ROOT / "deploy" / "sovereign-llm" / "server.py"
TRAIN_PATH = ROOT / "deploy" / "sovereign-llm" / "train_lora.py"

spec = importlib.util.spec_from_file_location("synax_sovereign_server", SERVER_PATH)
gw = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gw)

tspec = importlib.util.spec_from_file_location("synax_train_lora", TRAIN_PATH)
trainer = importlib.util.module_from_spec(tspec)
tspec.loader.exec_module(trainer)


class _MockBackend(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        return

    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length).decode("utf-8"))
        resp = {
            "id": "chatcmpl-test",
            "object": "chat.completion",
            "model": body["model"],
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": "SYNAX-Core OK: " + body["messages"][-1]["content"]},
                "finish_reason": "stop",
            }],
        }
        raw = json.dumps(resp).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class TestSovereignLLMGateway(unittest.TestCase):
    def test_verify_bearer_token(self):
        self.assertFalse(gw.verify_bearer_token("Bearer abc", ""))
        self.assertFalse(gw.verify_bearer_token("", "secret"))
        self.assertFalse(gw.verify_bearer_token("Basic secret", "secret"))
        self.assertFalse(gw.verify_bearer_token("Bearer wrong", "secret"))
        self.assertTrue(gw.verify_bearer_token("Bearer secret", "secret"))

    def test_rate_limiter(self):
        gw._rate_buckets.clear()
        self.assertTrue(gw.check_rate_limit("1.2.3.4", now=100.0, limit=2))
        self.assertTrue(gw.check_rate_limit("1.2.3.4", now=101.0, limit=2))
        self.assertFalse(gw.check_rate_limit("1.2.3.4", now=102.0, limit=2))
        self.assertTrue(gw.check_rate_limit("1.2.3.4", now=161.0, limit=2))

    def test_normalize_chat_payload(self):
        norm = gw.normalize_chat_payload(
            {
                "model": "synax-omni-ultra",
                "messages": [{"role": "user", "content": "Merhaba"}],
                "temperature": 9.9,
                "max_tokens": 999999,
            },
            default_model="synax-core",
        )
        self.assertEqual(norm["model"], "synax-core")
        self.assertEqual(norm["temperature"], 1.2)
        self.assertEqual(norm["max_tokens"], 8192)
        self.assertEqual(norm["stream"], False)
        with self.assertRaises(ValueError):
            gw.normalize_chat_payload({"messages": []})

    def test_live_http_gateway_and_auth(self):
        backend = ThreadingHTTPServer(("127.0.0.1", 0), _MockBackend)
        b_port = backend.server_address[1]
        t_back = threading.Thread(target=backend.serve_forever, daemon=True)
        t_back.start()

        gateway = ThreadingHTTPServer(("127.0.0.1", 0), gw.SynaxGatewayHandler)
        g_port = gateway.server_address[1]
        t_gw = threading.Thread(target=gateway.serve_forever, daemon=True)
        t_gw.start()

        try:
            with mock.patch.object(gw, "API_KEY", "test-key-123"), mock.patch.object(
                gw, "BACKEND_URL", f"http://127.0.0.1:{b_port}/v1/chat/completions"
            ):
                # 1. /healthz
                with urllib.request.urlopen(f"http://127.0.0.1:{g_port}/healthz", timeout=5) as r:
                    self.assertEqual(r.status, 200)
                    h = json.loads(r.read().decode())
                    self.assertEqual(h["status"], "ok")

                # 2. /v1/chat/completions rejected without auth
                req_no_auth = urllib.request.Request(
                    f"http://127.0.0.1:{g_port}/v1/chat/completions",
                    data=json.dumps({"messages": [{"role": "user", "content": "Hi"}]}).encode(),
                    headers={"Content-Type": "application/json"},
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(req_no_auth, timeout=5)
                self.assertEqual(ctx.exception.code, 401)

                # 3. /v1/chat/completions succeeds with valid Bearer token
                req_ok = urllib.request.Request(
                    f"http://127.0.0.1:{g_port}/v1/chat/completions",
                    data=json.dumps({"model": "synax-core", "messages": [{"role": "user", "content": "Test"}]}).encode(),
                    headers={"Content-Type": "application/json", "Authorization": "Bearer test-key-123"},
                )
                with urllib.request.urlopen(req_ok, timeout=5) as r:
                    self.assertEqual(r.status, 200)
                    d = json.loads(r.read().decode())
                    self.assertEqual(d["choices"][0]["message"]["content"], "SYNAX-Core OK: Test")
        finally:
            gateway.shutdown()
            gateway.server_close()
            backend.shutdown()
            backend.server_close()

    def test_train_lora_corpus_loader(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "corpus.jsonl"
            p.write_text(
                json.dumps({"prompt": "Soru 1", "completion": "Yanıt 1"}) + "\n"
                + json.dumps({"prompt": "", "completion": "Boş"}) + "\n",
                encoding="utf-8",
            )
            recs = trainer.load_corpus_records(p)
            self.assertEqual(len(recs), 1)
            self.assertEqual(recs[0]["prompt"], "Soru 1")

    def test_zero_error_math_verifier(self):
        self.assertEqual(gw.verify_math_in_prompt("Hesapla: 3*47 - 29 + 13"), "3*47 - 29 + 13 = 125")
        self.assertIsNone(gw.verify_math_in_prompt("Merhaba, bugün hava nasıl?"))
        # Must reject unsafe/non-math expressions
        self.assertIsNone(gw.verify_math_in_prompt("__import__('os').system('id')"))

    def test_multimodal_payload_normalization(self):
        norm = gw.normalize_chat_payload(
            {
                "model": "synax-core",
                "messages": [{
                    "role": "user",
                    "content": [
                        {"type": "text", "text": "Bu görseli analiz et"},
                        {"type": "image_url", "image_url": {"url": "data:image/png;base64,iVBORw0KGgo="}},
                    ],
                }],
            },
            default_model="synax-core",
        )
        self.assertIsInstance(norm["messages"][-1]["content"], list)
        self.assertEqual(len(norm["messages"][-1]["content"]), 2)
        self.assertEqual(norm["messages"][-1]["content"][1]["type"], "image_url")

    def test_calibration_memory_and_svg_generator(self):
        with tempfile.TemporaryDirectory() as td:
            cal_file = Path(td) / "calibration.jsonl"
            with mock.patch.object(gw, "CALIBRATION_FILE", cal_file):
                saved = gw.save_calibration_entry("SYNAX Core", "140+ dil destekler")
                self.assertEqual(saved["topic"], "SYNAX Core")
                hints = gw.load_calibrated_hints("SYNAX Core kaç dil destekler?")
                self.assertTrue(any("140+ dil destekler" in h for h in hints) or "140+ dil destekler" in str(hints))

        svg = gw.generate_sovereign_svg("SYNAX Core 2.0", "Sovereign Engine")
        self.assertTrue(svg.startswith("<svg"))
        self.assertIn("</svg>", svg)
        self.assertIn("SYNAX Core 2.0", svg)

    def test_zero_error_balthazard_calculator(self):
        # 40% + 20% -> 40 + 20*(1 - 0.40) = 52.00%
        res = gw.verify_balthazard_in_prompt("Balthazard formülü ile %40 ve %20 engellilik oranını birleştir")
        self.assertIsNotNone(res)
        self.assertIn("%52.00", res)
        # Mevzuat No: 31275 Madde 10/4: age 65+ adds 10% via Balthazard -> 52 + 10*(1 - 0.52) = 56.80% (~%57)
        res_65 = gw.verify_balthazard_in_prompt("68 yaşında trafik kazası geçiren hastada %40 ve %20 engellilik oranı Balthazard hesabı")
        self.assertIsNotNone(res_65)
        self.assertIn("%52.00", res_65)
        self.assertIn("%56.80", res_65)
        self.assertIn("31275", res_65)
        self.assertIsNone(gw.verify_balthazard_in_prompt("Bugün hava güzel"))

    def test_mevzuat_and_sut_rag_retrieval(self):
        # 1. Mevzuat 31275 Ek-2 lookup
        hits_31275 = gw.search_mevzuat_index("31275 trafik kazası 65 yaş Balthazard Ek-4")
        self.assertTrue(len(hits_31275) >= 1)
        self.assertTrue(any("31275" in h for h in hits_31275))
        # 2. SUT 17229 lookup
        hits_sut = gw.search_mevzuat_index("SUT Sağlık Uygulama Tebliği trafik kazası acil yoğun bakım ilave ücret")
        self.assertTrue(len(hits_sut) >= 1)
        self.assertTrue(any("17229" in h for h in hits_sut))
        # 3. 2008 İş Kazası 12511 A-E Cetvelleri lookup
        hits_12511 = gw.search_mevzuat_index("iş kazası 12511 D cetveli meslekte kazanma gücü kaybı")
        self.assertTrue(len(hits_12511) >= 1)
        self.assertTrue(any("12511" in h for h in hits_12511))
        # 4. Non-medicolegal query returns empty
        self.assertEqual(gw.search_mevzuat_index("Bugün İstanbul'da hava nasıl?"), [])

    def test_923_beceri_paketi_skill_router(self):
        # Verify all 923 skills load and route accurately across diverse domains
        rows = gw._load_skills_index()
        self.assertGreaterEqual(len(rows), 900)
        hits_med = gw.search_synax_skills("clinical-decision-support biyobelirteç klinik karar destek")
        self.assertTrue(any("clinical-decision-support" in h for h in hits_med))
        hits_anim = gw.search_synax_skills("gsap-react ile React bileşeninde animasyon cleanup")
        self.assertTrue(any("gsap-react" in h for h in hits_anim))
        hits_3d = gw.search_synax_skills("blender-director 3D sahne ışıklandırma ve kamera")
        self.assertTrue(any("blender-director" in h for h in hits_3d))


if __name__ == "__main__":
    unittest.main()
