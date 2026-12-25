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


def require_local_development() -> None:
    if os.environ.get("RSIX_PRODUCTION_MODE") == "1":
        _require(os.environ.get("RSIX_LOCAL_DEV_AUTOAUTH") != "1", "production_mode_rejects_local_dev_autoauth")
        raise AuthorizationError("no_trusted_production_authority")
    _require(os.environ.get("RSIX_AUTHORITY") == "local-development",
             "no_trusted_production_authority")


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
        self._readonly = False
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    @classmethod
    def open_readonly(cls, path):
        ledger = cls.__new__(cls)
        ledger.path = Path(path).resolve(strict=True)
        ledger._readonly = True
        return ledger

    def _conn(self) -> sqlite3.Connection:
        target = self.path.as_uri() + "?mode=ro" if self._readonly else str(self.path)
        conn = sqlite3.connect(target, uri=self._readonly, timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        if self._readonly:
            return conn
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=FULL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_db(self) -> None:
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("""
                CREATE TABLE IF NOT EXISTS verified_executions (
                    execution_id TEXT PRIMARY KEY, authorization_id TEXT NOT NULL UNIQUE,
                    receipt_id TEXT NOT NULL UNIQUE, receipt_hash TEXT NOT NULL UNIQUE,
                    receipt_json TEXT NOT NULL, persisted_at INTEGER NOT NULL,
                    verified_at INTEGER, verifier_sha256 TEXT,
                    CHECK ((verified_at IS NULL) = (verifier_sha256 IS NULL)),
                    FOREIGN KEY (authorization_id) REFERENCES consumption(authorization_id)
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS committed_adoptions (
                    run_id TEXT NOT NULL, generation INTEGER NOT NULL,
                    proposal_sha256 TEXT NOT NULL UNIQUE, receipt_id TEXT NOT NULL UNIQUE,
                    authorization_id TEXT NOT NULL UNIQUE, proposal_json TEXT NOT NULL,
                    committed_at INTEGER NOT NULL,
                    PRIMARY KEY (run_id, generation),
                    FOREIGN KEY (receipt_id) REFERENCES verified_executions(receipt_id),
                    FOREIGN KEY (authorization_id) REFERENCES consumption(authorization_id)
                )
            """)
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
        _require(action != "ADOPT_CANDIDATE", "adoption_requires_verified_proposal")
        return self._consume(
            auth, action=action, candidate_id=candidate_id, candidate_code_sha256=candidate_code_sha256,
            task_spec_sha256=task_spec_sha256, policy_sha256=policy_sha256, repo=repo, commit=commit,
            generation=generation, parent_generation=parent_generation, execution_id=execution_id,
            consumed_by=consumed_by, now=now,
        )

    def _consume(self, auth, *, action, execution_id, consumed_by, now=None, adoption=None, **scope):
        # validate shape/binding before transaction
        a = validate_authorization(
            auth, action=action, now=now, **scope,
        )
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            now_i = _now() if now is None else int(now)
            row = conn.execute("SELECT * FROM authorizations WHERE authorization_id=?", (a["authorization_id"],)).fetchone()
            _require(row is not None, "authorization_not_registered")
            _require(json.loads(row["auth_json"]) == a and json.loads(row["scope_json"]) == scope
                     and all(row[key] == a[key] for key in ("action", "issued_by", "issued_at", "expires_at")),
                     "authorization_record_mismatch")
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
                if adoption is not None:
                    self._commit_verified_adoption(conn, a, adoption)
                conn.commit()
            except sqlite3.IntegrityError as e:
                conn.rollback()
                raise AuthorizationError(f"already_consumed:{e}") from e
        return {"authorization_id": a["authorization_id"], "status": "CONSUMED", "execution_id": execution_id, "consumed_at": now_i}

    @staticmethod
    def _verify_execution(conn, receipt):
        from verification import receipt_verifier

        result = receipt_verifier.verify_receipt(receipt, signing_key=os.environ.get("RSIX_RECEIPT_SIGNING_KEY"))
        isolation = receipt["isolation"]
        controls = isolation["controls"]
        _require(result["ok"] and not receipt.get("rejection_reason")
                 and isolation["satisfies_required"] is True
                 and isolation["required_profile"] == isolation["actual_profile"] == "OS_ISOLATED_UNPRIVILEGED_SECCOMP"
                 and controls["bwrap_used"] is True and controls["seccomp"]["applied"] is True
                 and controls["worker_uid"] == controls["worker_gid"] == 65534
                 and receipt["execution"]["n_failures"] == 0
                 and receipt["execution"]["n_evals"] == receipt["task"]["n_tasks"] * len(receipt["task"]["seeds"])
                 and receipt["execution"]["n_evals"] > 0, "execution_not_verified")
        ctx = receipt["execution"]["authorization"]
        row = conn.execute("""
            SELECT a.*, c.execution_id, c.transition, c.result_status
            FROM authorizations a JOIN consumption c USING (authorization_id)
            WHERE a.authorization_id=?
        """, (ctx["authorization_id"],)).fetchone()
        _require(row is not None, "execution_record_missing")
        auth = _validate_shape(json.loads(row["auth_json"]))
        _require(row["status"] == row["result_status"] == "CONSUMED"
                 and row["action"] == row["transition"] == auth["action"] == "EXECUTE_PROGRAM_CANDIDATE"
                 and row["execution_id"] == ctx["execution_id"]
                 and row["nonce"] == auth["nonce"] == ctx["nonce"]
                 and row["auth_hash"] == auth["authorization_hash"] == ctx["authorization_hash"],
                 "execution_authorization_mismatch")
        scope = {
            "candidate_id": receipt["candidate"]["id"],
            "candidate_code_sha256": receipt["candidate"]["code_sha256"],
            "task_spec_sha256": receipt["task"]["task_spec_sha256"],
            "policy_sha256": receipt["policy"]["sha256"],
            "repo": ctx["repo"], "commit": receipt["evaluator_commit"],
            "generation": receipt["generation"], "parent_generation": receipt["parent_generation"],
        }
        _require(scope == auth["scope"] == json.loads(row["scope_json"]), "execution_scope_mismatch")
        return hashlib.sha256(Path(receipt_verifier.__file__).read_bytes()).hexdigest()

    def _persist_execution_receipt(self, receipt):
        require_local_development()
        ctx = receipt["execution"]["authorization"]
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT execution_id, transition FROM consumption WHERE authorization_id=?",
                               (ctx["authorization_id"],)).fetchone()
            _require(row is not None and row["execution_id"] == ctx["execution_id"]
                     and row["transition"] == "EXECUTE_PROGRAM_CANDIDATE", "execution_record_missing")
            conn.execute("INSERT INTO verified_executions VALUES (?, ?, ?, ?, ?, ?, NULL, NULL)", (
                ctx["execution_id"], ctx["authorization_id"], receipt["receipt_id"],
                receipt["receipt_hash"], _canon(receipt).decode(), _now()))
            conn.commit()

    def verify_persisted_execution(self, receipt_id):
        require_local_development()
        with self._conn() as conn:
            conn.execute("BEGIN IMMEDIATE")
            row = conn.execute("SELECT * FROM verified_executions WHERE receipt_id=?", (receipt_id,)).fetchone()
            _require(row is not None, "execution_receipt_missing")
            receipt = json.loads(row["receipt_json"])
            verifier = self._verify_execution(conn, receipt)
            self._match_verified_execution(conn, row, receipt, verifier=verifier, pending=True)
            if row["verified_at"] is None:
                conn.execute("UPDATE verified_executions SET verified_at=?, verifier_sha256=? WHERE receipt_id=?",
                             (_now(), verifier, receipt_id))
            conn.commit()

    def execution_state(self, authorization_id):
        with self._conn() as conn:
            auth = conn.execute("SELECT status, action FROM authorizations WHERE authorization_id=?",
                                (authorization_id,)).fetchone()
            _require(auth is not None and auth["action"] == "EXECUTE_PROGRAM_CANDIDATE",
                     "execution_record_missing")
            if auth["status"] != "CONSUMED":
                return auth["status"]
            row = conn.execute("SELECT * FROM verified_executions WHERE authorization_id=?",
                               (authorization_id,)).fetchone()
            if row is None:
                return "OUTCOME_UNKNOWN"
            receipt = json.loads(row["receipt_json"])
            if row["verified_at"] is None and row["verifier_sha256"] is None:
                return "RECEIPT_PERSISTED"
            self._match_verified_execution(conn, row, receipt)
            return "VERIFIED"

    def _match_verified_execution(self, conn, row, receipt, *, verifier=None, pending=False):
        verifier = verifier or self._verify_execution(conn, receipt)
        verified = row["verified_at"] is not None and row["verifier_sha256"] == verifier
        _require(row is not None and row["receipt_hash"] == receipt["receipt_hash"]
                 and row["receipt_id"] == receipt["receipt_id"]
                 and row["execution_id"] == receipt["execution"]["authorization"]["execution_id"]
                 and row["authorization_id"] == receipt["execution"]["authorization"]["authorization_id"]
                 and (verified or (pending and row["verified_at"] is None and row["verifier_sha256"] is None)),
                 "verified_execution_record_mismatch")

    def commit_adoption(self, authorization, proposal):
        require_local_development()
        digest = _sha256(proposal)
        mechanism, policy = proposal["mechanism"], proposal["policy"]
        return self._consume(
            authorization, action="ADOPT_CANDIDATE", execution_id=digest, consumed_by="commit_adoption",
            candidate_id=mechanism["id"], candidate_code_sha256=hashlib.sha256(mechanism["code"].encode()).hexdigest(),
            task_spec_sha256=digest, policy_sha256=_sha256(policy), repo=proposal["repo"], commit=proposal["commit"],
            generation=proposal["generation"], parent_generation=proposal["parent_generation"], adoption=proposal,
        )

    def _check_adoption_binding(self, conn, auth, proposal):
        row = conn.execute("SELECT * FROM verified_executions WHERE receipt_id=?",
                           (proposal["receipt_id"],)).fetchone()
        _require(row is not None, "verified_execution_record_missing")
        receipt = json.loads(row["receipt_json"])
        self._match_verified_execution(conn, row, receipt)
        scope = auth["scope"]
        mechanism = proposal["mechanism"]
        _require(proposal["schema"] == "rsix.adoption_proposal.v1" and bool(proposal["run_id"])
                 and type(proposal["generation"]) is int and proposal["generation"] >= 0
                 and proposal["parent_generation"] == (proposal["generation"] - 1 if proposal["generation"] else None)
                 and proposal["configuration_sha256"] == _sha256({"mechanism": mechanism, "policy": proposal["policy"]})
                 and receipt["receipt_hash"] == proposal["receipt_hash"]
                 and receipt["candidate"]["kind"] == mechanism["kind"] == "program"
                 and receipt["candidate"]["id"] == scope["candidate_id"]
                 and receipt["candidate"]["code_sha256"] == scope["candidate_code_sha256"]
                 and receipt["candidate"]["mechanism_sha256"] == _sha256({k: v for k, v in mechanism.items() if k != "code"})
                 and receipt["policy"]["sha256"] == scope["policy_sha256"]
                 and receipt["task"]["task_spec_sha256"] == proposal["evaluation_scope_sha256"]
                 and receipt["execution"]["authorization"]["repo"] == scope["repo"]
                 and receipt["evaluator_commit"] == receipt["worker_commit"] == scope["commit"]
                 and receipt["generation"] == scope["generation"]
                 and receipt["parent_generation"] == scope["parent_generation"], "adoption_receipt_mismatch")

    def _commit_verified_adoption(self, conn, auth, proposal):
        self._check_adoption_binding(conn, auth, proposal)
        prev = conn.execute("""
            SELECT generation, proposal_json, proposal_sha256 FROM committed_adoptions
            WHERE run_id=? ORDER BY generation DESC LIMIT 1
        """, (proposal["run_id"],)).fetchone()
        if prev is not None:
            previous = json.loads(prev["proposal_json"])
            _require(prev["generation"] < proposal["generation"], "adoption_generation_not_advancing")
            _require(_sha256(previous) == prev["proposal_sha256"]
                     and previous["configuration_sha256"] == proposal["previous_configuration_sha256"],
                     "previous_configuration_mismatch")
        _require(isinstance(proposal["previous_configuration_sha256"], str)
                 and len(proposal["previous_configuration_sha256"]) == 64, "previous_configuration_missing")
        conn.execute("INSERT INTO committed_adoptions VALUES (?, ?, ?, ?, ?, ?, ?)", (
            proposal["run_id"], proposal["generation"], auth["scope"]["task_spec_sha256"], proposal["receipt_id"],
            auth["authorization_id"], _canon(proposal).decode(), _now()))

    def committed_adoption(self, run_id, generation):
        with self._conn() as conn:
            conn.execute("BEGIN")
            row = conn.execute("""
                SELECT d.*, a.auth_json, a.auth_hash, a.status, a.nonce, c.execution_id, c.transition
                FROM committed_adoptions d LEFT JOIN authorizations a USING (authorization_id)
                LEFT JOIN consumption c USING (authorization_id)
                WHERE d.run_id=? AND d.generation=?
            """, (run_id, generation)).fetchone()
            if row is None:
                return None
            proposal = json.loads(row["proposal_json"])
            auth = _validate_shape(json.loads(row["auth_json"]))
            _require(_sha256(proposal) == row["proposal_sha256"] == row["execution_id"] == auth["scope"]["task_spec_sha256"]
                     and auth["authorization_id"] == row["authorization_id"]
                     and auth["authorization_hash"] == row["auth_hash"] and auth["nonce"] == row["nonce"]
                     and auth["action"] == row["transition"] == "ADOPT_CANDIDATE" and row["status"] == "CONSUMED"
                     and proposal["run_id"] == run_id and proposal["generation"] == generation
                     and proposal["receipt_id"] == row["receipt_id"], "adoption_record_mismatch")
            self._check_adoption_binding(conn, auth, proposal)
            return proposal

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
    require_local_development()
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


AdoptionError = AuthorizationError
AdoptionLedger = AuthorizationLedger
