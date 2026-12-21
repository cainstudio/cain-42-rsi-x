"""Stage 10.13 authorization authority (issuer side).

The authority holds an Ed25519 *private* key. Executions (run_all child processes)
receive only the *public* key, so a child — including a recovering child — can
verify authority but cannot mint it.  This replaces the symmetric-HMAC model of
earlier stages, in which any holder of the verification key could also sign.

Trust-boundary caveat (unchanged from 4F.14): on this host the authority and the
child run as the same OS user, so a hostile same-privilege process could read the
private key file.  Signing makes forgery by the *governed code path* impossible and
makes tampering detectable by the independent verifier; it does not create OS-level
separation.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import sqlite3
import time
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

SCHEMA = "cain42.stage10_13.v1"
# The registered protected operations of one run_all() execution, in order.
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


def canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def _fsync_write(path: Path, data: bytes, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    try:
        os.write(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp, path)


class Authority:
    def __init__(self, key_dir: Path):
        self.key_dir = Path(key_dir)
        priv = self.key_dir / "authority_ed25519.key"
        if priv.exists():
            self._sk = serialization.load_pem_private_key(priv.read_bytes(), password=None)
        else:
            self._sk = Ed25519PrivateKey.generate()
            _fsync_write(priv, self._sk.private_bytes(
                serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption()), mode=0o600)
        self.pub_raw = self._sk.public_key().public_bytes(
            serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        _fsync_write(self.key_dir / "authority_ed25519.pub.hex", self.pub_raw.hex().encode() + b"\n")

    @property
    def pubkey_path(self) -> Path:
        return self.key_dir / "authority_ed25519.pub.hex"

    @property
    def fingerprint(self) -> str:
        return sha256(self.pub_raw)[:16]

    def sign(self, body: dict) -> dict:
        body = {k: v for k, v in body.items() if k != "signature"}
        body["issuer_fpr"] = self.fingerprint
        return {**body, "signature": self._sk.sign(canon(body)).hex()}

    # ---- grants -------------------------------------------------------------
    def issue_grant(self, ledger_path: Path, *, grant_id, campaign_id, max_operations,
                    max_generations, expires_utc_epoch=4102444800.0, scope="stage10_13"):
        grant = self.sign({
            "schema": SCHEMA, "kind": "grant", "grant_id": grant_id, "campaign_id": campaign_id,
            "scope": scope, "max_operations": int(max_operations),
            "max_generations": int(max_generations), "expires_utc_epoch": float(expires_utc_epoch),
            "issued_at": time.time(), "nonce": secrets.token_hex(16),
        })
        # Register in the ledger (legacy `grants` table) and open the event chain.
        import importlib.util as iu
        gp = Path(__file__).resolve().parent / "gen_governor.py"
        spec = iu.spec_from_file_location("_g13gov_auth", str(gp))
        gov = iu.module_from_spec(spec)
        spec.loader.exec_module(gov)
        c = gov.connect(ledger_path)
        try:
            c.execute("BEGIN IMMEDIATE")
            c.execute("INSERT INTO grants(grant_id,campaign_id,scope,max_operations,max_generations,expires_utc_epoch,revoked,consumed_operations) VALUES(?,?,?,?,?,?,0,0)",
                      (grant_id, campaign_id, scope, int(max_operations), int(max_generations), float(expires_utc_epoch)))
            c.execute("INSERT INTO g13_meta(k,v) VALUES('grant',?)", (json.dumps(grant, sort_keys=True),))
            gov.append_event(c, "authority", "GRANT_REGISTERED", {"grant_sha256": sha256(canon(grant)), "grant_id": grant_id,
                                                                  "max_operations": int(max_operations)})
            c.execute("COMMIT")
        except Exception:
            c.execute("ROLLBACK")
            raise
        finally:
            c.close()
        return grant

    # ---- per-operation authorization tokens ---------------------------------
    def issue_token(self, *, slot, operation, generation, target_rel, grant_id, grant_sha256, experiment_id,
                    outdir, source_commit, config_hash, expires_utc_epoch=4102444800.0):
        return self.sign({
            "schema": SCHEMA, "kind": "operation_authorization",
            "auth_id": secrets.token_hex(16), "slot": slot, "operation": operation,
            "generation": int(generation), "target_rel": target_rel, "outdir": str(outdir),
            "grant_id": grant_id, "grant_sha256": grant_sha256, "experiment_id": experiment_id,
            "source_commit": source_commit, "config_hash": config_hash,
            "expires_utc_epoch": float(expires_utc_epoch), "issued_at": time.time(),
        })

    def issue_run_tokens(self, token_dir: Path, **binding) -> dict:
        """Issue one distinct single-use token per registered slot."""
        token_dir = Path(token_dir)
        out = {}
        for slot, op, gen, target in SLOTS:
            tok = self.issue_token(slot=slot, operation=op, generation=gen, target_rel=target, **binding)
            _fsync_write(token_dir / f"{slot}.json", (json.dumps(tok, indent=2, sort_keys=True) + "\n").encode())
            out[slot] = tok
        return out


def write_grant_file(token_dir: Path, grant: dict):
    _fsync_write(Path(token_dir) / "grant.json", (json.dumps(grant, indent=2, sort_keys=True) + "\n").encode())
