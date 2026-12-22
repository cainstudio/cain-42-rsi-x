from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .receipt import AuthorizationError, canonical_json, sha256_bytes


def merkle_root(leaves: List[str]) -> str:
    """Merkle root over hex-encoded leaf hashes (SHA-256). Empty => hash of empty."""
    if not leaves:
        return sha256_bytes(b"")
    layer = [bytes.fromhex(h) for h in leaves]
    while len(layer) > 1:
        if len(layer) % 2 == 1:
            layer.append(layer[-1])
        nxt = []
        for i in range(0, len(layer), 2):
            nxt.append(hashlib.sha256(layer[i] + layer[i + 1]).digest())
        layer = nxt
    return layer[0].hex()


def merkle_proof(leaves: List[str], index: int) -> List[Dict[str, str]]:
    if index < 0 or index >= len(leaves):
        raise ValueError("index out of range")
    proof = []
    layer = [bytes.fromhex(h) for h in leaves]
    idx = index
    while len(layer) > 1:
        if len(layer) % 2 == 1:
            layer.append(layer[-1])
        sibling = idx ^ 1
        proof.append({"side": "left" if sibling < idx else "right", "hash": layer[sibling].hex()})
        nxt = []
        for i in range(0, len(layer), 2):
            nxt.append(hashlib.sha256(layer[i] + layer[i + 1]).digest())
        layer = nxt
        idx //= 2
    return proof


def verify_merkle_proof(leaf: str, proof: List[Dict[str, str]], root: str) -> bool:
    cur = bytes.fromhex(leaf)
    for step in proof:
        sib = bytes.fromhex(step["hash"])
        if step["side"] == "right":
            cur = hashlib.sha256(cur + sib).digest()
        elif step["side"] == "left":
            cur = hashlib.sha256(sib + cur).digest()
        else:
            return False
    return cur.hex() == root


def verify_chain(entries: List[Dict[str, Any]]) -> Tuple[bool, Optional[str]]:
    prev = "0" * 64
    for i, entry in enumerate(entries):
        expected_prev = prev
        if entry.get("prev_hash") != expected_prev:
            return False, f"prev_hash_mismatch_at_{i}"
        body = {k: v for k, v in entry.items() if k != "entry_hash"}
        expected_hash = sha256_bytes(canonical_json(body))
        if entry.get("entry_hash") != expected_hash:
            return False, f"entry_hash_mismatch_at_{i}"
        prev = entry["entry_hash"]
    return True, None


class AuditLedger:
    """Hash-chained append-only audit ledger with atomic single-use receipt consumption."""

    def __init__(self, db_path: str | Path, log_path: Optional[str | Path] = None):
        self.db_path = Path(db_path)
        self.log_path = Path(log_path) if log_path else self.db_path.with_suffix(".jsonl")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=10.0, isolation_level=None)
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=FULL;")
        conn.execute("PRAGMA busy_timeout=5000;")
        return conn

    def _init_db(self) -> None:
        conn = self._conn()
        try:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS receipt_state (
                    receipt_id TEXT PRIMARY KEY,
                    proposal_id TEXT NOT NULL,
                    operation TEXT NOT NULL,
                    target TEXT NOT NULL,
                    payload_hash TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    generation_identity TEXT NOT NULL,
                    external_approver TEXT NOT NULL,
                    status TEXT NOT NULL,
                    issued_at_utc REAL NOT NULL,
                    expires_at_utc REAL NOT NULL,
                    consumed_at_utc REAL,
                    evidence_hash TEXT,
                    receipt_hash TEXT NOT NULL
                )
                """
            )
        finally:
            conn.close()

    def _last_hash(self) -> str:
        if not self.log_path.exists():
            return "0" * 64
        lines = [ln for ln in self.log_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if not lines:
            return "0" * 64
        last = json.loads(lines[-1])
        return str(last.get("entry_hash", "0" * 64))

    def append_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        prev = self._last_hash()
        body = {
            "ts_utc": time.time(),
            "prev_hash": prev,
            **event,
        }
        entry_hash = sha256_bytes(canonical_json(body))
        entry = {**body, "entry_hash": entry_hash}
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, sort_keys=True) + "\n")
            f.flush()
            os.fsync(f.fileno())
        return entry

    def record_issuance(self, receipt: Dict[str, Any]) -> Dict[str, Any]:
        conn = self._conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute(
                """
                INSERT INTO receipt_state (
                    receipt_id, proposal_id, operation, target, payload_hash, actor,
                    generation_identity, external_approver, status, issued_at_utc, expires_at_utc,
                    consumed_at_utc, evidence_hash, receipt_hash
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                """,
                (
                    str(receipt["receipt_id"]), str(receipt["proposal_id"]), str(receipt["operation"]),
                    str(receipt["target"]), str(receipt["payload_hash"]), str(receipt["actor"]),
                    str(receipt["generation_identity"]), str(receipt["external_approver"]),
                    "ISSUED", float(receipt["issued_at_utc"]), float(receipt["expires_at_utc"]),
                    None, None, sha256_bytes(canonical_json(receipt)),
                ),
            )
            conn.execute("COMMIT;")
        except sqlite3.IntegrityError:
            conn.execute("ROLLBACK;")
            raise AuthorizationError("receipt_already_recorded", {"receipt_id": receipt.get("receipt_id")})
        except Exception as exc:
            try: conn.execute("ROLLBACK;")
            except Exception: pass
            raise AuthorizationError("ledger_error_fail_closed", {"error_type": type(exc).__name__})
        finally:
            conn.close()
        return self.append_event({"event": "RECEIPT_ISSUED", "receipt_id": receipt["receipt_id"], "proposal_id": receipt["proposal_id"], "operation": receipt["operation"], "target": receipt["target"], "payload_hash": receipt["payload_hash"]})

    def consume(self, receipt_id: str, *, evidence_hash: Optional[str] = None) -> Dict[str, Any]:
        conn = self._conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            row = conn.execute("SELECT status, receipt_id FROM receipt_state WHERE receipt_id=?", (receipt_id,)).fetchone()
            if row is None:
                conn.execute("ROLLBACK;")
                raise AuthorizationError("receipt_not_in_ledger", {"receipt_id": receipt_id})
            if row[0] != "ISSUED":
                conn.execute("ROLLBACK;")
                raise AuthorizationError("receipt_not_consumable", {"receipt_id": receipt_id, "status": row[0]})
            conn.execute(
                "UPDATE receipt_state SET status='CONSUMED', consumed_at_utc=?, evidence_hash=? WHERE receipt_id=? AND status='ISSUED'",
                (time.time(), evidence_hash, receipt_id),
            )
            changed = conn.execute("SELECT changes()").fetchone()[0]
            if changed != 1:
                conn.execute("ROLLBACK;")
                raise AuthorizationError("receipt_consume_race_fail_closed", {"receipt_id": receipt_id})
            conn.execute("COMMIT;")
        except AuthorizationError:
            raise
        except Exception as exc:
            try: conn.execute("ROLLBACK;")
            except Exception: pass
            raise AuthorizationError("ledger_error_fail_closed", {"error_type": type(exc).__name__})
        finally:
            conn.close()
        return self.append_event({"event": "RECEIPT_CONSUMED", "receipt_id": receipt_id, "evidence_hash": evidence_hash})

    def revoke(self, receipt_id: str, *, reason: str = "", _authorized: bool = False) -> Dict[str, Any]:
        # operation-level guard: revocation is a governance action
        if not _authorized:
            try:
                from .auth_context import require_auth_context
                require_auth_context(operation='MODIFY_GOVERNANCE')
            except Exception as _e:
                raise AuthorizationError('AUTHORIZATION_REQUIRED_FOR_REVOCATION', {'receipt_id': receipt_id, 'reason_detail': getattr(_e,'reason',str(_e))})
        conn = self._conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            row = conn.execute("SELECT status FROM receipt_state WHERE receipt_id=?", (receipt_id,)).fetchone()
            if row is None:
                conn.execute("ROLLBACK;")
                raise AuthorizationError("receipt_not_in_ledger", {"receipt_id": receipt_id})
            if row[0] in ("CONSUMED", "REVOKED"):
                conn.execute("ROLLBACK;")
                raise AuthorizationError("receipt_not_revocable", {"receipt_id": receipt_id, "status": row[0]})
            conn.execute("UPDATE receipt_state SET status='REVOKED' WHERE receipt_id=?", (receipt_id,))
            conn.execute("COMMIT;")
        except AuthorizationError:
            raise
        except Exception as exc:
            try: conn.execute("ROLLBACK;")
            except Exception: pass
            raise AuthorizationError("ledger_error_fail_closed", {"error_type": type(exc).__name__})
        finally:
            conn.close()
        return self.append_event({"event": "RECEIPT_REVOKED", "receipt_id": receipt_id, "reason": reason})

    def status(self, receipt_id: str) -> Optional[str]:
        conn = self._conn()
        try:
            row = conn.execute("SELECT status FROM receipt_state WHERE receipt_id=?", (receipt_id,)).fetchone()
            return None if row is None else str(row[0])
        finally:
            conn.close()

    def read_log(self) -> List[Dict[str, Any]]:
        if not self.log_path.exists():
            return []
        out = []
        for line in self.log_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                out.append(json.loads(line))
        return out

    def merkle_root(self) -> str:
        entries = self.read_log()
        leaves = [e["entry_hash"] for e in entries if "entry_hash" in e]
        return merkle_root(leaves)
