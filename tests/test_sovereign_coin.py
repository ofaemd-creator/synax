"""Unit tests for SYNAX Sovereign Coin (SYX) post-quantum ledger & mining."""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from synax.sovereign_coin import MICRO_UNIT, SovereignChain, wots_sign, wots_verify


class TestSovereignCoin(unittest.TestCase):
    def test_wots_post_quantum_signature_and_tamper_rejection(self) -> None:
        sec = b"S" * 32
        msg = b"SYX_TX_TEST_PAYLOAD"
        sig = wots_sign(msg, sec, "FOUNDER", 0)
        self.assertTrue(wots_verify(msg, sig))
        self.assertFalse(wots_verify(b"SYX_TX_TAMPERED", sig))

    def test_mine_transfer_audit_and_tamper_detection(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            chain = SovereignChain(ledger_path=Path(td) / "syx.json", sovereign_secret=b"K" * 32)
            chain.difficulty = 2
            ok, _ = chain.audit_chain()
            self.assertTrue(ok)

            # Create PQC-signed transaction from treasury to Dr. Aydin, then mine it
            chain.create_signed_tx("SYNAX_SOVEREIGN_TREASURY", "DR_AYDIN", 12.5)
            blk = chain.mine_block(miner="SYNAX_SOVEREIGN_TREASURY", difficulty=2)
            self.assertEqual(blk["height"], 1)

            ok2, _ = chain.audit_chain()
            self.assertTrue(ok2)

            bal, _, minted = chain.compute_state()
            self.assertEqual(minted, 100 * MICRO_UNIT)
            self.assertEqual(bal["DR_AYDIN"], 12_500_000)
            self.assertEqual(bal["SYNAX_SOVEREIGN_TREASURY"], 87_500_000)

            # Overdraft must fail
            with self.assertRaises(ValueError):
                chain.create_signed_tx("DR_AYDIN", "SOMEONE", 999.0)

            # Past block tampering must fail audit (fail-closed)
            chain.blocks[1]["transactions"][0]["amount_usyx"] = 99_000_000
            ok_tamper, err = chain.audit_chain()
            self.assertFalse(ok_tamper)
            self.assertTrue(len(err) > 0)


if __name__ == "__main__":
    unittest.main()
