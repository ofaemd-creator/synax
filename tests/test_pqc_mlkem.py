"""Unit tests for SYNAX Post-Quantum Hybrid Communication (NIST FIPS 203 ML-KEM-768 + RFC 7748 X25519)."""

import base64
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

from synax.pqc_mlkem import (
    generate_hybrid_keypair,
    hybrid_decapsulate,
    hybrid_encapsulate,
    mlkem768_decaps,
    mlkem768_encaps,
    mlkem768_keygen,
    open_agent_envelope,
    seal_agent_envelope,
    x25519_keygen,
    x25519_scalarmult,
)


class TestMLKEM768(unittest.TestCase):
    def test_fips203_key_and_ciphertext_sizes_and_roundtrip(self) -> None:
        for i in range(3):
            seed = bytes([(i * 37 + b) & 0xFF for b in range(64)])
            ek, dk = mlkem768_keygen(seed=seed)
            self.assertEqual(len(ek), 1184, "ML-KEM-768 ek must be 1184 bytes (FIPS 203)")
            self.assertEqual(len(dk), 2400, "ML-KEM-768 dk must be 2400 bytes (FIPS 203)")

            msg = bytes([(i * 19 + b) & 0xFF for b in range(32)])
            ct, ss_enc = mlkem768_encaps(ek, m=msg)
            self.assertEqual(len(ct), 1088, "ML-KEM-768 ct must be 1088 bytes (FIPS 203)")
            self.assertEqual(len(ss_enc), 32, "ML-KEM-768 shared secret must be 32 bytes")

            ss_dec = mlkem768_decaps(dk, ct)
            self.assertEqual(ss_dec, ss_enc, f"ML-KEM-768 roundtrip mismatch on seed {i}")

    def test_mlkem768_implicit_rejection_on_tamper(self) -> None:
        ek, dk = mlkem768_keygen()
        ct, ss_good = mlkem768_encaps(ek)
        tampered = bytearray(ct)
        tampered[42] ^= 0x01
        ss_bad = mlkem768_decaps(dk, bytes(tampered))
        self.assertEqual(len(ss_bad), 32)
        self.assertNotEqual(ss_bad, ss_good, "Tampered ciphertext must trigger implicit rejection")

    def test_mlkem768_invalid_lengths_raise(self) -> None:
        with self.assertRaises(ValueError):
            mlkem768_keygen(seed=b"short")
        with self.assertRaises(ValueError):
            mlkem768_encaps(b"short")
        with self.assertRaises(ValueError):
            mlkem768_decaps(b"short", b"short")


class TestRFC7748X25519(unittest.TestCase):
    def test_rfc7748_section_6_1_official_vector(self) -> None:
        # Official RFC 7748 Section 6.1 Diffie-Hellman test vector
        alice_priv = bytes.fromhex(
            "77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a"
        )
        alice_pub_expected = bytes.fromhex(
            "8520f0098930a754748b7ddcb43ef75a0dbf3a0d26381af4eba4a98eaa9b4e6a"
        )
        bob_priv = bytes.fromhex(
            "5dab087e624a8a4b79e17f8b83800ee66f3bb1292618b6fd1c2f8b27ff88e0eb"
        )
        bob_pub_expected = bytes.fromhex(
            "de9edb7d7b7dc1b4d35b61c2ece435373f8343c85b78674dadfc7e146f882b4f"
        )
        shared_expected = bytes.fromhex(
            "4a5d9d5ba4ce2de1728e3bf480350f25e07e21c947d19e3376f09b3c1e161742"
        )

        alice_pub, _ = x25519_keygen(seed=alice_priv)
        bob_pub, _ = x25519_keygen(seed=bob_priv)
        self.assertEqual(alice_pub, alice_pub_expected)
        self.assertEqual(bob_pub, bob_pub_expected)
        self.assertEqual(x25519_scalarmult(alice_priv, bob_pub), shared_expected)
        self.assertEqual(x25519_scalarmult(bob_priv, alice_pub), shared_expected)


class TestHybridEnvelope(unittest.TestCase):
    def test_hybrid_kem_roundtrip_and_tamper(self) -> None:
        kp = generate_hybrid_keypair()
        pub = kp.public_bundle()
        self.assertEqual(pub["scheme"], "X25519MLKEM768")

        header, key_sender = hybrid_encapsulate(pub)
        key_recipient = hybrid_decapsulate(kp, header)
        self.assertEqual(len(key_sender), 32)
        self.assertEqual(key_sender, key_recipient)

        # Tamper with ML-KEM ciphertext
        bad_hdr = dict(header)
        ct_raw = bytearray(base64.b64decode(header["mlkem768_ct_b64"]))
        ct_raw[0] ^= 0xFF
        bad_hdr["mlkem768_ct_b64"] = base64.b64encode(bytes(ct_raw)).decode("ascii")
        self.assertNotEqual(hybrid_decapsulate(kp, bad_hdr), key_sender)

    def test_agent_envelope_roundtrip_and_tamper_detection(self) -> None:
        kp = generate_hybrid_keypair()
        payload = {
            "task": "SYNAX Context Vault Senkronizasyonu",
            "patient_note": "Örnek klinik veri — Türkçe UTF-8 ğüşiöç",
            "priority": 1,
        }
        env = seal_agent_envelope(payload, kp.public_bundle(), sender_id="synax-core")
        self.assertEqual(env["version"], "SYNAX-PQC-v1")
        self.assertEqual(env["kem"]["scheme"], "X25519MLKEM768")

        opened = open_agent_envelope(env, kp)
        self.assertEqual(json.loads(opened.decode("utf-8")), payload)

        # Tamper with ciphertext
        tampered_ct = dict(env)
        raw_ct = bytearray(base64.b64decode(env["ciphertext_b64"]))
        raw_ct[0] ^= 0x01
        tampered_ct["ciphertext_b64"] = base64.b64encode(bytes(raw_ct)).decode("ascii")
        with self.assertRaises(Exception):
            open_agent_envelope(tampered_ct, kp)

        # Tamper with AAD (sender field)
        tampered_aad = dict(env)
        tampered_aad["sender"] = "impostor-agent"
        with self.assertRaises(Exception):
            open_agent_envelope(tampered_aad, kp)


if __name__ == "__main__":
    unittest.main()
