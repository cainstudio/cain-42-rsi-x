"""Durable local authorization objects + SQLite ledger (stdlib-only).

Local enforcement primitive only. NOT a CAIN governance service, NOT MCPGate,
NOT an external trust anchor. It provides fail-closed local authorization checks
for execution/adoption paths in this repository.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import time
import uuid
from pathlib import Path
from typing import Any, Dict, Optional

SCHEMA = "rsix.authorization.v1"
ACTIONS = {"EXECUTE_PROGRAM_CANDIDATE", "ADOPT_CANDIDATE"}
STATUSES = {"ISSUED", "CONSUMED", "REVOKED", "EXPIRED"}


class AuthorizationError(ValueError):
    pass


def _canon(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), default=str).encode()


def _sha256(obj: Any) -> str:
    return hashlib.sha256(_canon(obj)).hexdigest()


def _now() -> int:
    return int(time.time())


def _is_finite_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def authorization_hash(auth_body: Dict[str, Any]) -> str:
    return _sha256(auth_body)


def _require(cond: bool, msg: str) -> None:
    if not cond:
        raise AuthorizationError(msg)


def _validate_shape(auth: Dict[str, Any]) -> Dict[str, Any]:
    _require(isinstance(auth, dict), "authorization_not_object")
    required = [
        "schema", "authorization_id", "nonce", "issued_by", "issued_at", "expires_at",
        "action", "scope", "status", "authorization_hash",
    ]
    for k in required:
        _require(k in auth, f"missing:{k}")
    _require(auth.get("schema") == SCHEMA, "bad_schema")
    for k in ["authorization_id", "nonce", "issued_by", "action", "status"]:
        _require(isinstance(auth.get(k), str) and auth.get(k), f"bad:{k}")
    _require(auth["action"] in ACTIONS, "bad_action")
    _require(auth["status"] in STATUSES, "bad_status")
    for k in ["issued_at", "expires_at"]:
        _require(_is_finite_int(auth.get(k)) and auth[k] >= 0, f"bad:{k}")
    _require(auth["expires_at"] >= auth["issued_at"], "expiry_before_issue")
    scope = auth.get("scope")
    _require(isinstance(scope, dict), "bad_scope")
    # required scope bindings
    for k in ["candidate_id", "candidate_code_sha256", "task_spec_sha256", "policy_sha256", "repo", "commit", "generation", "parent_generation"]:
        _require(k in scope, f"missing:scope.{k}")
    for k in ["candidate_id", "candidate_code_sha256", "task_spec_sha256", "policy_sha256", "repo", "commit"]:
        _require(isinstance(scope.get(k), str) and scope.get(k), f"bad:scope.{k}")
    # generation/parent_generation may be int or None
    for k in ["generation", "parent_generation"]:
        v = scope.get(k)
        _require(v is None or _is_finite_int(v), f"bad:scope.{k}")
    # hash binding
    body = dict(auth)
    claimed = body.pop("authorization_hash")
    _require(isinstance(claimed, str) and len(claimed) == 64, "bad_authorization_hash_format")
    actual = authorization_hash(body)
    _require(actual == claimed, "authorization_hash_mismatch")
    return auth


def issue_authorization(
    *,
    issued_by: str,
    action: str,
    candidate_id: str,
    candidate_code_sha256: str,
    task_spec_sha256: str,
    policy_sha256: str,
    repo: str,
    commit: str,
    generation: Optional[int],
    parent_generation: Optional[int],
    ttl_seconds: int = 3600,
    now: Optional[int] = None,
    nonce: Optional[str] = None,
    authorization_id: Optional[str] = None,
) -> Dict[str, Any]:
    now_i = _now() if now is None else int(now)
    _require(isinstance(ttl_seconds, int) and ttl_seconds > 0, "bad_ttl")
    body = {
        "schema": SCHEMA,
        "authorization_id": authorization_id or uuid.uuid4().hex,
        "nonce": nonce or uuid.uuid4().hex + uuid.uuid4().hex,
        "issued_by": issued_by,
        "issued_at": now_i,
        "expires_at": now_i + ttl_seconds,
        "action": action,
        "scope": {
            "candidate_id": candidate_id,
            "candidate_code_sha256": candidate_code_sha256,
            "task_spec_sha256": task_spec_sha256,
            "policy_sha256": policy_sha256,
            "repo": repo,
            "commit": commit,
            "generation": generation,
            "parent_generation": parent_generation,
        },
        "status": "ISSUED",
    }
    _require(action in ACTIONS, "bad_action")
    body["authorization_hash"] = authorization_hash(body)
    return _validate_shape(body)


def validate_authorization(
    auth: Dict[str, Any],
    *,
    action: str,
    candidate_id: str,
    candidate_code_sha256: str,
    task_spec_sha256: str,
    policy_sha256: str,
    repo: str,
    commit: str,
    generation: Optional[int],
    parent_generation: Optional[int],
    now: Optional[int] = None,
    max_clock_skew_seconds: int = 5,
) -> Dict[str, Any]:
    a = _validate_shape(auth)
    now_i = _now() if now is None else int(now)
    _require(_is_finite_int(max_clock_skew_seconds) and max_clock_skew_seconds >= 0, "bad_clock_skew")
    _require(a["action"] == action, "action_mismatch")
    _require(a["status"] == "ISSUED", f"not_issued:{a['status']}")
    _require(a["issued_at"] <= now_i + max_clock_skew_seconds, "issued_in_future")
    _require(now_i <= a["expires_at"], "expired")
    scope = a["scope"]
    checks = {
        "candidate_id": candidate_id,
        "candidate_code_sha256": candidate_code_sha256,
        "task_spec_sha256": task_spec_sha256,
        "policy_sha256": policy_sha256,
        "repo": repo,
        "commit": commit,
        "generation": generation,
        "parent_generation": parent_generation,
    }
    for k, v in checks.items():
        _require(scope.get(k) == v, f"scope_mismatch:{k}")
    return a


class AuthorizationLedger:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.path), timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=FULL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS authorizations (
                    authorization_id TEXT PRIMARY KEY,
                    nonce TEXT NOT NULL UNIQUE,
                    action TEXT NOT NULL,
                    status TEXT NOT NULL,
                    issued_by TEXT NOT NULL,
                    issued_at INTEGER NOT NULL,
                    expires_at INTEGER NOT NULL,
                    scope_json TEXT NOT NULL,
                    auth_hash TEXT NOT NULL UNIQUE,
                    auth_json TEXT NOT NULL,
                    created_at INTEGER NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS consumption (
                    authorization_id TEXT PRIMARY KEY,
                    consumed_at INTEGER NOT NULL,
                    consumed_by TEXT NOT NULL,
                    execution_id TEXT NOT NULL,
                    transition TEXT NOT NULL,
                    result_status TEXT NOT NULL,
                    FOREIGN KEY(authorization_id) REFERENCES authorizations(authorization_id)
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS transitions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    authorization_id TEXT NOT NULL,
                    transition TEXT NOT NULL,
                    status TEXT NOT NULL,
                    detail TEXT,
                    ts INTEGER NOT NULL
                )
                """
            )
            conn.commit()

    def register(self, auth: Dict[str, Any]) -> Dict[str, Any]:
        a = _validate_shape(auth)
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                conn.execute(
                    """INSERT INTO authorizations
                    (authorization_id, nonce, action, status, issued_by, issued_at, expires_at, scope_json, auth_hash, auth_json, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (
                        a["authorization_id"], a["nonce"], a["action"], a["status"], a["issued_by"],
                        a["issued_at"], a["expires_at"], json.dumps(a["scope"], sort_keys=True),
                        a["authorization_hash"], json.dumps(a, sort_keys=True), _now(),
                    ),
                )
                conn.execute(
                    "INSERT INTO transitions (authorization_id, transition, status, detail, ts) VALUES (?,?,?,?,?)",
                    (a["authorization_id"], "REGISTER", "OK", None, _now()),
                )
                conn.commit()
            except sqlite3.IntegrityError as e:
                conn.rollback()
                raise AuthorizationError(f"authorization_not_unique:{e}") from e
        return a

    def get(self, authorization_id: str) -> Optional[Dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute("SELECT auth_json, status FROM authorizations WHERE authorization_id=?", (authorization_id,)).fetchone()
            if not row:
                return None
            auth = json.loads(row["auth_json"])
            auth["status"] = row["status"]
            return auth

    def consume(
        self,
        auth: Dict[str, Any],
        *,
        action: str,
        candidate_id: str,
        candidate_code_sha256: str,
        task_spec_sha256: str,
        policy_sha256: str,
        repo: str,
        commit: str,
        generation: Optional[int],
        parent_generation: Optional[int],
        execution_id: str,
        consumed_by: str,
        now: Optional[int] = None,
    ) -> Dict[str, Any]:
        # validate shape/binding before transaction
        a = validate_authorization(
            auth, action=action, candidate_id=candidate_id, candidate_code_sha256=candidate_code_sha256,
            task_spec_sha256=task_spec_sha256, policy_sha256=policy_sha256, repo=repo, commit=commit,
            generation=generation, parent_generation=parent_generation, now=now,
        )
        now_i = _now() if now is None else int(now)
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT status, auth_hash, nonce, expires_at FROM authorizations WHERE authorization_id=?", (a["authorization_id"],)).fetchone()
            if row is None:
                # register-then-consume atomically if caller presented a valid unregistered auth
                try:
                    conn.execute(
                        """INSERT INTO authorizations
                        (authorization_id, nonce, action, status, issued_by, issued_at, expires_at, scope_json, auth_hash, auth_json, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (
                            a["authorization_id"], a["nonce"], a["action"], "ISSUED", a["issued_by"],
                            a["issued_at"], a["expires_at"], json.dumps(a["scope"], sort_keys=True),
                            a["authorization_hash"], json.dumps(a, sort_keys=True), now_i,
                        ),
                    )
                except sqlite3.IntegrityError as e:
                    conn.rollback()
                    raise AuthorizationError(f"authorization_not_unique:{e}") from e
                row = conn.execute("SELECT status, auth_hash, nonce, expires_at FROM authorizations WHERE authorization_id=?", (a["authorization_id"],)).fetchone()
            # Recheck under transaction
            if row["auth_hash"] != a["authorization_hash"]:
                conn.execute("INSERT INTO transitions (authorization_id, transition, status, detail, ts) VALUES (?,?,?,?,?)",
                             (a["authorization_id"], "CONSUME", "REJECTED", "auth_hash_mismatch", now_i))
                conn.commit()
                raise AuthorizationError("auth_hash_mismatch")
            if row["nonce"] != a["nonce"]:
                conn.execute("INSERT INTO transitions (authorization_id, transition, status, detail, ts) VALUES (?,?,?,?,?)",
                             (a["authorization_id"], "CONSUME", "REJECTED", "nonce_mismatch", now_i))
                conn.commit()
                raise AuthorizationError("nonce_mismatch")
            if row["status"] != "ISSUED":
                conn.execute("INSERT INTO transitions (authorization_id, transition, status, detail, ts) VALUES (?,?,?,?,?)",
                             (a["authorization_id"], "CONSUME", "REJECTED", f"not_issued:{row['status']}", now_i))
                conn.commit()
                raise AuthorizationError(f"not_issued:{row['status']}")
            if now_i > int(row["expires_at"]):
                conn.execute("UPDATE authorizations SET status='EXPIRED' WHERE authorization_id=?", (a["authorization_id"],))
                conn.execute("INSERT INTO transitions (authorization_id, transition, status, detail, ts) VALUES (?,?,?,?,?)",
                             (a["authorization_id"], "CONSUME", "REJECTED", "expired", now_i))
                conn.commit()
                raise AuthorizationError("expired")
            try:
                conn.execute(
                    "INSERT INTO consumption (authorization_id, consumed_at, consumed_by, execution_id, transition, result_status) VALUES (?,?,?,?,?,?)",
                    (a["authorization_id"], now_i, consumed_by, execution_id, action, "CONSUMED"),
                )
                conn.execute("UPDATE authorizations SET status='CONSUMED' WHERE authorization_id=? AND status='ISSUED'", (a["authorization_id"],))
                changed = conn.execute("SELECT changes()").fetchone()[0]
                if changed != 1:
                    conn.rollback()
                    raise AuthorizationError("consume_conflict")
                conn.execute("INSERT INTO transitions (authorization_id, transition, status, detail, ts) VALUES (?,?,?,?,?)",
                             (a["authorization_id"], "CONSUME", "OK", execution_id, now_i))
                conn.commit()
            except sqlite3.IntegrityError as e:
                conn.rollback()
                raise AuthorizationError(f"already_consumed:{e}") from e
        return {"authorization_id": a["authorization_id"], "status": "CONSUMED", "execution_id": execution_id, "consumed_at": now_i}

    def mark_revoked(self, authorization_id: str, *, reason: str, actor: str) -> None:
        now_i = _now()
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT status FROM authorizations WHERE authorization_id=?", (authorization_id,)).fetchone()
            if row is None:
                conn.rollback()
                raise AuthorizationError("unknown_authorization")
            if row["status"] == "CONSUMED":
                conn.rollback()
                raise AuthorizationError("cannot_revoke_consumed")
            conn.execute("UPDATE authorizations SET status='REVOKED' WHERE authorization_id=?", (authorization_id,))
            conn.execute("INSERT INTO transitions (authorization_id, transition, status, detail, ts) VALUES (?,?,?,?,?)",
                         (authorization_id, "REVOKE", "OK", f"{actor}:{reason}", now_i))
            conn.commit()

    def _ensure_adoptions_table(self, conn) -> None:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS adoptions (
                adoption_id TEXT PRIMARY KEY,
                receipt_hash TEXT NOT NULL UNIQUE,
                authorization_id TEXT NOT NULL UNIQUE,
                candidate_id TEXT NOT NULL,
                candidate_code_sha256 TEXT NOT NULL,
                task_spec_sha256 TEXT NOT NULL,
                policy_sha256 TEXT NOT NULL,
                generation TEXT,
                parent_generation TEXT,
                status TEXT NOT NULL,
                committed_at INTEGER NOT NULL,
                payload_json TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS adoption_transitions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                adoption_id TEXT,
                receipt_hash TEXT,
                state TEXT NOT NULL,
                detail TEXT,
                ts INTEGER NOT NULL
            )
        """)

    def commit_verified_adoption(self, *, adoption_authorization: Dict[str, Any], receipt: Dict[str, Any],
                                 candidate_id: str, candidate_code_sha256: str, task_spec_sha256: str,
                                 policy_sha256: str, generation: Any, parent_generation: Any,
                                 repo: str, commit: str, decision: Dict[str, Any]) -> Dict[str, Any]:
        """Single-DB atomic: verify consumed adoption auth + verified receipt, then record adoption."""
        if not isinstance(receipt, dict):
            raise AdoptionError("receipt_not_object")
        receipt_hash = receipt.get("receipt_hash")
        if not isinstance(receipt_hash, str) or len(receipt_hash) != 64:
            raise AdoptionError("bad_receipt_hash")
        body = dict(receipt); body.pop("signature", None); claimed = body.pop("receipt_hash", None)
        if claimed != receipt_hash or _sha256(body) != receipt_hash:
            raise AdoptionError("receipt_hash_mismatch")
        cand = receipt.get("candidate") or {}
        task = receipt.get("task") or {}
        pol = receipt.get("policy") or {}
        if cand.get("id") != candidate_id: raise AdoptionError("receipt_candidate_mismatch")
        if cand.get("code_sha256") and cand.get("code_sha256") != candidate_code_sha256: raise AdoptionError("receipt_code_hash_mismatch")
        if task.get("task_spec_sha256") and task.get("task_spec_sha256") != task_spec_sha256: raise AdoptionError("receipt_task_mismatch")
        if pol.get("sha256") and pol.get("sha256") != policy_sha256: raise AdoptionError("receipt_policy_mismatch")
        if receipt.get("generation") != generation or receipt.get("parent_generation") != parent_generation: raise AdoptionError("receipt_generation_mismatch")
        auth = _validate_shape(adoption_authorization)
        if auth.get("action") != "ADOPT_CANDIDATE": raise AdoptionError("wrong_action")
        scope = auth.get("scope") or {}
        checks = {"candidate_id":candidate_id,"candidate_code_sha256":candidate_code_sha256,"task_spec_sha256":task_spec_sha256,
                  "policy_sha256":policy_sha256,"repo":repo,"commit":commit,"generation":generation,"parent_generation":parent_generation}
        for k,v in checks.items():
            if scope.get(k) != v: raise AdoptionError(f"scope_mismatch:{k}")
        now_i = _now()
        adoption_id = "adoption-" + _sha256({"auth":auth["authorization_id"],"receipt":receipt_hash,"cand":candidate_id,"gen":generation,"parent":parent_generation})[:24]
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            self._ensure_adoptions_table(conn)
            conn.execute("INSERT INTO adoption_transitions (adoption_id,receipt_hash,state,detail,ts) VALUES (?,?,?,?,?)",
                         (adoption_id, receipt_hash, "RECEIPT_VERIFIED", "binding_validated", now_i))
            row = conn.execute("SELECT status, auth_hash FROM authorizations WHERE authorization_id=?", (auth["authorization_id"],)).fetchone()
            if row is None:
                conn.execute("INSERT INTO adoption_transitions (adoption_id,receipt_hash,state,detail,ts) VALUES (?,?,?,?,?)",
                             (adoption_id, receipt_hash, "REJECTED", "authorization_not_registered", now_i))
                conn.rollback(); raise AdoptionError("authorization_not_registered")
            if row["auth_hash"] != auth["authorization_hash"]:
                conn.execute("INSERT INTO adoption_transitions (adoption_id,receipt_hash,state,detail,ts) VALUES (?,?,?,?,?)",
                             (adoption_id, receipt_hash, "REJECTED", "auth_hash_mismatch", now_i))
                conn.rollback(); raise AdoptionError("auth_hash_mismatch")
            if row["status"] != "CONSUMED":
                conn.execute("INSERT INTO adoption_transitions (adoption_id,receipt_hash,state,detail,ts) VALUES (?,?,?,?,?)",
                             (adoption_id, receipt_hash, "REJECTED", f"authorization_not_consumed:{row['status']}", now_i))
                conn.rollback(); raise AdoptionError(f"authorization_not_consumed:{row['status']}")
            conn.execute("INSERT INTO adoption_transitions (adoption_id,receipt_hash,state,detail,ts) VALUES (?,?,?,?,?)",
                         (adoption_id, receipt_hash, "ADOPTION_PENDING", "auth_consumed_verified", now_i))
            try:
                conn.execute("""INSERT INTO adoptions
                    (adoption_id,receipt_hash,authorization_id,candidate_id,candidate_code_sha256,task_spec_sha256,policy_sha256,generation,parent_generation,status,committed_at,payload_json)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (adoption_id, receipt_hash, auth["authorization_id"], candidate_id, candidate_code_sha256, task_spec_sha256, policy_sha256,
                     json.dumps(generation), json.dumps(parent_generation), "ADOPTION_COMMITTED", now_i, json.dumps(decision, sort_keys=True, default=str)))
                conn.execute("INSERT INTO adoption_transitions (adoption_id,receipt_hash,state,detail,ts) VALUES (?,?,?,?,?)",
                             (adoption_id, receipt_hash, "ADOPTION_COMMITTED", "committed", now_i))
                conn.execute("INSERT INTO transitions (authorization_id, transition, status, detail, ts) VALUES (?,?,?,?,?)",
                             (auth["authorization_id"], "ADOPTION_COMMIT", "OK", adoption_id, now_i))
                conn.commit()
            except sqlite3.IntegrityError as e:
                conn.execute("INSERT INTO adoption_transitions (adoption_id,receipt_hash,state,detail,ts) VALUES (?,?,?,?,?)",
                             (adoption_id, receipt_hash, "REJECTED", f"duplicate_or_conflict:{e}", now_i))
                conn.rollback(); raise AdoptionError(f"duplicate_or_conflict:{e}") from e
        return {"adoption_id": adoption_id, "status": "ADOPTION_COMMITTED", "receipt_hash": receipt_hash}


def consume_adoption_authorization(
    *,
    ledger: AuthorizationLedger,
    authorization: Dict[str, Any],
    candidate_id: str,
    candidate_code_sha256: str,
    task_spec_sha256: str,
    policy_sha256: str,
    repo: str,
    commit: str,
    generation: Optional[int],
    parent_generation: Optional[int],
    execution_id: str,
    consumed_by: str = "run_generation.adoption",
    now: Optional[int] = None,
) -> Dict[str, Any]:
    return ledger.consume(
        authorization,
        action="ADOPT_CANDIDATE",
        candidate_id=candidate_id,
        candidate_code_sha256=candidate_code_sha256,
        task_spec_sha256=task_spec_sha256,
        policy_sha256=policy_sha256,
        repo=repo,
        commit=commit,
        generation=generation,
        parent_generation=parent_generation,
        execution_id=execution_id,
        consumed_by=consumed_by,
        now=now,
    )


class ReceiptReplayError(ValueError):
    pass


class ReceiptLedger:
    """Durable receipt replay/dup ledger (local). Not an external trust anchor."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.path), timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=FULL")
        return conn

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS receipts (
                    receipt_hash TEXT PRIMARY KEY,
                    receipt_id TEXT,
                    candidate_id TEXT,
                    task_spec_sha256 TEXT,
                    policy_sha256 TEXT,
                    generation TEXT,
                    parent_generation TEXT,
                    authorization_id TEXT,
                    status TEXT NOT NULL,
                    recorded_at INTEGER NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS receipt_transitions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    receipt_hash TEXT NOT NULL,
                    transition TEXT NOT NULL,
                    status TEXT NOT NULL,
                    detail TEXT,
                    ts INTEGER NOT NULL
                )
                """
            )
            conn.commit()

    def record(self, receipt: Dict[str, Any], *, status: str = "VERIFIED") -> Dict[str, Any]:
        if not isinstance(receipt, dict):
            raise ReceiptReplayError("receipt_not_object")
        rh = receipt.get("receipt_hash")
        if not isinstance(rh, str) or len(rh) != 64:
            raise ReceiptReplayError("bad_receipt_hash")
        cand = receipt.get("candidate") or {}
        task = receipt.get("task") or {}
        pol = receipt.get("policy") or {}
        auth_ctx = ((receipt.get("execution") or {}).get("authorization") or {})
        row = {
            "receipt_hash": rh,
            "receipt_id": receipt.get("receipt_id"),
            "candidate_id": cand.get("id"),
            "task_spec_sha256": task.get("task_spec_sha256"),
            "policy_sha256": pol.get("sha256") or pol.get("policy_sha256"),
            "generation": json.dumps(receipt.get("generation")),
            "parent_generation": json.dumps(receipt.get("parent_generation")),
            "authorization_id": auth_ctx.get("authorization_id"),
            "status": status,
            "recorded_at": _now(),
            "payload_json": json.dumps(receipt, sort_keys=True),
        }
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            existing = conn.execute("SELECT receipt_hash, status FROM receipts WHERE receipt_hash=?", (rh,)).fetchone()
            if existing:
                conn.execute("INSERT INTO receipt_transitions(receipt_hash,transition,status,detail,ts) VALUES (?,?,?,?,?)",
                             (rh, "RECORD", "REJECTED", f"duplicate:{existing['status']}", _now()))
                conn.commit()
                raise ReceiptReplayError("duplicate_receipt")
            conn.execute(
                """INSERT INTO receipts(receipt_hash,receipt_id,candidate_id,task_spec_sha256,policy_sha256,generation,parent_generation,authorization_id,status,recorded_at,payload_json)
                   VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
                (row["receipt_hash"], row["receipt_id"], row["candidate_id"], row["task_spec_sha256"], row["policy_sha256"],
                 row["generation"], row["parent_generation"], row["authorization_id"], row["status"], row["recorded_at"], row["payload_json"]),
            )
            conn.execute("INSERT INTO receipt_transitions(receipt_hash,transition,status,detail,ts) VALUES (?,?,?,?,?)",
                         (rh, "RECORD", "OK", status, _now()))
            conn.commit()
        return {"receipt_hash": rh, "status": status}

    def check(self, receipt_hash: str) -> Optional[Dict[str, Any]]:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM receipts WHERE receipt_hash=?", (receipt_hash,)).fetchone()
            return dict(row) if row else None


def issue_local_dev_authorization(
    *,
    ledger: AuthorizationLedger,
    action: str,
    candidate_id: str,
    candidate_code_sha256: str,
    task_spec_sha256: str,
    policy_sha256: str,
    repo: str,
    commit: str,
    generation: Optional[int],
    parent_generation: Optional[int],
    issued_by: str = "local-dev-auto",
    ttl_seconds: int = 3600,
) -> Dict[str, Any]:
    """Issue and register a local-dev authorization.

    WARNING: local-dev issuer only. Not CAIN governance. Not MCPGate. Not independent approval.
    """
    auth = issue_authorization(
        issued_by=issued_by,
        action=action,
        candidate_id=candidate_id,
        candidate_code_sha256=candidate_code_sha256,
        task_spec_sha256=task_spec_sha256,
        policy_sha256=policy_sha256,
        repo=repo,
        commit=commit,
        generation=generation,
        parent_generation=parent_generation,
        ttl_seconds=ttl_seconds,
    )
    ledger.register(auth)
    return auth


class AdoptionError(ValueError):
    pass


class AdoptionLedger:
    """Durable receipt-to-adoption binding ledger (local)."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _conn(self):
        conn = sqlite3.connect(str(self.path), timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=FULL")
        return conn

    def _init_db(self):
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS adoptions (
                    adoption_id TEXT PRIMARY KEY,
                    receipt_hash TEXT NOT NULL UNIQUE,
                    authorization_id TEXT NOT NULL UNIQUE,
                    candidate_id TEXT NOT NULL,
                    candidate_code_sha256 TEXT NOT NULL,
                    task_spec_sha256 TEXT NOT NULL,
                    policy_sha256 TEXT NOT NULL,
                    generation TEXT,
                    parent_generation TEXT,
                    status TEXT NOT NULL,
                    committed_at INTEGER NOT NULL,
                    payload_json TEXT NOT NULL
                )
            """)
            conn.commit()

    def commit_adoption(self, *, adoption_id: str, receipt_hash: str, authorization_id: str,
                        candidate_id: str, candidate_code_sha256: str, task_spec_sha256: str,
                        policy_sha256: str, generation: Any, parent_generation: Any,
                        decision: Dict[str, Any]) -> Dict[str, Any]:
        for k,v in [("adoption_id",adoption_id),("receipt_hash",receipt_hash),("authorization_id",authorization_id),
                    ("candidate_id",candidate_id),("candidate_code_sha256",candidate_code_sha256),
                    ("task_spec_sha256",task_spec_sha256),("policy_sha256",policy_sha256)]:
            if not isinstance(v,str) or not v:
                raise AdoptionError(f"bad:{k}")
        if not isinstance(decision, dict):
            raise AdoptionError("bad_decision")
        row = (adoption_id, receipt_hash, authorization_id, candidate_id, candidate_code_sha256,
               task_spec_sha256, policy_sha256, json.dumps(generation), json.dumps(parent_generation),
               "ADOPTION_COMMITTED", _now(), json.dumps(decision, sort_keys=True, default=str))
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                conn.execute("""INSERT INTO adoptions
                    (adoption_id,receipt_hash,authorization_id,candidate_id,candidate_code_sha256,task_spec_sha256,policy_sha256,generation,parent_generation,status,committed_at,payload_json)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""", row)
                conn.commit()
            except sqlite3.IntegrityError as e:
                conn.rollback()
                raise AdoptionError(f"duplicate_or_conflict:{e}") from e
        return {"adoption_id": adoption_id, "status": "ADOPTION_COMMITTED", "receipt_hash": receipt_hash}

    def mark_adoption_recovery_required(self, *, adoption_id: str, receipt_hash: str, detail: str) -> None:
        now_i=_now()
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            self._ensure_adoptions_table(conn)
            conn.execute("INSERT INTO adoption_transitions (adoption_id,receipt_hash,state,detail,ts) VALUES (?,?,?,?,?)",
                         (adoption_id, receipt_hash, "RECOVERY_REQUIRED", detail, now_i))
            conn.commit()

    def get_by_receipt(self, receipt_hash: str):
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM adoptions WHERE receipt_hash=?", (receipt_hash,)).fetchone()
            return dict(row) if row else None


def commit_verified_adoption_atomically(
    *,
    auth_ledger: AuthorizationLedger,
    adoption_ledger: AdoptionLedger,
    adoption_authorization: Dict[str, Any],
    receipt: Dict[str, Any],
    candidate_id: str,
    candidate_code_sha256: str,
    task_spec_sha256: str,
    policy_sha256: str,
    generation: Any,
    parent_generation: Any,
    repo: str,
    commit: str,
    decision: Dict[str, Any],
    now: Optional[int] = None,
) -> Dict[str, Any]:
    """Bind consumed adoption auth + verified receipt to adoption commit.

    Atomicity note: checks auth consumption in auth DB and commits adoption record in
    adoption DB in a coordinated fail-closed sequence. Not a single cross-file SQLite
    transaction; callers must treat partial failure as RECOVERY_REQUIRED.
    """
    if not isinstance(receipt, dict):
        raise AdoptionError("receipt_not_object")
    receipt_hash = receipt.get("receipt_hash")
    if not isinstance(receipt_hash, str) or len(receipt_hash) != 64:
        raise AdoptionError("bad_receipt_hash")
    # verify receipt hash binds content
    body = dict(receipt)
    body.pop("signature", None)
    claimed = body.pop("receipt_hash", None)
    if claimed != receipt_hash or _sha256(body) != receipt_hash:
        raise AdoptionError("receipt_hash_mismatch")
    # receipt must match bound scope
    cand = receipt.get("candidate") or {}
    task = receipt.get("task") or {}
    pol = receipt.get("policy") or {}
    if cand.get("id") != candidate_id:
        raise AdoptionError("receipt_candidate_mismatch")
    if cand.get("code_sha256") and cand.get("code_sha256") != candidate_code_sha256:
        raise AdoptionError("receipt_code_hash_mismatch")
    if task.get("task_spec_sha256") and task.get("task_spec_sha256") != task_spec_sha256:
        raise AdoptionError("receipt_task_mismatch")
    if pol.get("sha256") and pol.get("sha256") != policy_sha256:
        raise AdoptionError("receipt_policy_mismatch")
    if receipt.get("generation") != generation or receipt.get("parent_generation") != parent_generation:
        raise AdoptionError("receipt_generation_mismatch")

    # ensure auth is valid for this adoption and is consumed/consumable
    auth = _validate_shape(adoption_authorization)
    if auth.get("action") != "ADOPT_CANDIDATE":
        raise AdoptionError("wrong_action")
    scope = auth.get("scope") or {}
    checks = {"candidate_id": candidate_id, "candidate_code_sha256": candidate_code_sha256,
              "task_spec_sha256": task_spec_sha256, "policy_sha256": policy_sha256,
              "repo": repo, "commit": commit, "generation": generation, "parent_generation": parent_generation}
    for k,v in checks.items():
        if scope.get(k) != v:
            raise AdoptionError(f"scope_mismatch:{k}")
    # auth must already be consumed (execution/consumption happens before adoption)
    stored = auth_ledger.get(auth["authorization_id"])
    if stored is None:
        raise AdoptionError("authorization_not_registered")
    if stored.get("status") != "CONSUMED":
        raise AdoptionError(f"authorization_not_consumed:{stored.get('status')}")

    adoption_id = "adoption-" + _sha256({"auth":auth["authorization_id"],"receipt":receipt_hash,"cand":candidate_id,"gen":generation,"parent":parent_generation})[:24]
    return adoption_ledger.commit_adoption(
        adoption_id=adoption_id,
        receipt_hash=receipt_hash,
        authorization_id=auth["authorization_id"],
        candidate_id=candidate_id,
        candidate_code_sha256=candidate_code_sha256,
        task_spec_sha256=task_spec_sha256,
        policy_sha256=policy_sha256,
        generation=generation,
        parent_generation=parent_generation,
        decision=decision,
    )
