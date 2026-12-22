from __future__ import annotations

import contextlib
import fcntl
import hashlib
import json
import os
import secrets
import sqlite3
import time
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

from .execution_state import ensure_table, insert_execution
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
    """Internal consistency only. A chain cut at the end is still consistent: compare with a checkpoint."""
    prev = "0" * 64
    for i, entry in enumerate(entries):
        expected_prev = prev
        if entry.get("seq", i) != i:
            return False, f"sequence_mismatch_at_{i}"
        if entry.get("prev_hash") != expected_prev:
            return False, f"prev_hash_mismatch_at_{i}"
        body = {k: v for k, v in entry.items() if k != "entry_hash"}
        expected_hash = sha256_bytes(canonical_json(body))
        if entry.get("entry_hash") != expected_hash:
            return False, f"entry_hash_mismatch_at_{i}"
        prev = entry["entry_hash"]
    return True, None


class AuditLedger:
    """Hash-chained audit ledger with atomic single-use consumption and an outside terminal commitment.

    The log decides what happened; the database is an index of it. Every change is written in the order
    log, anchor, database, under one cross-process lock. An interruption therefore leaves a receipt that
    looks used or inconsistent, never one that looks unused.
    """

    def __init__(self, db_path: str | Path, log_path: Optional[str | Path] = None, *, anchor: Any = None):
        self.db_path = Path(db_path)
        self.log_path = Path(log_path) if log_path else self.db_path.with_suffix(".jsonl")
        self.anchor = anchor
        if not self.db_path.is_file() or not self.log_path.is_file():
            raise AuthorizationError("ledger_state_missing_fail_closed", {"path": str(self.db_path)})
        with self._locked():
            self._resync()
            self._verify()

    @classmethod
    def create(cls, db_path: str | Path, log_path: Optional[str | Path] = None, *, anchor: Any = None) -> "AuditLedger":
        """Start a new ledger with a new identity. Receipts for any other ledger will not work with it."""
        self = cls.__new__(cls)
        self.db_path = Path(db_path)
        self.log_path = Path(log_path) if log_path else self.db_path.with_suffix(".jsonl")
        self.anchor = anchor
        if self.db_path.exists() or self.log_path.exists():
            raise AuthorizationError("ledger_already_exists")
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        with self._locked():
            conn = self._conn(create=True)
            try:
                conn.execute("""CREATE TABLE receipt_state (
                    receipt_id TEXT PRIMARY KEY, proposal_id TEXT NOT NULL, operation TEXT NOT NULL,
                    target TEXT NOT NULL, payload_hash TEXT NOT NULL, actor TEXT NOT NULL,
                    generation_identity TEXT NOT NULL, external_approver TEXT NOT NULL, status TEXT NOT NULL,
                    issued_at_utc REAL NOT NULL, expires_at_utc REAL NOT NULL, consumed_at_utc REAL,
                    evidence_hash TEXT, receipt_hash TEXT NOT NULL, execution_id TEXT NOT NULL UNIQUE)""")
            finally:
                conn.close()
            ensure_table(self.db_path)
            self.log_path.touch(mode=0o600)
            self._append({"event": "LEDGER_CREATED", "ledger_id": "L" + secrets.token_hex(16)})
        return self

    # ------------------------------------------------------------- storage
    def _conn(self, create: bool = False) -> sqlite3.Connection:
        mode = "rwc" if create else "rw"
        try:
            conn = sqlite3.connect(f"{self.db_path.resolve().as_uri()}?mode={mode}", uri=True, timeout=10.0,
                                   isolation_level=None)
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=FULL;")
            conn.execute("PRAGMA busy_timeout=5000;")
            return conn
        except sqlite3.Error as exc:
            raise AuthorizationError("ledger_error_fail_closed", {"error_type": type(exc).__name__})

    @contextlib.contextmanager
    def _locked(self) -> Iterator[None]:
        with open(f"{self.db_path}.lock", "a") as f:  # a new descriptor each time: excludes threads as well
            fcntl.flock(f, fcntl.LOCK_EX)
            yield

    def read_log(self) -> List[Dict[str, Any]]:
        try:
            raw = self.log_path.read_text(encoding="utf-8")
            if raw and not raw.endswith("\n"):
                raise ValueError("torn write")
            out = [json.loads(line) for line in raw.splitlines()]
            if not all(isinstance(e, dict) for e in out):
                raise ValueError("not an object")
            return out
        except FileNotFoundError:
            raise AuthorizationError("ledger_state_missing_fail_closed", {"path": str(self.log_path)})
        except ValueError:
            raise AuthorizationError("ledger_log_corrupt")

    @property
    def ledger_id(self) -> str:
        entries = self.read_log()
        if not entries or entries[0].get("event") != "LEDGER_CREATED":
            raise AuthorizationError("ledger_has_no_identity")  # includes every pre-Stage 25.36 ledger
        return str(entries[0]["ledger_id"])

    def _append(self, event: Dict[str, Any]) -> Dict[str, Any]:
        entries = self.read_log()
        prev = entries[-1]["entry_hash"] if entries else "0" * 64
        body = {**event, "seq": len(entries), "ts_utc": time.time(), "prev_hash": prev}
        entry = {**body, "entry_hash": sha256_bytes(canonical_json(body))}
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, sort_keys=True) + "\n")
            f.flush()
            os.fsync(f.fileno())
        if self.anchor is not None:
            self.anchor.advance(str((entries or [entry])[0]["ledger_id"]), entry["seq"], prev, entry["entry_hash"])
        return entry

    def _resync(self) -> None:
        """Finish anchoring one entry whose anchoring was interrupted. Anything more is left to _verify."""
        if self.anchor is None:
            return
        entries = self.read_log()
        lid, last = self.ledger_id, entries[-1]
        if verify_chain(entries)[0] and self.anchor.current(lid)["seq"] == len(entries) - 2:
            self.anchor.advance(lid, last["seq"], last["prev_hash"], last["entry_hash"])

    def _verify(self) -> List[Dict[str, Any]]:
        entries = self.read_log()
        lid = self.ledger_id
        ok, why = verify_chain(entries)
        if not ok:
            raise AuthorizationError("ledger_chain_invalid", {"why": why})
        if self.anchor is not None:
            cp = self.anchor.current(lid)
            if cp["seq"] >= len(entries):
                raise AuthorizationError("ledger_truncated_or_rolled_back", {"entries": len(entries), "anchored": cp["seq"] + 1})
            if cp["head"] != entries[cp["seq"]]["entry_hash"]:
                raise AuthorizationError("ledger_diverges_from_checkpoint")
            if cp["seq"] != len(entries) - 1:
                raise AuthorizationError("ledger_has_unanchored_entries")
        return entries

    def verify(self) -> Dict[str, Any]:
        """Check the chain and the outside checkpoint. Without an anchor, truncation cannot be ruled out."""
        with self._locked():
            n = len(self._verify())
        return {"ok": True, "entries": n, "complete": self.anchor is not None}

    def append_event(self, event: Dict[str, Any]) -> Dict[str, Any]:
        reserved = {"RECEIPT_ISSUED", "RECEIPT_CONSUMED", "RECEIPT_REVOKED", "LEDGER_CREATED"}
        if event.get("event") in reserved or {"seq", "prev_hash", "entry_hash", "ts_utc"} & set(event):
            raise AuthorizationError("reserved_ledger_event")
        with self._locked():
            self._verify()
            return self._append(event)

    # ------------------------------------------------------------- receipts
    def _state(self, receipt_id: str, entries: List[Dict[str, Any]]) -> Optional[str]:
        """ISSUED, CONSUMED, REVOKED, INCONSISTENT (log and database disagree), or None if never recorded."""
        seen = [e["event"] for e in entries if e.get("receipt_id") == receipt_id and str(e["event"]).startswith("RECEIPT_")]
        conn = self._conn()
        try:
            row = conn.execute("SELECT status FROM receipt_state WHERE receipt_id=?", (receipt_id,)).fetchone()
        except sqlite3.Error as exc:
            raise AuthorizationError("ledger_error_fail_closed", {"error_type": type(exc).__name__})
        finally:
            conn.close()
        if not seen and row is None:
            return None
        logged = {("RECEIPT_ISSUED",): "ISSUED", ("RECEIPT_ISSUED", "RECEIPT_CONSUMED"): "CONSUMED",
                  ("RECEIPT_ISSUED", "RECEIPT_REVOKED"): "REVOKED"}.get(tuple(seen))
        return logged if logged is not None and row is not None and row[0] == logged else "INCONSISTENT"

    def status(self, receipt_id: str) -> Optional[str]:
        with self._locked():
            return self._state(receipt_id, self._verify())

    def _write(self, *statements: Tuple[str, tuple]) -> None:
        conn = self._conn()
        try:
            conn.execute("BEGIN IMMEDIATE;")
            for sql, args in statements:
                if conn.execute(sql, args).rowcount != 1:
                    raise AuthorizationError("ledger_database_inconsistent")
            conn.execute("COMMIT;")
        except sqlite3.Error as exc:
            raise AuthorizationError("ledger_error_fail_closed", {"error_type": type(exc).__name__})
        finally:
            conn.close()  # closing rolls back anything uncommitted

    def record_issuance(self, receipt: Dict[str, Any]) -> Dict[str, Any]:
        rid, xid = str(receipt["receipt_id"]), str(receipt["execution_id"])
        with self._locked():
            entries = self._verify()
            if receipt.get("ledger_id") != entries[0]["ledger_id"]:
                raise AuthorizationError("ledger_identity_mismatch")
            if self._state(rid, entries) is not None:
                raise AuthorizationError("receipt_already_recorded", {"receipt_id": rid})
            if any(e.get("execution_id") == xid for e in entries):
                raise AuthorizationError("execution_identity_already_used", {"execution_id": xid})
            digest = sha256_bytes(canonical_json(receipt))
            e = self._append({"event": "RECEIPT_ISSUED", "receipt_id": rid, "proposal_id": receipt["proposal_id"],
                              "operation": receipt["operation"], "target": receipt["target"],
                              "payload_hash": receipt["payload_hash"], "execution_id": xid, "receipt_hash": digest})
            self._write(("INSERT INTO receipt_state VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (
                rid, str(receipt["proposal_id"]), str(receipt["operation"]), str(receipt["target"]),
                str(receipt["payload_hash"]), str(receipt["actor"]), str(receipt["generation_identity"]),
                str(receipt["external_approver"]), "ISSUED", float(receipt["issued_at_utc"]),
                float(receipt["expires_at_utc"]), None, None, digest, xid)))
            return e

    def consume(self, receipt: Dict[str, Any], *, execution_id: str, evidence_hash: Optional[str] = None) -> Dict[str, Any]:
        """Use up a receipt and open its execution record as one step. At most one caller ever succeeds."""
        rid = str(receipt["receipt_id"])
        with self._locked():
            entries = self._verify()
            state = self._state(rid, entries)
            if state is None:
                raise AuthorizationError("receipt_not_recorded_in_ledger", {"receipt_id": rid})
            if state != "ISSUED":
                raise AuthorizationError("receipt_not_consumable", {"receipt_id": rid, "status": state})
            issued = next(e for e in entries if e.get("receipt_id") == rid)
            if issued["receipt_hash"] != sha256_bytes(canonical_json(receipt)):
                raise AuthorizationError("receipt_differs_from_recorded")
            if issued["execution_id"] != execution_id:
                raise AuthorizationError("execution_identity_mismatch")
            now = time.time()
            e = self._append({"event": "RECEIPT_CONSUMED", "receipt_id": rid, "evidence_hash": evidence_hash})
            self._write(
                ("UPDATE receipt_state SET status='CONSUMED', consumed_at_utc=?, evidence_hash=? "
                 "WHERE receipt_id=? AND status='ISSUED'", (now, evidence_hash, rid)),
                *insert_execution(execution_id=execution_id, receipt_id=rid, operation=receipt["operation"],
                                  target=receipt["target"], payload_hash=receipt["payload_hash"],
                                  actor=receipt["actor"], generation_identity=receipt["generation_identity"],
                                  state="CONSUMED", now=now))
            return e

    def revoke(self, receipt_id: str, *, reason: str = "", _authorized: bool = False) -> Dict[str, Any]:
        # operation-level guard: revocation is a governance action
        if not _authorized:
            try:
                from .auth_context import require_auth_context
                require_auth_context(operation='MODIFY_GOVERNANCE')
            except Exception as _e:
                raise AuthorizationError('AUTHORIZATION_REQUIRED_FOR_REVOCATION', {'receipt_id': receipt_id, 'reason_detail': getattr(_e,'reason',str(_e))})
        with self._locked():
            state = self._state(receipt_id, self._verify())
            if state is None:
                raise AuthorizationError("receipt_not_in_ledger", {"receipt_id": receipt_id})
            if state != "ISSUED":
                raise AuthorizationError("receipt_not_revocable", {"receipt_id": receipt_id, "status": state})
            e = self._append({"event": "RECEIPT_REVOKED", "receipt_id": receipt_id, "reason": reason})
            self._write(("UPDATE receipt_state SET status='REVOKED' WHERE receipt_id=? AND status='ISSUED'", (receipt_id,)))
            return e

    def merkle_root(self) -> str:
        return merkle_root([e["entry_hash"] for e in self.read_log()])
