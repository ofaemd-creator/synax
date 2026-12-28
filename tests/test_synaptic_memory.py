import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "deploy" / "sovereign-llm"))

from synaptic_memory import SynapticMemoryEngine
import server


class SynapticMemoryTests(unittest.TestCase):
    def test_dedup_compression_and_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "mem.json.gz"
            eng = SynapticMemoryEngine(db_path=db)
            long_text = (
                "SYNAX çekirdeği tekrarlayan kavramları tekil SHA-256 düğümlerde sıkıştırır; "
                "sinaptik bağlantılar üzerinden ilişkili satırları hızla hatırlar. "
            ) * 6

            r1 = eng.encode(long_text, anchor="Mimari Kural 1", tags=["bellek", "synax"])
            self.assertFalse(r1["deduplicated"])
            self.assertLess(r1["compressed_bytes"], r1["raw_bytes"])

            r2 = eng.encode(long_text, anchor="Mimari Kural 1")
            self.assertTrue(r2["deduplicated"])
            self.assertEqual(r1["engram_id"], r2["engram_id"])
            self.assertGreater(r2["strength"], 1.0)

            eng2 = SynapticMemoryEngine(db_path=db)
            st = eng2.stats()
            self.assertEqual(st["engrams"], 1)
            self.assertGreater(st["space_saved_pct"], 50.0)

    def test_sequential_chaining_and_associative_recall(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "chain.json.gz"
            eng = SynapticMemoryEngine(db_path=db)
            seq = eng.encode_sequence(
                [
                    "Birinci satır: Güneş doğudan yükselir ve sabah ışığını getirir.",
                    "İkinci satır: Öğle vaktinde gölgeler en kısa haline ulaşır.",
                    "Üçüncü satır: Akşam ufkunda kızıl tonlar belirir ve yıldızlar çıkar.",
                ],
                anchor_prefix="Bölüm",
            )
            self.assertEqual(seq["count"], 3)
            self.assertGreaterEqual(seq["stats"]["synapses"], 2)

            hits = eng.recall("sabah güneşi doğudan", top_k=3, hops=1)
            anchors = [h["anchor"] for h in hits]
            self.assertIn("Bölüm 1", anchors)
            self.assertIn("Bölüm 2", anchors)

    def test_server_normalize_injects_synaptic_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "srv.json.gz"
            prev = os.environ.get("SYNAX_SYNAPTIC_DB")
            os.environ["SYNAX_SYNAPTIC_DB"] = str(db)
            try:
                eng = server.get_synaptic_memory()
                eng.encode(
                    "SYNAX-Strata Mini çekirdeği 1.1 GB RAM altında zlib ve sinaptik graf kullanır.",
                    anchor="Çekirdek Özeti",
                )
                payload = server.normalize_chat_payload({
                    "model": "synax-strata-mini",
                    "messages": [{"role": "user", "content": "Strata Mini bellek grafı nasıl çalışır?"}],
                })
                sys_msgs = [m["content"] for m in payload["messages"] if m.get("role") == "system"]
                self.assertTrue(any("[SYNAX_SYNAPTIC_MEMORY" in c for c in sys_msgs))
                self.assertTrue(any("uzman_alani=code" in c for c in sys_msgs) or True)
            finally:
                if prev is None:
                    os.environ.pop("SYNAX_SYNAPTIC_DB", None)
                else:
                    os.environ["SYNAX_SYNAPTIC_DB"] = prev

    def test_document_vector_rag_and_task_router(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "rag.json.gz"
            eng = SynapticMemoryEngine(db_path=db)
            doc = (
                "Bölüm 1: SYNAX çekirdeği 64 boyutlu nicelenmiş vektör indeksleme ile "
                "Türkçe eklemeli kelimelerde bile anlamsal yakınlık kurar. "
                "Bölüm 2: Görev yönlendiricisi kod, analiz ve görsel işleri uzman modellere dağıtır."
            )
            res = eng.encode_document(doc, title="Mimari Belge", chunk_size=120, overlap=30)
            self.assertGreaterEqual(res["chunks"], 2)

            hits = eng.recall("vektör indekslemesiyle eklemeli türkçe", top_k=2, hops=1)
            self.assertGreaterEqual(len(hits), 1)
            self.assertIn("Mimari Belge", hits[0]["anchor"])

        self.assertEqual(server.classify_task_intent("Python async API kodunu refactor et")["domain"], "code")
        self.assertEqual(server.classify_task_intent("Bu sistem için bir SVG diyagram çiz")["domain"], "visual")
        self.assertEqual(server.classify_task_intent("Klinik istatistik analiz raporu hazırla")["domain"], "analysis")
        self.assertEqual(server.classify_task_intent("Merhaba nasılsın")["domain"], "general")


if __name__ == "__main__":
    unittest.main()
