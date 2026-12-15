"""
SYNAX Post-Quantum Hybrid Communication Module (NIST FIPS 203 ML-KEM-768 + RFC 7748 X25519).

Zero-dependency, pure-Python implementation of:
  1. NIST FIPS 203 ML-KEM-768 (k=3, n=256, q=3329, eta1=2, eta2=2, du=10, dv=4)
     - Exact FIPS 203 sizes: ek=1184 B, dk=2400 B, ct=1088 B, ss=32 B
     - Implicit rejection on tampered ciphertexts via J(z || c)
  2. RFC 7748 X25519 Elliptic-Curve Diffie-Hellman (Curve25519 Montgomery ladder)
  3. Hybrid X25519 + ML-KEM-768 Key Encapsulation (domain-separated SHA3-256 combiner)
  4. Authenticated Encryption for SYNAX Context Vault & inter-agent envelopes
     - Uses AES-256-GCM when `cryptography` is installed, or stdlib SHAKE256-CTR + HMAC-SHA256 (EtM).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

# ---------------------------------------------------------------------------
# 1. NIST FIPS 203 ML-KEM-768 Constants & NTT Arithmetic (Z_3329[X]/(X^256+1))
# ---------------------------------------------------------------------------
Q = 3329
N = 256
K = 3
ETA1 = 2
ETA2 = 2
DU = 10
DV = 4
ZETA_ROOT = 17
INV_128_MOD_Q = 3303  # 128^-1 mod 3329


def _bit_rev7(x: int) -> int:
    r = 0
    for _ in range(7):
        r = (r << 1) | (x & 1)
        x >>= 1
    return r


ZETAS = [pow(ZETA_ROOT, _bit_rev7(i), Q) for i in range(128)]
ZETAS_BASEMUL = [pow(ZETA_ROOT, 2 * _bit_rev7(i) + 1, Q) for i in range(128)]


def _poly_add(a: List[int], b: List[int]) -> List[int]:
    return [(x + y) % Q for x, y in zip(a, b)]


def _poly_sub(a: List[int], b: List[int]) -> List[int]:
    return [(x - y) % Q for x, y in zip(a, b)]


def _ntt(f: List[int]) -> List[int]:
    a = list(f)
    k = 1
    length = 128
    while length >= 2:
        for start in range(0, N, 2 * length):
            zeta = ZETAS[k]
            k += 1
            for j in range(start, start + length):
                t = (zeta * a[j + length]) % Q
                a[j + length] = (a[j] - t) % Q
                a[j] = (a[j] + t) % Q
        length >>= 1
    return a


def _inv_ntt(f: List[int]) -> List[int]:
    a = list(f)
    k = 127
    length = 2
    while length <= 128:
        for start in range(0, N, 2 * length):
            zeta = ZETAS[k]
            k -= 1
            for j in range(start, start + length):
                t = a[j]
                a[j] = (t + a[j + length]) % Q
                a[j + length] = (zeta * (a[j + length] - t)) % Q
        length <<= 1
    return [(x * INV_128_MOD_Q) % Q for x in a]


def _multiply_ntts(a: List[int], b: List[int]) -> List[int]:
    c = [0] * N
    for i in range(128):
        a0, a1 = a[2 * i], a[2 * i + 1]
        b0, b1 = b[2 * i], b[2 * i + 1]
        gamma = ZETAS_BASEMUL[i]
        c[2 * i] = (a0 * b0 + a1 * b1 * gamma) % Q
        c[2 * i + 1] = (a0 * b1 + a1 * b0) % Q
    return c


def _compress(x: int, d: int) -> int:
    return (((x << d) + (Q // 2)) // Q) & ((1 << d) - 1)


def _decompress(y: int, d: int) -> int:
    return ((y * Q) + (1 << (d - 1))) >> d


def _byte_encode(f: List[int], d: int) -> bytes:
    mask = (1 << d) - 1
    bits = 0
    nbits = 0
    out = bytearray()
    for coeff in f:
        bits |= (coeff & mask) << nbits
        nbits += d
        while nbits >= 8:
            out.append(bits & 0xFF)
            bits >>= 8
            nbits -= 8
    if nbits:
        out.append(bits & 0xFF)
    return bytes(out)


def _byte_decode(data: bytes, d: int) -> List[int]:
    mod = Q if d == 12 else (1 << d)
    mask = (1 << d) - 1
    bits = 0
    nbits = 0
    idx = 0
    out: List[int] = []
    for _ in range(N):
        while nbits < d:
            bits |= data[idx] << nbits
            idx += 1
            nbits += 8
        out.append((bits & mask) % mod)
        bits >>= d
        nbits -= d
    return out


def _sample_ntt(seed34: bytes) -> List[int]:
    # XOF = SHAKE128(rho || j || i)
    stream = hashlib.shake_128(seed34).digest(840)
    a: List[int] = []
    pos = 0
    while len(a) < N:
        if pos + 3 > len(stream):
            stream = hashlib.shake_128(seed34).digest(len(stream) + 512)
        b0, b1, b2 = stream[pos], stream[pos + 1], stream[pos + 2]
        pos += 3
        d1 = b0 | ((b1 & 0x0F) << 8)
        d2 = (b1 >> 4) | (b2 << 4)
        if d1 < Q:
            a.append(d1)
        if d2 < Q and len(a) < N:
            a.append(d2)
    return a


def _sample_poly_cbd(buf: bytes, eta: int) -> List[int]:
    bits = int.from_bytes(buf, "little")
    f = [0] * N
    mask = (1 << eta) - 1
    for i in range(N):
        x = (bits & mask).bit_count()
        bits >>= eta
        y = (bits & mask).bit_count()
        bits >>= eta
        f[i] = (x - y) % Q
    return f


def _prf(sigma: bytes, nonce: int, eta: int) -> bytes:
    return hashlib.shake_256(sigma + bytes([nonce])).digest(64 * eta)


def _h(data: bytes) -> bytes:
    return hashlib.sha3_256(data).digest()


def _g(data: bytes) -> Tuple[bytes, bytes]:
    d = hashlib.sha3_512(data).digest()
    return d[:32], d[32:]


def _j(data: bytes) -> bytes:
    return hashlib.shake_256(data).digest(32)


def _kpke_keygen(d_seed: bytes) -> Tuple[bytes, bytes]:
    rho, sigma = _g(d_seed + bytes([K]))
    a_hat = [[_sample_ntt(rho + bytes([j, i])) for j in range(K)] for i in range(K)]
    nonce = 0
    s: List[List[int]] = []
    for _ in range(K):
        s.append(_sample_poly_cbd(_prf(sigma, nonce, ETA1), ETA1))
        nonce += 1
    e: List[List[int]] = []
    for _ in range(K):
        e.append(_sample_poly_cbd(_prf(sigma, nonce, ETA1), ETA1))
        nonce += 1
    s_hat = [_ntt(p) for p in s]
    e_hat = [_ntt(p) for p in e]
    t_hat: List[List[int]] = []
    for i in range(K):
        acc = [0] * N
        for j in range(K):
            acc = _poly_add(acc, _multiply_ntts(a_hat[i][j], s_hat[j]))
        t_hat.append(_poly_add(acc, e_hat[i]))
    ek_pke = b"".join(_byte_encode(p, 12) for p in t_hat) + rho
    dk_pke = b"".join(_byte_encode(p, 12) for p in s_hat)
    return ek_pke, dk_pke


def _kpke_encrypt(ek_pke: bytes, msg32: bytes, rand32: bytes) -> bytes:
    t_hat = [_byte_decode(ek_pke[384 * i:384 * (i + 1)], 12) for i in range(K)]
    rho = ek_pke[384 * K:384 * K + 32]
    a_hat_t = [[_sample_ntt(rho + bytes([i, j])) for j in range(K)] for i in range(K)]
    nonce = 0
    y: List[List[int]] = []
    for _ in range(K):
        y.append(_sample_poly_cbd(_prf(rand32, nonce, ETA1), ETA1))
        nonce += 1
    e1: List[List[int]] = []
    for _ in range(K):
        e1.append(_sample_poly_cbd(_prf(rand32, nonce, ETA2), ETA2))
        nonce += 1
    e2 = _sample_poly_cbd(_prf(rand32, nonce, ETA2), ETA2)
    y_hat = [_ntt(p) for p in y]
    u: List[List[int]] = []
    for i in range(K):
        acc = [0] * N
        for j in range(K):
            acc = _poly_add(acc, _multiply_ntts(a_hat_t[i][j], y_hat[j]))
        u.append(_poly_add(_inv_ntt(acc), e1[i]))
    mu = [_decompress(b, 1) for b in _byte_decode(msg32, 1)]
    v_hat = [0] * N
    for j in range(K):
        v_hat = _poly_add(v_hat, _multiply_ntts(t_hat[j], y_hat[j]))
    v = _poly_add(_poly_add(_inv_ntt(v_hat), e2), mu)
    c1 = b"".join(_byte_encode([_compress(c, DU) for c in poly], DU) for poly in u)
    c2 = _byte_encode([_compress(c, DV) for c in v], DV)
    return c1 + c2


def _kpke_decrypt(dk_pke: bytes, ct: bytes) -> bytes:
    c1_len = 32 * DU * K
    c1, c2 = ct[:c1_len], ct[c1_len:]
    u = [[_decompress(c, DU) for c in _byte_decode(c1[32 * DU * i:32 * DU * (i + 1)], DU)] for i in range(K)]
    v = [_decompress(c, DV) for c in _byte_decode(c2, DV)]
    s_hat = [_byte_decode(dk_pke[384 * i:384 * (i + 1)], 12) for i in range(K)]
    acc = [0] * N
    for j in range(K):
        acc = _poly_add(acc, _multiply_ntts(s_hat[j], _ntt(u[j])))
    w = _poly_sub(v, _inv_ntt(acc))
    return _byte_encode([_compress(c, 1) for c in w], 1)


def mlkem768_keygen(seed: bytes | None = None) -> Tuple[bytes, bytes]:
    """FIPS 203 ML-KEM-768 KeyGen -> (ek: 1184 bytes, dk: 2400 bytes)."""
    if seed is not None:
        if len(seed) != 64:
            raise ValueError("ML-KEM-768 deterministic seed must be 64 bytes (d || z)")
        d, z = seed[:32], seed[32:]
    else:
        d, z = os.urandom(32), os.urandom(32)
    ek_pke, dk_pke = _kpke_keygen(d)
    dk = dk_pke + ek_pke + _h(ek_pke) + z
    return ek_pke, dk


def mlkem768_encaps(ek: bytes, m: bytes | None = None) -> Tuple[bytes, bytes]:
    """FIPS 203 ML-KEM-768 Encaps -> (ciphertext: 1088 bytes, shared_secret: 32 bytes)."""
    if len(ek) != 384 * K + 32:
        raise ValueError(f"Invalid ML-KEM-768 encapsulation key length: {len(ek)}")
    msg = m if m is not None else os.urandom(32)
    if len(msg) != 32:
        raise ValueError("Encapsulation randomness must be 32 bytes")
    k_bar, r = _g(msg + _h(ek))
    ct = _kpke_encrypt(ek, msg, r)
    return ct, k_bar


def mlkem768_decaps(dk: bytes, ct: bytes) -> bytes:
    """FIPS 203 ML-KEM-768 Decaps with implicit rejection -> shared_secret: 32 bytes."""
    if len(dk) != 768 * K + 96 or len(ct) != 32 * (DU * K + DV):
        raise ValueError("Invalid ML-KEM-768 decapsulation key or ciphertext length")
    dk_pke = dk[:384 * K]
    ek_pke = dk[384 * K:768 * K + 32]
    h_ek = dk[768 * K + 32:768 * K + 64]
    z = dk[768 * K + 64:768 * K + 96]
    m_prime = _kpke_decrypt(dk_pke, ct)
    k_prime, r_prime = _g(m_prime + h_ek)
    k_bar = _j(z + ct)
    c_prime = _kpke_encrypt(ek_pke, m_prime, r_prime)
    return k_prime if hmac.compare_digest(ct, c_prime) else k_bar


# ---------------------------------------------------------------------------
# 2. RFC 7748 X25519 (Curve25519 Montgomery Ladder, Zero External Deps)
# ---------------------------------------------------------------------------
_P25519 = (1 << 255) - 19
_A24 = 121665
_X25519_BASEPOINT = bytes([9]) + bytes(31)


def _x25519_clamp(sk: bytes) -> int:
    b = bytearray(sk)
    b[0] &= 248
    b[31] &= 127
    b[31] |= 64
    return int.from_bytes(b, "little")


def x25519_scalarmult(sk: bytes, pk: bytes) -> bytes:
    """Compute RFC 7748 X25519(sk, pk) -> 32-byte shared secret."""
    if len(sk) != 32 or len(pk) != 32:
        raise ValueError("X25519 keys must be 32 bytes")
    k = _x25519_clamp(sk)
    u = int.from_bytes(pk, "little") & ((1 << 255) - 1)
    x_1 = u
    x_2, z_2 = 1, 0
    x_3, z_3 = u, 1
    swap = 0
    p = _P25519
    for t in range(254, -1, -1):
        k_t = (k >> t) & 1
        swap ^= k_t
        if swap:
            x_2, x_3 = x_3, x_2
            z_2, z_3 = z_3, z_2
        swap = k_t
        A = (x_2 + z_2) % p
        AA = (A * A) % p
        B = (x_2 - z_2) % p
        BB = (B * B) % p
        E = (AA - BB) % p
        C = (x_3 + z_3) % p
        D = (x_3 - z_3) % p
        DA = (D * A) % p
        CB = (C * B) % p
        x_3 = pow((DA + CB) % p, 2, p)
        z_3 = (x_1 * pow((DA - CB) % p, 2, p)) % p
        x_2 = (AA * BB) % p
        z_2 = (E * (AA + _A24 * E)) % p
    if swap:
        x_2, x_3 = x_3, x_2
        z_2, z_3 = z_3, z_2
    res = (x_2 * pow(z_2, p - 2, p)) % p
    return res.to_bytes(32, "little")


def x25519_keygen(seed: bytes | None = None) -> Tuple[bytes, bytes]:
    """Generate RFC 7748 X25519 (public_key: 32 B, private_key: 32 B)."""
    sk = seed if seed is not None else os.urandom(32)
    if len(sk) != 32:
        raise ValueError("X25519 private key must be 32 bytes")
    pk = x25519_scalarmult(sk, _X25519_BASEPOINT)
    return pk, sk


# ---------------------------------------------------------------------------
# 3. Hybrid X25519 + ML-KEM-768 Combiner & SYNAX Authenticated Envelopes
# ---------------------------------------------------------------------------
_HYBRID_DOMAIN = b"SYNAX-HYBRID-X25519-MLKEM768-v1"


@dataclass(frozen=True)
class HybridKeyPair:
    mlkem_ek: bytes
    mlkem_dk: bytes
    x25519_pk: bytes
    x25519_sk: bytes

    def public_bundle(self) -> Dict[str, str]:
        return {
            "scheme": "X25519MLKEM768",
            "mlkem768_ek_b64": base64.b64encode(self.mlkem_ek).decode("ascii"),
            "x25519_pk_b64": base64.b64encode(self.x25519_pk).decode("ascii"),
        }


def generate_hybrid_keypair() -> HybridKeyPair:
    ek, dk = mlkem768_keygen()
    x_pk, x_sk = x25519_keygen()
    return HybridKeyPair(mlkem_ek=ek, mlkem_dk=dk, x25519_pk=x_pk, x25519_sk=x_sk)


def _combine_hybrid_secret(ss_mlkem: bytes, ss_x25519: bytes, ct_mlkem: bytes, eph_x25519_pk: bytes, recip_x25519_pk: bytes) -> bytes:
    return hashlib.sha3_256(
        _HYBRID_DOMAIN + ss_mlkem + ss_x25519 + ct_mlkem + eph_x25519_pk + recip_x25519_pk
    ).digest()


def hybrid_encapsulate(recipient_public: Dict[str, str]) -> Tuple[Dict[str, str], bytes]:
    """Hybrid X25519 + ML-KEM-768 encapsulation -> (kem_header, 32-byte symmetric key)."""
    ek = base64.b64decode(recipient_public["mlkem768_ek_b64"])
    recip_x_pk = base64.b64decode(recipient_public["x25519_pk_b64"])
    ct_mlkem, ss_mlkem = mlkem768_encaps(ek)
    eph_x_pk, eph_x_sk = x25519_keygen()
    ss_x25519 = x25519_scalarmult(eph_x_sk, recip_x_pk)
    key = _combine_hybrid_secret(ss_mlkem, ss_x25519, ct_mlkem, eph_x_pk, recip_x_pk)
    header = {
        "scheme": "X25519MLKEM768",
        "mlkem768_ct_b64": base64.b64encode(ct_mlkem).decode("ascii"),
        "x25519_eph_pk_b64": base64.b64encode(eph_x_pk).decode("ascii"),
    }
    return header, key


def hybrid_decapsulate(keypair: HybridKeyPair, header: Dict[str, str]) -> bytes:
    """Hybrid X25519 + ML-KEM-768 decapsulation -> 32-byte symmetric key."""
    ct_mlkem = base64.b64decode(header["mlkem768_ct_b64"])
    eph_x_pk = base64.b64decode(header["x25519_eph_pk_b64"])
    ss_mlkem = mlkem768_decaps(keypair.mlkem_dk, ct_mlkem)
    ss_x25519 = x25519_scalarmult(keypair.x25519_sk, eph_x_pk)
    return _combine_hybrid_secret(ss_mlkem, ss_x25519, ct_mlkem, eph_x_pk, keypair.x25519_pk)


def _aead_encrypt(key32: bytes, plaintext: bytes, aad: bytes) -> Tuple[str, bytes, bytes, bytes]:
    nonce = os.urandom(12)
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # type: ignore

        ct_and_tag = AESGCM(key32).encrypt(nonce, plaintext, aad)
        return "AES-256-GCM", nonce, ct_and_tag[:-16], ct_and_tag[-16:]
    except Exception:
        enc_key = hashlib.sha3_256(b"SYNAX-ENC" + key32).digest()
        mac_key = hashlib.sha3_256(b"SYNAX-MAC" + key32).digest()
        keystream = hashlib.shake_256(enc_key + nonce).digest(len(plaintext))
        ct = bytes(a ^ b for a, b in zip(plaintext, keystream))
        tag = hmac.new(mac_key, aad + nonce + ct, hashlib.sha256).digest()
        return "SHAKE256-CTR-HMAC-SHA256", nonce, ct, tag


def _aead_decrypt(alg: str, key32: bytes, nonce: bytes, ct: bytes, tag: bytes, aad: bytes) -> bytes:
    if alg == "AES-256-GCM":
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # type: ignore

        return AESGCM(key32).decrypt(nonce, ct + tag, aad)
    if alg == "SHAKE256-CTR-HMAC-SHA256":
        enc_key = hashlib.sha3_256(b"SYNAX-ENC" + key32).digest()
        mac_key = hashlib.sha3_256(b"SYNAX-MAC" + key32).digest()
        expected = hmac.new(mac_key, aad + nonce + ct, hashlib.sha256).digest()
        if not hmac.compare_digest(tag, expected):
            raise ValueError("Authentication tag verification failed (tampered envelope)")
        keystream = hashlib.shake_256(enc_key + nonce).digest(len(ct))
        return bytes(a ^ b for a, b in zip(ct, keystream))
    raise ValueError(f"Unsupported AEAD algorithm: {alg}")


def seal_agent_envelope(payload: Dict[str, Any] | str, recipient_public: Dict[str, str], sender_id: str = "synax-agent") -> Dict[str, Any]:
    """Seal a JSON/string message with X25519+ML-KEM-768 hybrid KEM + AEAD."""
    raw = payload.encode("utf-8") if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    kem_hdr, sym_key = hybrid_encapsulate(recipient_public)
    aad = json.dumps({"v": "SYNAX-PQC-v1", "sender": sender_id, **kem_hdr}, sort_keys=True).encode("utf-8")
    alg, nonce, ct, tag = _aead_encrypt(sym_key, raw, aad)
    return {
        "version": "SYNAX-PQC-v1",
        "sender": sender_id,
        "kem": kem_hdr,
        "aead": alg,
        "nonce_b64": base64.b64encode(nonce).decode("ascii"),
        "ciphertext_b64": base64.b64encode(ct).decode("ascii"),
        "tag_b64": base64.b64encode(tag).decode("ascii"),
    }


def open_agent_envelope(envelope: Dict[str, Any], recipient_keypair: HybridKeyPair) -> bytes:
    """Open and authenticate a SYNAX-PQC-v1 envelope; raises ValueError on tamper."""
    if envelope.get("version") != "SYNAX-PQC-v1":
        raise ValueError("Unsupported envelope version")
    kem_hdr = envelope["kem"]
    sym_key = hybrid_decapsulate(recipient_keypair, kem_hdr)
    aad = json.dumps({"v": "SYNAX-PQC-v1", "sender": envelope.get("sender", ""), **kem_hdr}, sort_keys=True).encode("utf-8")
    nonce = base64.b64decode(envelope["nonce_b64"])
    ct = base64.b64decode(envelope["ciphertext_b64"])
    tag = base64.b64decode(envelope["tag_b64"])
    return _aead_decrypt(str(envelope["aead"]), sym_key, nonce, ct, tag, aad)
