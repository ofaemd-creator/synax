#!/usr/bin/env python3
"""
SYNAX Sovereign Coin (`SYX`) — Post-Quantum Sovereign Ledger & Mining Protocol
===============================================================================
(`src/synax/sovereign_coin.py`)

Security architecture (defense against classical & future quantum attacks):
  1. Hash-chain & PoW: SHA3-256 (quantum-resistant preimage/collision bound).
  2. Signatures: Winternitz One-Time Signatures (WOTS+ over SHA3-256) — relies
     only on cryptographic hash security, avoiding ECDSA/RSA quantum breaks.
     Each WOTS+ keypair is strictly one-time use (bound to account `nonce`).
  3. Sovereign-Only Audit & Minting: Only blocks passing deterministic integer
     conservation (`sum(balances) == total_minted <= MAX_SUPPLY`), monotonic
     nonces, Merkle root verification, PoW difficulty, and Sovereign Node
     HMAC-SHA3-512 seal are accepted (fail-closed).

Note: No software protocol can be mathematically guaranteed "100% unhackable"
against compromised host OS, leaked secrets, or implementation bugs; keep the
sovereign node secret and WOTS+ seeds isolated in `.synax/` with `0600` perms.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import secrets
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

MICRO_UNIT = 1_000_000          # 1 SYX = 1,000,000 uSYX (exact integer math)
MAX_SUPPLY_SYX = 21_000_000
MAX_SUPPLY_USYX = MAX_SUPPLY_SYX * MICRO_UNIT
INITIAL_REWARD_USYX = 50 * MICRO_UNIT
HALVING_INTERVAL = 210_000
WOTS_W = 16                     # 4-bit Winternitz chunks
WOTS_N = 32                     # 256-bit SHA3-256 digest
WOTS_L1 = 64                    # 256 / 4
WOTS_L2 = 3                     # checksum digits
WOTS_LEN = WOTS_L1 + WOTS_L2    # 67 chains


def sha3_256(data: bytes) -> bytes:
    return hashlib.sha3_256(data).digest()


def sha3_256_hex(data: bytes) -> str:
    return hashlib.sha3_256(data).hexdigest()


# ---------------------------------------------------------------------------
# Post-Quantum Winternitz One-Time Signature (WOTS+ over SHA3-256)
# ---------------------------------------------------------------------------
def _wots_chain(val: bytes, steps: int, pub_seed: bytes, chain_idx: int, start_step: int = 0) -> bytes:
    cur = val
    for s in range(start_step, start_step + steps):
        cur = sha3_256(pub_seed + chain_idx.to_bytes(2, "big") + s.to_bytes(1, "big") + cur)
    return cur


def _wots_base_w_and_checksum(msg_digest: bytes) -> List[int]:
    if len(msg_digest) != WOTS_N:
        raise ValueError("Digest must be 32 bytes (SHA3-256).")
    digits: List[int] = []
    for b in msg_digest:
        digits.append((b >> 4) & 0xF)
        digits.append(b & 0xF)
    csum = sum((WOTS_W - 1) - d for d in digits)
    c_digits = [
        (csum >> 8) & 0xF,
        (csum >> 4) & 0xF,
        csum & 0xF,
    ]
    return digits + c_digits


def wots_derive_keypair(master_secret: bytes, account: str, nonce: int) -> Tuple[str, str, List[bytes]]:
    """Derives deterministic one-time WOTS+ keypair for `(account, nonce)`."""
    sk_seed = sha3_256(b"SYX_WOTS_SK|" + master_secret + b"|" + account.encode("utf-8") + b"|" + nonce.to_bytes(8, "big"))
    pub_seed = sha3_256(b"SYX_WOTS_PUB|" + account.encode("utf-8") + b"|" + nonce.to_bytes(8, "big"))
    sk_chains = [sha3_256(sk_seed + i.to_bytes(2, "big")) for i in range(WOTS_LEN)]
    pk_chains = [_wots_chain(sk_chains[i], WOTS_W - 1, pub_seed, i) for i in range(WOTS_LEN)]
    pk_root = sha3_256_hex(pub_seed + b"".join(pk_chains))
    return pk_root, pub_seed.hex(), sk_chains


def wots_sign(msg_bytes: bytes, master_secret: bytes, account: str, nonce: int) -> Dict[str, Any]:
    pk_root, pub_seed_hex, sk_chains = wots_derive_keypair(master_secret, account, nonce)
    pub_seed = bytes.fromhex(pub_seed_hex)
    digits = _wots_base_w_and_checksum(sha3_256(msg_bytes))
    sig_chains = [_wots_chain(sk_chains[i], digits[i], pub_seed, i).hex() for i in range(WOTS_LEN)]
    return {
        "scheme": "WOTS+-SHA3-256",
        "pk_root": pk_root,
        "pub_seed": pub_seed_hex,
        "sig": sig_chains,
    }


def wots_verify(msg_bytes: bytes, sig_obj: Dict[str, Any]) -> bool:
    try:
        if sig_obj.get("scheme") != "WOTS+-SHA3-256":
            return False
        pub_seed = bytes.fromhex(str(sig_obj["pub_seed"]))
        pk_root_expected = str(sig_obj["pk_root"])
        sig_list = sig_obj["sig"]
        if len(pub_seed) != 32 or len(sig_list) != WOTS_LEN:
            return False
        digits = _wots_base_w_and_checksum(sha3_256(msg_bytes))
        pk_reconstructed: List[bytes] = []
        for i in range(WOTS_LEN):
            part = bytes.fromhex(str(sig_list[i]))
            if len(part) != 32:
                return False
            rem = (WOTS_W - 1) - digits[i]
            pk_reconstructed.append(_wots_chain(part, rem, pub_seed, i, start_step=digits[i]))
        pk_root_actual = sha3_256_hex(pub_seed + b"".join(pk_reconstructed))
        return hmac.compare_digest(pk_root_actual, pk_root_expected)
    except Exception:
        return False


# ---------------------------------------------------------------------------
# Ledger Data Structures & Merkle Root
# ---------------------------------------------------------------------------
@dataclass
class Transaction:
    sender: str
    recipient: str
    amount_usyx: int
    nonce: int
    timestamp: int
    signature: Dict[str, Any] = field(default_factory=dict)

    def canonical_payload(self) -> bytes:
        obj = {
            "sender": self.sender,
            "recipient": self.recipient,
            "amount_usyx": int(self.amount_usyx),
            "nonce": int(self.nonce),
            "timestamp": int(self.timestamp),
        }
        return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode("utf-8")

    def tx_hash(self) -> str:
        return sha3_256_hex(self.canonical_payload() + b"|" + str(self.signature.get("pk_root", "")).encode("utf-8"))


def compute_merkle_root(hashes: List[str]) -> str:
    if not hashes:
        return sha3_256_hex(b"SYX_EMPTY_MERKLE")
    level = list(hashes)
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        next_level: List[str] = []
        for i in range(0, len(level), 2):
            next_level.append(sha3_256_hex((level[i] + "|" + level[i + 1]).encode("utf-8")))
        level = next_level
    return level[0]


@dataclass
class Block:
    height: int
    prev_hash: str
    timestamp: int
    miner: str
    reward_usyx: int
    difficulty: int
    nonce: int
    merkle_root: str
    transactions: List[Dict[str, Any]]
    block_hash: str = ""
    sovereign_seal: str = ""

    def header_bytes(self) -> bytes:
        hdr = {
            "height": self.height,
            "prev_hash": self.prev_hash,
            "timestamp": self.timestamp,
            "miner": self.miner,
            "reward_usyx": self.reward_usyx,
            "difficulty": self.difficulty,
            "nonce": self.nonce,
            "merkle_root": self.merkle_root,
        }
        return json.dumps(hdr, sort_keys=True, separators=(",", ":")).encode("utf-8")


class SovereignChain:
    """Self-auditing, post-quantum sovereign ledger for SYX."""

    def __init__(self, ledger_path: Optional[Path] = None, sovereign_secret: Optional[bytes] = None) -> None:
        self.ledger_path = ledger_path or (Path.home() / ".synax" / "syx_ledger.json")
        self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
        self.sovereign_secret = sovereign_secret or self._load_or_create_secret()
        self.difficulty = 3
        self.blocks: List[Dict[str, Any]] = []
        self.mempool: List[Dict[str, Any]] = []
        if self.ledger_path.exists():
            self.load()
        else:
            self._create_genesis()
            self.save()

    def _load_or_create_secret(self) -> bytes:
        sec_path = self.ledger_path.parent / ".syx_sovereign_key"
        if sec_path.exists():
            return bytes.fromhex(sec_path.read_text(encoding="utf-8").strip())
        raw = secrets.token_bytes(32)
        sec_path.write_text(raw.hex(), encoding="utf-8")
        try:
            os.chmod(sec_path, 0o600)
        except OSError:
            pass
        return raw

    def _seal_block(self, block_hash: str) -> str:
        return hmac.new(self.sovereign_secret, b"SYX_SEAL|" + block_hash.encode("utf-8"), hashlib.sha3_512).hexdigest()

    def _verify_seal(self, block_hash: str, seal: str) -> bool:
        expected = self._seal_block(block_hash)
        return hmac.compare_digest(expected, str(seal))

    def block_reward_usyx(self, height: int) -> int:
        halvings = height // HALVING_INTERVAL
        if halvings >= 32:
            return 0
        return INITIAL_REWARD_USYX >> halvings

    def _create_genesis(self) -> None:
        merkle = compute_merkle_root([])
        b = Block(
            height=0,
            prev_hash="0" * 64,
            timestamp=int(time.time()),
            miner="SYNAX_SOVEREIGN_TREASURY",
            reward_usyx=INITIAL_REWARD_USYX,
            difficulty=1,
            nonce=0,
            merkle_root=merkle,
            transactions=[],
        )
        while True:
            h = sha3_256_hex(b.header_bytes())
            if h.startswith("0" * b.difficulty):
                b.block_hash = h
                b.sovereign_seal = self._seal_block(h)
                break
            b.nonce += 1
        self.blocks = [asdict(b)]

    def save(self) -> None:
        self.ledger_path.write_text(
            json.dumps({"difficulty": self.difficulty, "blocks": self.blocks, "mempool": self.mempool}, indent=2),
            encoding="utf-8",
        )

    def load(self) -> None:
        data = json.loads(self.ledger_path.read_text(encoding="utf-8"))
        self.difficulty = int(data.get("difficulty", 3))
        self.blocks = list(data.get("blocks", []))
        self.mempool = list(data.get("mempool", []))

    def compute_state(self) -> Tuple[Dict[str, int], Dict[str, int], int]:
        """Replays every block to compute exact integer balances, nonces, and minted supply."""
        balances: Dict[str, int] = {}
        nonces: Dict[str, int] = {}
        total_minted = 0
        for blk in self.blocks:
            miner = str(blk["miner"])
            reward = int(blk["reward_usyx"])
            balances[miner] = balances.get(miner, 0) + reward
            total_minted += reward
            for tx in blk.get("transactions", []):
                sender = str(tx["sender"])
                recipient = str(tx["recipient"])
                amt = int(tx["amount_usyx"])
                nonce = int(tx["nonce"])
                balances[sender] = balances.get(sender, 0) - amt
                balances[recipient] = balances.get(recipient, 0) + amt
                nonces[sender] = max(nonces.get(sender, -1), nonce)
        return balances, nonces, total_minted

    def create_signed_tx(self, sender: str, recipient: str, amount_syx: float) -> Dict[str, Any]:
        amt_usyx = int(round(amount_syx * MICRO_UNIT))
        if amt_usyx <= 0:
            raise ValueError("Amount must be positive.")
        balances, nonces, _ = self.compute_state()
        if balances.get(sender, 0) < amt_usyx:
            raise ValueError(f"Insufficient balance for {sender}.")
        next_nonce = nonces.get(sender, -1) + 1
        tx = Transaction(
            sender=sender,
            recipient=recipient,
            amount_usyx=amt_usyx,
            nonce=next_nonce,
            timestamp=int(time.time()),
        )
        tx.signature = wots_sign(tx.canonical_payload(), self.sovereign_secret, sender, next_nonce)
        tx_dict = asdict(tx)
        self.mempool.append(tx_dict)
        self.save()
        return tx_dict

    def mine_block(self, miner: str = "SYNAX_SOVEREIGN_TREASURY", difficulty: Optional[int] = None) -> Dict[str, Any]:
        ok, err = self.audit_chain()
        if not ok:
            raise RuntimeError(f"Cannot mine on corrupted chain: {err}")

        prev = self.blocks[-1]
        height = int(prev["height"]) + 1
        diff = self.difficulty if difficulty is None else int(difficulty)
        _, _, total_minted = self.compute_state()
        reward = min(self.block_reward_usyx(height), max(0, MAX_SUPPLY_USYX - total_minted))

        txs = list(self.mempool)
        tx_hashes = [Transaction(**{k: t[k] for k in ("sender", "recipient", "amount_usyx", "nonce", "timestamp", "signature")}).tx_hash() for t in txs]
        merkle = compute_merkle_root(tx_hashes)

        b = Block(
            height=height,
            prev_hash=str(prev["block_hash"]),
            timestamp=int(time.time()),
            miner=miner,
            reward_usyx=reward,
            difficulty=diff,
            nonce=0,
            merkle_root=merkle,
            transactions=txs,
        )
        target_prefix = "0" * diff
        while True:
            h = sha3_256_hex(b.header_bytes())
            if h.startswith(target_prefix):
                b.block_hash = h
                b.sovereign_seal = self._seal_block(h)
                break
            b.nonce += 1

        blk_dict = asdict(b)
        self.blocks.append(blk_dict)
        self.mempool = []
        ok_after, err_after = self.audit_chain()
        if not ok_after:
            self.blocks.pop()
            raise RuntimeError(f"Post-mine audit failed: {err_after}")
        self.save()
        return blk_dict

    def audit_chain(self) -> Tuple[bool, str]:
        """Full fail-closed sovereign audit of every block, PoW, Merkle root, WOTS+ sig, nonce, and supply."""
        if not self.blocks:
            return False, "Empty chain"

        balances: Dict[str, int] = {}
        nonces: Dict[str, int] = {}
        total_minted = 0

        for idx, raw in enumerate(self.blocks):
            b = Block(
                height=int(raw["height"]),
                prev_hash=str(raw["prev_hash"]),
                timestamp=int(raw["timestamp"]),
                miner=str(raw["miner"]),
                reward_usyx=int(raw["reward_usyx"]),
                difficulty=int(raw["difficulty"]),
                nonce=int(raw["nonce"]),
                merkle_root=str(raw["merkle_root"]),
                transactions=list(raw.get("transactions", [])),
                block_hash=str(raw["block_hash"]),
                sovereign_seal=str(raw["sovereign_seal"]),
            )
            if b.height != idx:
                return False, f"Height mismatch at {idx}"
            if idx == 0 and b.prev_hash != "0" * 64:
                return False, "Invalid genesis prev_hash"
            if idx > 0 and b.prev_hash != str(self.blocks[idx - 1]["block_hash"]):
                return False, f"Broken prev_hash link at block {idx}"

            computed_hash = sha3_256_hex(b.header_bytes())
            if not hmac.compare_digest(computed_hash, b.block_hash):
                return False, f"Block hash mismatch at {idx}"
            if not b.block_hash.startswith("0" * b.difficulty):
                return False, f"Insufficient PoW at block {idx}"
            if not self._verify_seal(b.block_hash, b.sovereign_seal):
                return False, f"Invalid Sovereign HMAC-SHA3-512 seal at block {idx}"

            expected_max_reward = self.block_reward_usyx(b.height)
            if b.reward_usyx < 0 or b.reward_usyx > expected_max_reward:
                return False, f"Illegal block reward at {idx}"
            if total_minted + b.reward_usyx > MAX_SUPPLY_USYX:
                return False, "Supply cap exceeded"
            total_minted += b.reward_usyx
            balances[b.miner] = balances.get(b.miner, 0) + b.reward_usyx

            tx_hashes: List[str] = []
            for raw_tx in b.transactions:
                tx = Transaction(
                    sender=str(raw_tx["sender"]),
                    recipient=str(raw_tx["recipient"]),
                    amount_usyx=int(raw_tx["amount_usyx"]),
                    nonce=int(raw_tx["nonce"]),
                    timestamp=int(raw_tx["timestamp"]),
                    signature=dict(raw_tx.get("signature", {})),
                )
                if tx.amount_usyx <= 0:
                    return False, f"Non-positive tx amount in block {idx}"
                expected_nonce = nonces.get(tx.sender, -1) + 1
                if tx.nonce != expected_nonce:
                    return False, f"Invalid/replayed nonce for {tx.sender} in block {idx}"
                if balances.get(tx.sender, 0) < tx.amount_usyx:
                    return False, f"Overdraft by {tx.sender} in block {idx}"
                if not wots_verify(tx.canonical_payload(), tx.signature):
                    return False, f"Invalid WOTS+ post-quantum signature in block {idx}"
                # Ensure signature pk_root matches the deterministic key for (sender, nonce)
                expected_pk, _, _ = wots_derive_keypair(self.sovereign_secret, tx.sender, tx.nonce)
                if not hmac.compare_digest(expected_pk, str(tx.signature.get("pk_root", ""))):
                    return False, f"Unauthorized key binding for {tx.sender} in block {idx}"

                balances[tx.sender] -= tx.amount_usyx
                balances[tx.recipient] = balances.get(tx.recipient, 0) + tx.amount_usyx
                nonces[tx.sender] = tx.nonce
                tx_hashes.append(tx.tx_hash())

            if compute_merkle_root(tx_hashes) != b.merkle_root:
                return False, f"Merkle root mismatch at block {idx}"

        if sum(balances.values()) != total_minted:
            return False, "Conservation of supply violated"
        return True, f"AUDIT_OK: {len(self.blocks)} blocks, {total_minted / MICRO_UNIT:.6f} SYX minted"


def main() -> int:
    ap = argparse.ArgumentParser(description="SYNAX Sovereign Coin (SYX) CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("audit", help="Audit the entire SYX ledger")
    p_mine = sub.add_parser("mine", help="Mine a new SYX block")
    p_mine.add_argument("--miner", default="SYNAX_SOVEREIGN_TREASURY")
    p_send = sub.add_parser("send", help="Create a WOTS+ signed SYX transaction")
    p_send.add_argument("--from", dest="sender", default="SYNAX_SOVEREIGN_TREASURY")
    p_send.add_argument("--to", required=True)
    p_send.add_argument("--amount", type=float, required=True)
    sub.add_parser("balances", help="Show SYX balances")

    args = ap.parse_args()
    chain = SovereignChain()
    if args.cmd == "audit":
        ok, msg = chain.audit_chain()
        print(json.dumps({"ok": ok, "detail": msg}, ensure_ascii=False, indent=2))
        return 0 if ok else 1
    if args.cmd == "mine":
        blk = chain.mine_block(miner=args.miner)
        print(json.dumps({"mined_height": blk["height"], "hash": blk["block_hash"], "reward_syx": blk["reward_usyx"] / MICRO_UNIT}, indent=2))
        return 0
    if args.cmd == "send":
        tx = chain.create_signed_tx(args.sender, args.to, args.amount)
        print(json.dumps({"queued": True, "nonce": tx["nonce"], "amount_syx": args.amount}, indent=2))
        return 0
    if args.cmd == "balances":
        bal, _, minted = chain.compute_state()
        print(json.dumps({"total_minted_syx": minted / MICRO_UNIT, "balances_syx": {k: v / MICRO_UNIT for k, v in bal.items()}}, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
