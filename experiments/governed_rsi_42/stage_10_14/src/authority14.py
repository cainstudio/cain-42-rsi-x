"""Stage 10.14 authority + supervisor sealing (trusted base, root-only files).

Keys:
  authority_ed25519.key  signs grants, operation authorizations, reauthorizations
  supervisor_ed25519.key signs per-run evidence seals (separate key, separate role)
Both private keys live in root-only (0700) directories the governed child cannot
read. Only public keys and signatures leave those directories.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import time
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

SCHEMA = "cain42.stage10_14.v1"
SLOTS = [
    ("prereg", "write_preregistration", -1, "experiments/preregistrations"),
    ("G0", "commit_generation", 0, "generations/G0"),
    ("G1", "commit_generation", 1, "generations/G1"),
    ("G2", "commit_generation", 2, "generations/G2"),
    ("G3", "commit_generation", 3, "generations/G3"),
    ("G4", "commit_generation", 4, "generations/G4"),
    ("G5", "commit_generation", 5, "generations/G5"),
    ("analysis", "write_analysis_batch", -2, "."),
]
SLOT_INFO = {s: (op, g, t) for s, op, g, t in SLOTS}


def canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def fsync_write(path: Path, data: bytes, mode=0o600):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    try:
        os.write(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)
    os.chmod(tmp, mode)
    os.replace(tmp, path)


class Signer:
    def __init__(self, key_dir: Path, name: str):
        self.key_dir = Path(key_dir)
        self.key_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(self.key_dir, 0o700)
        priv = self.key_dir / f"{name}_ed25519.key"
        if priv.exists():
            self._sk = serialization.load_pem_private_key(priv.read_bytes(), password=None)
        else:
            self._sk = Ed25519PrivateKey.generate()
            fsync_write(priv, self._sk.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                                     serialization.NoEncryption()), mode=0o600)
        self.pub_raw = self._sk.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        self.pubkey_path = self.key_dir / f"{name}_ed25519.pub.hex"
        fsync_write(self.pubkey_path, self.pub_raw.hex().encode() + b"\n", mode=0o644)
        self.fingerprint = sha256(self.pub_raw)[:16]

    def sign(self, body: dict) -> dict:
        body = {k: v for k, v in body.items() if k != "signature"}
        body["issuer_fpr"] = self.fingerprint
        return {**body, "signature": self._sk.sign(canon(body)).hex()}


class Authority(Signer):
    def __init__(self, key_dir):
        super().__init__(key_dir, "authority")

    def issue_grant(self, ledger_path, *, grant_id, campaign_id, max_operations, max_generations,
                    expires_utc_epoch, scope="stage10_14"):
        import importlib.util as iu
        spec = iu.spec_from_file_location("_gov14_auth", str(Path(__file__).resolve().parent / "governor14.py"))
        gov = iu.module_from_spec(spec)
        spec.loader.exec_module(gov)
        grant = self.sign({"schema": SCHEMA, "kind": "grant", "grant_id": grant_id, "campaign_id": campaign_id, "scope": scope,
                           "max_operations": int(max_operations), "max_generations": int(max_generations),
                           "expires_utc_epoch": float(expires_utc_epoch), "issued_at": time.time(), "nonce": secrets.token_hex(16)})
        Path(ledger_path).parent.mkdir(parents=True, exist_ok=True)
        c = gov.connect(ledger_path)
        try:
            c.execute("BEGIN IMMEDIATE")
            c.execute("INSERT INTO grants(grant_id,campaign_id,scope,max_operations,max_generations,expires_utc_epoch,revoked,consumed_operations) "
                      "VALUES(?,?,?,?,?,?,0,0)", (grant_id, campaign_id, scope, int(max_operations), int(max_generations), float(expires_utc_epoch)))
            c.execute("INSERT INTO g14_meta(k,v) VALUES('grant',?)", (json.dumps(grant, sort_keys=True),))
            gov.append_event(c, "authority", "GRANT_REGISTERED", {"grant_sha256": sha256(canon(grant)), "grant_id": grant_id,
                                                                  "max_operations": int(max_operations)})
            c.execute("COMMIT")
        except Exception:
            c.execute("ROLLBACK")
            raise
        finally:
            c.close()
        os.chmod(ledger_path, 0o600)
        return grant

    def token(self, *, slot, binding, expires_utc_epoch, supersedes_auth_id=None):
        op, gen, target = SLOT_INFO[slot]
        body = {"schema": SCHEMA, "kind": "operation_reauthorization" if supersedes_auth_id else "operation_authorization",
                "auth_id": secrets.token_hex(16), "slot": slot, "operation": op, "generation": gen, "target_rel": target,
                **binding, "expires_utc_epoch": float(expires_utc_epoch), "issued_at": time.time()}
        if supersedes_auth_id:
            body["supersedes_auth_id"] = supersedes_auth_id
        return self.sign(body)


def write_token(token_dir: Path, name: str, tok: dict):
    fsync_write(Path(token_dir) / name, (json.dumps(tok, indent=2, sort_keys=True) + "\n").encode(), mode=0o600)


def append_anchor(anchor_path: Path, ledger_path: Path, note: str):
    """Supervisor-held, append-only anchor: chain length/head and consumption at a
    point in time. Stored outside the ledger directory; root-only."""
    import sqlite3
    c = sqlite3.connect(str(ledger_path), timeout=10)
    try:
        n, head = c.execute("SELECT COUNT(*), (SELECT hash FROM g14_events ORDER BY seq DESC LIMIT 1) FROM g14_events").fetchone()
        consumed = c.execute("SELECT COALESCE(SUM(consumed_operations),0) FROM grants").fetchone()[0]
    finally:
        c.close()
    rec = {"n_events": n, "chain_head": head, "consumed": consumed, "ts": time.time(), "note": note}
    anchor_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(anchor_path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    try:
        os.write(fd, (json.dumps(rec, sort_keys=True) + "\n").encode())
        os.fsync(fd)
    finally:
        os.close(fd)
    return rec
