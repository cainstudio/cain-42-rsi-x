"""Cryptographic primitives for CAIN-42 RSI-X governance.

Uses SHA-256 for hashing, Ed25519 for signatures (cryptography library),
hash-chained audit records, and Merkle inclusion proofs.
No invented guarantees: all primitives are standard and independently verifiable.
"""
from __future__ import annotations
import base64, hashlib, json, os
from typing import Any, Dict, List, Optional, Tuple

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey, Ed25519PublicKey,
)
from cryptography.hazmat.primitives import serialization


def canonical_json(obj: Any) -> bytes:
    """Deterministic JSON encoding used for hashing/signing."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hash_obj(obj: Any) -> str:
    return sha256_hex(canonical_json(obj))


def generate_keypair() -> Tuple[Ed25519PrivateKey, Ed25519PublicKey]:
    priv = Ed25519PrivateKey.generate()
    return priv, priv.public_key()


def priv_to_hex(priv: Ed25519PrivateKey) -> str:
    raw = priv.private_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PrivateFormat.Raw,
        encryption_algorithm=serialization.NoEncryption(),
    )
    return raw.hex()


def pub_to_hex(pub: Ed25519PublicKey) -> str:
    raw = pub.public_bytes(
        encoding=serialization.Encoding.Raw,
        format=serialization.PublicFormat.Raw,
    )
    return raw.hex()


def priv_from_hex(h: str) -> Ed25519PrivateKey:
    return Ed25519PrivateKey.from_private_bytes(bytes.fromhex(h))


def pub_from_hex(h: str) -> Ed25519PublicKey:
    return Ed25519PublicKey.from_public_bytes(bytes.fromhex(h))


def sign_hex(priv: Ed25519PrivateKey, message: bytes) -> str:
    return priv.sign(message).hex()


def verify_hex(pub: Ed25519PublicKey, message: bytes, signature_hex: str) -> bool:
    try:
        pub.verify(bytes.fromhex(signature_hex), message)
        return True
    except Exception:
        return False


def sign_obj(priv: Ed25519PrivateKey, obj: Any) -> str:
    return sign_hex(priv, canonical_json(obj))


def verify_obj(pub: Ed25519PublicKey, obj: Any, signature_hex: str) -> bool:
    return verify_hex(pub, canonical_json(obj), signature_hex)


# --- Merkle tree (binary, SHA-256) ---

def _merkle_parent(left: str, right: str) -> str:
    return sha256_hex(bytes.fromhex(left) + bytes.fromhex(right))


def merkle_root(leaves: List[str]) -> str:
    """Compute Merkle root over hex leaf hashes. Empty tree => hash of empty."""
    if not leaves:
        return sha256_hex(b"")
    layer = list(leaves)
    while len(layer) > 1:
        nxt = []
        for i in range(0, len(layer), 2):
            left = layer[i]
            right = layer[i + 1] if i + 1 < len(layer) else layer[i]
            nxt.append(_merkle_parent(left, right))
        layer = nxt
    return layer[0]


def merkle_proof(leaves: List[str], index: int) -> List[Dict[str, str]]:
    """Return inclusion proof for leaf at index. Each step: {hash, side}."""
    if not leaves or index < 0 or index >= len(leaves):
        raise IndexError("leaf index out of range")
    proof = []
    layer = list(leaves)
    idx = index
    while len(layer) > 1:
        if idx % 2 == 0:
            sibling_idx = idx + 1 if idx + 1 < len(layer) else idx
            side = "right"
        else:
            sibling_idx = idx - 1
            side = "left"
        proof.append({"hash": layer[sibling_idx], "side": side})
        # build next layer
        nxt = []
        for i in range(0, len(layer), 2):
            left = layer[i]
            right = layer[i + 1] if i + 1 < len(layer) else layer[i]
            nxt.append(_merkle_parent(left, right))
        layer = nxt
        idx = idx // 2
    return proof


def verify_merkle_proof(leaf: str, proof: List[Dict[str, str]], root: str) -> bool:
    cur = leaf
    for step in proof:
        sib = step["hash"]
        if step["side"] == "right":
            cur = _merkle_parent(cur, sib)
        elif step["side"] == "left":
            cur = _merkle_parent(sib, cur)
        else:
            return False
    return cur == root


def new_nonce() -> str:
    return os.urandom(16).hex()
