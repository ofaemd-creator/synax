---
name: synax-nano-pqc-mlkem
description: SYNAX house rules for post-quantum hybrid cryptography using NIST FIPS 203 ML-KEM-768 + RFC 7748 X25519 in TLS 1.3 and inter-agent envelopes.
---

# SYNAX PQC ML-KEM House Rules

1. **Always Use Hybrid (`X25519MLKEM768`)**: Never deploy standalone classical ECDH or standalone PQC for production transport or inter-agent key exchange; combine RFC 7748 X25519 with NIST FIPS 203 ML-KEM-768 using a domain-separated SHA3-256 combiner.
2. **Application & Vault Envelopes**: Use `src/synax/pqc_mlkem.py` (`generate_hybrid_keypair`, `seal_agent_envelope`, `open_agent_envelope`) for Context Vault sync and inter-agent payloads. Bind `version`, `sender`, and the full KEM header into AEAD AAD.
3. **Strict Key & Nonce Discipline**: Never reuse AEAD nonces, never log decapsulation keys (`dk`) or X25519 private keys, and never commit key material to git. Always rely on ML-KEM-768 implicit rejection on decapsulation errors instead of leaking oracle errors.
4. **TLS 1.3 Verification**: Verify live endpoints with OpenSSL 3.5+ (`openssl s_client -connect <host>:443 -groups X25519MLKEM768`) rather than legacy LibreSSL, and confirm `Negotiated TLS1.3 group: X25519MLKEM768`.
5. **Test Before Claiming PQC**: Run `python3 -m unittest -v tests/test_pqc_mlkem.py` and verify FIPS 203 sizes (`ek=1184`, `dk=2400`, `ct=1088`, `ss=32`), RFC 7748 vectors, and tamper rejection before reporting completion.
