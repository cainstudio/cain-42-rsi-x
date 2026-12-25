"""One durable ledger from authorization to adoption (standard library, SQLite).

    ISSUED genesis approval --initialize--> first incumbent, version 0    (one transaction)
    ISSUED approval --begin_execution--> CONSUMED + execution STARTED     (one transaction)
    STARTED --finish_execution--> COMPLETED or FAILED + receipt stored    (one transaction)
    STARTED, owner process gone --recover--> UNKNOWN                      (never retried on the same approval)
    receipt RECORDED --verify_receipt--> VERIFIED or REJECTED             (verifier and its hash are stored)
    ISSUED exam approval --open_exam--> exam seed drawn, attempt counted  (one transaction; rule paired_gate.v2)
    two VERIFIED receipts --propose_adoption--> PENDING                   (changes no configuration)
    PENDING + ISSUED adoption approval --commit_adoption--> COMMITTED:
        approval CONSUMED + receipts used + incumbent replaced            (one transaction)
    PENDING --reject_adoption, or its parent was replaced--> REJECTED     (final)

The database refuses other transitions itself, through constraints and triggers, also for plain SQL and for REPLACE.
Someone who can write the file can still drop the triggers or replace the file; compare the history head with a copy
kept elsewhere to notice that. An older copy of the file put back, in which used approvals are unused again, is
noticed by every process that has seen a newer history, and when the ledger is reopened with `expected_head`. A
production ledger is not reopened without it. The adoption rule for mechanisms is fixed when the ledger is created, and so is a random
ledger id: an approval signed for one ledger is refused by every other. When two proposals compete for the same parent, the first to commit wins and the other becomes REJECTED:stale_parent.

What this gives: each approval is consumed at most once and each adoption is committed at most once, also with
several processes and after a crash. What it does not give: exactly-once execution. A worker may have run before a
crash, and the ledger then says UNKNOWN.

Authority: a ledger is created either for local development, where this program approves itself, or for production,
where every approval needs an Ed25519 signature that this program can check but not make. Neither is a CAIN
governance service or MCPGate. Whoever can write the database file can replace it.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import secrets
import sqlite3
import subprocess
import sys
import tempfile
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Optional

SCHEMA = "rsix.authorization.v1"
PROPOSAL_SCHEMA = "rsix.adoption_proposal.v1"
LEDGER_VERSION = 6
EXECUTE, ADOPT, GENESIS = "EXECUTE_PROGRAM_CANDIDATE", "ADOPT_CANDIDATE", "SET_FIRST_CONFIGURATION"
EXAM = "OPEN_EXAM"
ACTIONS = {EXECUTE, ADOPT, GENESIS, EXAM}
EXAM_RULE = "paired_gate.v2"
EXAM_RULES = ("paired_gate.v2", "paired_gate.v3", "paired_gate.v4")   # v3: the Stage 20.33 task families; v4: search policies
RULES = ("mean_gain.v1", "paired_gate.v1", *EXAM_RULES)
STATUSES = {"ISSUED", "CONSUMED", "REVOKED", "EXPIRED"}
PROPOSAL_FIELDS = {"schema", "kind", "candidate", "candidate_sha256", "parent_sha256", "parent_version", "generation",
                   "parent_generation", "policy_sha256", "task_spec_sha256", "rule", "candidate_receipt", "parent_receipt"}
KINDS = {"MECHANISM", "POLICY", "SEARCH_MEMORY"}
LOCAL, PRODUCTION = "local-dev", "production"
ROOT = Path(__file__).resolve().parents[2]
VERIFIER = ROOT / "verification" / "receipt_verifier.py"
SCOPE_TEXT = ("candidate_id", "candidate_code_sha256", "task_spec_sha256", "policy_sha256", "repo", "commit")
SCOPE = {*SCOPE_TEXT, "generation", "parent_generation"}
HEX64 = re.compile(r"[0-9a-f]{64}")


class AuthorizationError(ValueError):
    pass


class ReceiptReplayError(AuthorizationError):
    pass


class ApprovalDenied(AuthorizationError):
    """The approver has not said yes. For an adoption this means: keep the incumbent."""


def _canon(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()


def _sha256(obj: Any) -> str:
    return hashlib.sha256(_canon(obj)).hexdigest()


def _now() -> int:
    return int(time.time())


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _require(cond: Any, msg: str) -> None:
    if not cond:
        raise AuthorizationError(msg)


def authorization_hash(auth_body: Dict[str, Any]) -> str:
    return _sha256(auth_body)


def candidate_hashes(config: Dict[str, Any]) -> tuple:
    """(code hash or None, hash of everything else), as written into receipts."""
    if config.get("kind") != "program":
        return None, _sha256(config)
    return hashlib.sha256((config.get("code") or "").encode()).hexdigest(), _sha256({k: v for k, v in config.items() if k != "code"})


def production_requested() -> bool:
    value = os.environ.get("RSIX_PRODUCTION_MODE", "0")
    _require(value in ("0", "1"), "bad_production_mode")  # a typo must not mean "development"
    return value == "1"


def _validate_shape(auth: Dict[str, Any]) -> Dict[str, Any]:
    _require(isinstance(auth, dict), "authorization_not_object")
    for k in ("schema", "authorization_id", "nonce", "issued_by", "issued_at", "expires_at",
              "action", "scope", "status", "authorization_hash"):
        _require(k in auth, f"missing:{k}")
    _require(auth["schema"] == SCHEMA, "bad_schema")
    for k in ("authorization_id", "nonce", "issued_by", "action", "status"):
        _require(isinstance(auth[k], str) and auth[k], f"bad:{k}")
    _require(auth["action"] in ACTIONS, "bad_action")
    _require(auth["status"] in STATUSES, "bad_status")
    for k in ("issued_at", "expires_at"):
        _require(_is_int(auth[k]) and auth[k] >= 0, f"bad:{k}")
    _require(auth["expires_at"] >= auth["issued_at"], "expiry_before_issue")
    scope = auth["scope"]
    _require(isinstance(scope, dict), "bad_scope")
    for k in sorted(SCOPE):
        _require(k in scope, f"missing:scope.{k}")
    _require(set(scope) <= SCOPE | {"proposal_sha256", "ledger_id"}, "unknown:scope")
    _require("ledger_id" not in scope or (isinstance(scope["ledger_id"], str) and scope["ledger_id"]), "bad:scope.ledger_id")
    for k in SCOPE_TEXT:
        _require(isinstance(scope[k], str) and scope[k], f"bad:scope.{k}")
    for k in ("generation", "parent_generation"):
        _require(scope[k] is None or _is_int(scope[k]), f"bad:scope.{k}")
    if "proposal_sha256" in scope:
        _require(isinstance(scope["proposal_sha256"], str) and HEX64.fullmatch(scope["proposal_sha256"]),
                 "bad:scope.proposal_sha256")
    body = {k: v for k, v in auth.items() if k not in ("authorization_hash", "signature")}
    _require(authorization_hash(body) == auth["authorization_hash"], "authorization_hash_mismatch")
    return auth


def issue_authorization(*, issued_by: str, action: str, ttl_seconds: int = 3600, now: Optional[int] = None,
                        nonce: Optional[str] = None, authorization_id: Optional[str] = None,
                        **scope: Any) -> Dict[str, Any]:
    """Build an approval. It has no effect until a ledger registers it."""
    now_i = _now() if now is None else int(now)
    _require(_is_int(ttl_seconds) and ttl_seconds > 0, "bad_ttl")
    body = {"schema": SCHEMA, "authorization_id": authorization_id or uuid.uuid4().hex,
            "nonce": nonce or uuid.uuid4().hex + uuid.uuid4().hex, "issued_by": issued_by, "issued_at": now_i,
            "expires_at": now_i + ttl_seconds, "action": action, "scope": scope, "status": "ISSUED"}
    body["authorization_hash"] = authorization_hash(body)
    return _validate_shape(body)


def validate_authorization(auth: Dict[str, Any], *, action: str, now: Optional[int] = None,
                           max_clock_skew_seconds: int = 5, **scope: Any) -> Dict[str, Any]:
    """Shape, time and scope. The ledger itself checks the ledger id, the signature and the first use."""
    a = _validate_shape(auth)
    now_i = _now() if now is None else int(now)
    _require(_is_int(max_clock_skew_seconds) and max_clock_skew_seconds >= 0, "bad_clock_skew")
    _require(a["action"] == action, "action_mismatch")
    _require(a["status"] == "ISSUED", f"not_issued:{a['status']}")
    _require(a["issued_at"] <= now_i + max_clock_skew_seconds, "issued_in_future")
    _require(now_i <= a["expires_at"], "expired")
    for k in sorted((set(a["scope"]) | set(scope)) - {"ledger_id"}):
        _require(k in scope and k in a["scope"] and a["scope"][k] == scope[k], f"scope_mismatch:{k}")
    return a


def verify_ed25519(public_key: str, message: bytes, signature_hex: str) -> bool:
    """Check a signature with the openssl program. False on any problem."""
    try:
        with tempfile.TemporaryDirectory() as tmp:
            paths = {n: Path(tmp) / n for n in ("key", "msg", "sig")}
            paths["key"].write_text(public_key)
            paths["msg"].write_bytes(message)
            paths["sig"].write_bytes(bytes.fromhex(signature_hex))
            return subprocess.run(["/usr/bin/openssl", "pkeyutl", "-verify", "-pubin", "-inkey", str(paths["key"]),
                                   "-rawin", "-in", str(paths["msg"]), "-sigfile", str(paths["sig"])],
                                  capture_output=True, timeout=10, env={"PATH": "/usr/bin:/bin"}).returncode == 0
    except (OSError, ValueError, TypeError, subprocess.SubprocessError):
        return False


def _process_identity(pid: int) -> Optional[str]:
    """Boot id, pid and start time, so a reused pid is not mistaken for the old process."""
    try:
        fields = Path(f"/proc/{pid}/stat").read_text().rpartition(")")[2].split()
        if fields[0] in ("Z", "X"):
            return None
        return f"{Path('/proc/sys/kernel/random/boot_id').read_text().strip()}:{pid}:{fields[19]}"
    except (OSError, IndexError):
        return None


def verify_receipt_out_of_process(receipt: Dict[str, Any]) -> Dict[str, Any]:
    """Run the standalone receipt verifier in its own process. It imports no program code."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "receipt.json"
        path.write_bytes(_canon(receipt))
        command = [sys.executable, "-I", "-B", str(VERIFIER), str(path)]
        if os.environ.get("RSIX_RECEIPT_SIGNING_KEY"):
            command += ["--signing-key-env", "RSIX_RECEIPT_SIGNING_KEY"]
        try:
            run = subprocess.run(command, capture_output=True, text=True, timeout=30)
            result = json.loads(run.stdout)
            ok, errors, unavailable = run.returncode == 0 and result["ok"] is True, result["errors"], False
        except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
            ok, errors, unavailable = False, [f"verifier_failed:{type(exc).__name__}"], True
    return {"ok": ok, "errors": errors, "unavailable": unavailable, "verifier": "verification/receipt_verifier.py",
            "verifier_sha256": hashlib.sha256(VERIFIER.read_bytes()).hexdigest()}


def _taken(table: str, *keys: str) -> str:
    """True when an inserted row would hit an existing key. REPLACE would otherwise delete that row silently."""
    return f"EXISTS (SELECT 1 FROM {table} o WHERE {' OR '.join(f'({k})' for k in keys)})"


def _changed(*columns: str) -> str:
    return " OR ".join(f"NEW.{c} IS NOT OLD.{c}" for c in columns)


def _guard(name: str, table: str, event: str, when: str) -> str:
    return (f"CREATE TRIGGER {name} BEFORE {event} ON {table} WHEN {when} "
            f"BEGIN SELECT RAISE(ABORT, 'forbidden_transition:{name}'); END")


# WITHOUT ROWID: a hidden rowid is a second key, through which REPLACE deletes a row past the guards.
DDL = [
    "CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL) WITHOUT ROWID",
    """CREATE TABLE authorizations (authorization_id TEXT PRIMARY KEY, nonce TEXT NOT NULL UNIQUE,
        auth_hash TEXT NOT NULL UNIQUE, status TEXT NOT NULL CHECK (status IN ('ISSUED','CONSUMED','REVOKED')),
        auth_json TEXT NOT NULL) WITHOUT ROWID""",
    """CREATE TABLE executions (execution_id TEXT PRIMARY KEY, authorization_id TEXT NOT NULL UNIQUE
        REFERENCES authorizations, state TEXT NOT NULL CHECK (state IN ('STARTED','COMPLETED','FAILED','UNKNOWN')),
        owner TEXT NOT NULL, receipt_hash TEXT UNIQUE,
        CHECK ((state IN ('COMPLETED','FAILED')) = (receipt_hash IS NOT NULL))) WITHOUT ROWID""",
    """CREATE TABLE receipts (receipt_hash TEXT PRIMARY KEY, receipt_id TEXT NOT NULL UNIQUE,
        status TEXT NOT NULL CHECK (status IN ('RECORDED','VERIFIED','REJECTED')), receipt_json TEXT NOT NULL,
        verification_json TEXT, used_by TEXT, CHECK ((status = 'RECORDED') = (verification_json IS NULL)),
        CHECK (used_by IS NULL OR status = 'VERIFIED')) WITHOUT ROWID""",
    """CREATE TABLE adoptions (proposal_sha256 TEXT PRIMARY KEY, kind TEXT NOT NULL,
        state TEXT NOT NULL CHECK (state IN ('PENDING','COMMITTED','REJECTED')), proposal_json TEXT NOT NULL,
        candidate_sha256 TEXT NOT NULL, parent_sha256 TEXT NOT NULL,
        candidate_receipt TEXT REFERENCES receipts, parent_receipt TEXT REFERENCES receipts,
        authorization_id TEXT UNIQUE REFERENCES authorizations, version INTEGER, reason TEXT, UNIQUE (kind, version),
        CHECK ((state = 'COMMITTED') = (authorization_id IS NOT NULL AND version IS NOT NULL)),
        CHECK (kind = 'SEARCH_MEMORY' OR (candidate_receipt IS NOT NULL AND parent_receipt IS NOT NULL))) WITHOUT ROWID""",
    """CREATE TABLE incumbents (kind TEXT PRIMARY KEY, version INTEGER NOT NULL, config_sha256 TEXT NOT NULL,
        config_json TEXT NOT NULL, genesis_authorization_id TEXT NOT NULL UNIQUE REFERENCES authorizations) WITHOUT ROWID""",
    "CREATE TABLE events (seq INTEGER PRIMARY KEY, body_json TEXT NOT NULL, prev TEXT NOT NULL UNIQUE, hash TEXT NOT NULL UNIQUE)",
    _guard("approval_starts_issued", "authorizations", "INSERT", "NEW.status <> 'ISSUED' OR " + _taken(
        "authorizations", "o.authorization_id = NEW.authorization_id", "o.nonce = NEW.nonce", "o.auth_hash = NEW.auth_hash")),
    _guard("approval_is_final", "authorizations", "UPDATE", "OLD.status <> 'ISSUED' OR " + _changed("authorization_id", "nonce", "auth_hash", "auth_json")),
    _guard("execution_needs_used_approval", "executions", "INSERT", """NEW.state <> 'STARTED' OR NOT EXISTS (SELECT 1 FROM
        authorizations a WHERE a.authorization_id = NEW.authorization_id AND a.status = 'CONSUMED'
        AND json_extract(a.auth_json, '$.action') = 'EXECUTE_PROGRAM_CANDIDATE') OR """ + _taken(
            "executions", "o.execution_id = NEW.execution_id", "o.authorization_id = NEW.authorization_id")),
    _guard("execution_is_final", "executions", "UPDATE", "OLD.state <> 'STARTED' OR " + _changed(
        "execution_id", "authorization_id", "owner") + " OR " + _taken("executions", "o.receipt_hash = NEW.receipt_hash")),
    _guard("receipt_starts_recorded", "receipts", "INSERT", "NEW.status <> 'RECORDED' OR " + _taken(
        "receipts", "o.receipt_hash = NEW.receipt_hash", "o.receipt_id = NEW.receipt_id")),
    _guard("receipt_is_final", "receipts", "UPDATE", "OLD.used_by IS NOT NULL OR (OLD.status <> 'RECORDED' AND ("
           + _changed("status", "verification_json") + ")) OR " + _changed("receipt_hash", "receipt_id", "receipt_json")),
    _guard("adoption_starts_pending", "adoptions", "INSERT", """NEW.state <> 'PENDING' OR EXISTS (SELECT 1 FROM receipts r
        WHERE r.receipt_hash IN (NEW.candidate_receipt, NEW.parent_receipt) AND r.status <> 'VERIFIED') OR """
           + _taken("adoptions", "o.proposal_sha256 = NEW.proposal_sha256")),
    _guard("adoption_is_final", "adoptions", "UPDATE", "OLD.state <> 'PENDING' OR " + _changed(
        "proposal_sha256", "kind", "proposal_json", "candidate_sha256", "parent_sha256", "candidate_receipt", "parent_receipt")
           + " OR " + _taken("adoptions", "o.authorization_id = NEW.authorization_id", "o.kind = NEW.kind AND o.version = NEW.version")),
    _guard("commit_needs_approval_and_receipts", "adoptions", "UPDATE", """NEW.state = 'COMMITTED' AND (NOT EXISTS (SELECT 1
        FROM authorizations a WHERE a.authorization_id = NEW.authorization_id AND a.status = 'CONSUMED'
        AND json_extract(a.auth_json, '$.action') = 'ADOPT_CANDIDATE')
        OR (NEW.candidate_receipt IS NOT NULL AND 2 <> (SELECT count(*) FROM receipts r WHERE r.used_by = NEW.proposal_sha256
            AND r.receipt_hash IN (NEW.candidate_receipt, NEW.parent_receipt))))"""),
    _guard("incumbent_starts_at_zero", "incumbents", "INSERT", """NEW.version <> 0 OR NOT EXISTS (SELECT 1 FROM authorizations a
        WHERE a.authorization_id = NEW.genesis_authorization_id AND a.status = 'CONSUMED'
        AND json_extract(a.auth_json, '$.action') = 'SET_FIRST_CONFIGURATION') OR """
           + _taken("incumbents", "o.kind = NEW.kind", "o.genesis_authorization_id = NEW.genesis_authorization_id")),
    _guard("incumbent_needs_commit", "incumbents", "UPDATE", _changed("kind", "genesis_authorization_id") + """ OR NEW.version <> OLD.version + 1 OR NOT EXISTS (SELECT 1 FROM
        adoptions a WHERE a.kind = NEW.kind AND a.version = NEW.version AND a.state = 'COMMITTED'
        AND a.candidate_sha256 = NEW.config_sha256 AND a.parent_sha256 = OLD.config_sha256)"""),
    *[_guard(f"keep_{t}", t, "DELETE", "1") for t in ("meta", "authorizations", "executions", "receipts", "adoptions", "incumbents", "events")],
    _guard("settings_are_final", "meta", "UPDATE", "1"),
    _guard("settings_only_at_creation", "meta", "INSERT", "EXISTS (SELECT 1 FROM events)"),
    _guard("history_only_grows", "events", "INSERT", "NEW.seq <> 1 + (SELECT count(*) FROM events) OR "
           + _taken("events", "o.prev = NEW.prev", "o.hash = NEW.hash")),
    _guard("history_is_final", "events", "UPDATE", "1"),
]


class AuthorizationLedger:
    """Open or create a ledger. `approver_public_key` (PEM text) makes a new ledger a production ledger."""

    def __init__(self, path: str | Path, *, approver_public_key: Optional[str] = None,
                 mechanism_rule: Optional[str] = None, expected_head: Optional[str] = None, witness: Any = None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.witness = witness  # see governance/witness.py; without one the head must be kept elsewhere by hand
        self.head = expected_head  # newest history entry known to this process; every transaction must still find it
        wants_production = production_requested() or approver_public_key is not None
        with self._tx("open") as conn:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            existed = version != 0
            if version == 0:
                _require(not conn.execute("SELECT count(*) FROM sqlite_master").fetchone()[0], "ledger_schema_unsupported")
                _require(approver_public_key or not wants_production, "production_needs_approver_public_key")
                _require(witness or not wants_production or mechanism_rule not in ("paired_gate.v3", "paired_gate.v4"), "production_rule_needs_witness")
                for statement in DDL:
                    conn.execute(statement)
                conn.execute(f"PRAGMA user_version={LEDGER_VERSION}")
                mode = PRODUCTION if wants_production else LOCAL
                ledger_id = uuid.uuid4().hex
                conn.executemany("INSERT INTO meta VALUES (?,?)", [("ledger_id", ledger_id), ("mode", mode), ("approver_public_key", approver_public_key or ""),
                                                                    ("mechanism_rule", mechanism_rule or RULES[0]),
                                                                    *([("witness_public_key", witness.public_key)] if witness else [])])
                self._event(conn, "CREATE", ledger_id=ledger_id, mode=mode, mechanism_rule=mechanism_rule or RULES[0], approver_key_sha256=hashlib.sha256((approver_public_key or "").encode()).hexdigest(),
                            **({"witness_key_sha256": hashlib.sha256(witness.public_key.encode()).hexdigest()} if witness else {}))
            else:
                _require(version == LEDGER_VERSION, "ledger_schema_unsupported")
            meta = {r["key"]: r["value"] for r in conn.execute("SELECT * FROM meta")}
        self.mode, self.public_key, self.ledger_id = meta.get("mode"), meta.get("approver_public_key"), meta.get("ledger_id")
        _require(self.ledger_id, "ledger_corrupt:ledger_id")
        self.rules = {"MECHANISM": meta.get("mechanism_rule"), "POLICY": RULES[0], "SEARCH_MEMORY": "advisory.v1"}
        _require(mechanism_rule in (None, self.rules["MECHANISM"]), "mechanism_rule_mismatch")
        _require(self.mode in (LOCAL, PRODUCTION), "ledger_corrupt:mode")
        _require(self.mode == PRODUCTION or not wants_production, "local_ledger_refused_in_production")
        _require(approver_public_key in (None, self.public_key), "approver_key_mismatch")
        _require((meta.get("witness_public_key") or None) == (witness.public_key if witness else None), "witness_missing_or_changed")
        if witness and existed:  # the history must contain what the witness saw last
            latest = witness.latest(self.ledger_id)
            with self._tx("witnessed") as conn:
                _require(conn.execute("SELECT 1 FROM events WHERE seq=? AND hash=?", (latest["seq"], latest["head"])).fetchone(), "ledger_rolled_back")
        elif witness:
            self._ask_witness("checkpoint")
        _require(expected_head or witness or not existed or self.mode != PRODUCTION, "production_needs_expected_head")

    def _ask_witness(self, ask: str, **details: Any) -> Dict[str, Any]:
        """Show the witness every event it has not seen and get its signed entry for the history as it is now."""
        try:
            since = self.witness.latest(self.ledger_id)["seq"]
        except AuthorizationError as exc:
            _require(str(exc) == "witness_refused:unknown_ledger", str(exc))
            since = 0
        with self._tx() as conn:
            events = [dict(e) for e in conn.execute("SELECT * FROM events WHERE seq>? ORDER BY seq", (since,))]
            last = conn.execute("SELECT seq, hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        return self.witness.ask(ask, ledger_id=self.ledger_id, events=events, seq=last["seq"], head=last["hash"], **details)

    def _witnessed_now(self, conn, entry: Dict[str, Any], kind: str, **details: Any) -> None:
        """Inside the transaction: the entry is genuine, about this step, and about the newest event."""
        self.witness.verify(entry)
        _require(entry["kind"] == kind and entry["ledger_id"] == self.ledger_id and all(entry.get(k) == v for k, v in details.items()), "witness_entry_mismatch")
        last = conn.execute("SELECT hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        _require(entry["head"] == last["hash"], "witness_entry_not_current")
    # --- storage -------------------------------------------------------------------------------------------------
    @contextmanager
    def _tx(self, label: str = "read"):
        """One write transaction: everything inside is committed together or not at all."""
        try:
            conn = sqlite3.connect(str(self.path), timeout=30, isolation_level=None)
        except sqlite3.Error as exc:
            raise AuthorizationError(f"ledger_unavailable:{exc}") from exc
        try:
            conn.row_factory = sqlite3.Row
            conn.execute("PRAGMA synchronous=FULL")
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("BEGIN IMMEDIATE")
            if self.head is not None:  # an older copy of the file put back does not contain it
                known = conn.execute("SELECT count(*) FROM sqlite_master WHERE name='events'").fetchone()[0] and conn.execute(
                    "SELECT 1 FROM events WHERE hash=?", (self.head,)).fetchone()
                _require(known, "ledger_rolled_back")
            yield conn
            last = conn.execute("SELECT hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
            self.fault(f"before:{label}")
            conn.execute("COMMIT")
            self.head = last["hash"]
            self.fault(f"after:{label}")
        except sqlite3.IntegrityError as exc:
            raise AuthorizationError(f"ledger_constraint:{exc}") from exc
        except sqlite3.DatabaseError as exc:
            raise AuthorizationError(f"ledger_unavailable:{exc}") from exc
        finally:
            conn.close()  # an open transaction is rolled back

    @staticmethod
    def fault(point: str) -> None:
        """Crash tests replace this to stop the process at a named point. It does nothing otherwise."""

    @staticmethod
    def _event(conn, name: str, /, **details: Any) -> str:
        """Append to the history. The returned hash identifies the transaction."""
        last = conn.execute("SELECT seq, hash FROM events ORDER BY seq DESC LIMIT 1").fetchone()
        seq, prev = (last["seq"] + 1, last["hash"]) if last else (1, "0" * 64)
        body = _canon({"seq": seq, "event": name, "ts": _now(), **details}).decode()
        digest = hashlib.sha256((prev + body).encode()).hexdigest()
        conn.execute("INSERT INTO events VALUES (?,?,?,?)", (seq, body, prev, digest))
        return digest

    def _check_origin(self, auth: Dict[str, Any]) -> None:
        """Made for this ledger and, in production, signed by the pinned key."""
        given = auth["scope"].get("ledger_id")
        _require(given == self.ledger_id or (given is None and self.mode == LOCAL), "approval_for_another_ledger")
        if self.mode == PRODUCTION:
            _require(verify_ed25519(self.public_key, auth["authorization_hash"].encode(), auth.get("signature") or ""),
                     "production_approval_not_signed_by_approver")

    def _stored_auth(self, conn, auth: Dict[str, Any]) -> None:
        """The presented approval must be the registered one, still unused. Its origin is checked again at use, because
        a row can also be written with plain SQL."""
        row = conn.execute("SELECT * FROM authorizations WHERE authorization_id=?", (auth["authorization_id"],)).fetchone()
        _require(row, "unknown_authorization")
        try:
            stored = _validate_shape(json.loads(row["auth_json"]))
        except ValueError as exc:
            raise AuthorizationError(f"ledger_corrupt:authorization:{exc}") from exc
        _require(stored["authorization_hash"] == row["auth_hash"] == auth["authorization_hash"], "auth_hash_mismatch")
        _require(row["status"] == "ISSUED", f"not_issued:{row['status']}")
        self._check_origin(stored)

    def _set_status(self, conn, authorization_id: str, status: str) -> None:
        changed = conn.execute("UPDATE authorizations SET status=? WHERE authorization_id=? AND status='ISSUED'",
                               (status, authorization_id)).rowcount
        _require(changed == 1, "consume_conflict")

    # --- approvals -----------------------------------------------------------------------------------------------
    def register(self, auth: Dict[str, Any]) -> Dict[str, Any]:
        a = _validate_shape(auth)
        _require(a["status"] == "ISSUED", "bad_status")
        self._check_origin(a)
        with self._tx("register") as conn:
            try:
                conn.execute("INSERT INTO authorizations VALUES (?,?,?,?,?)",
                             (a["authorization_id"], a["nonce"], a["authorization_hash"], "ISSUED", _canon(a).decode()))
            except sqlite3.IntegrityError as exc:
                raise AuthorizationError(f"authorization_not_unique:{exc}") from exc
            self._event(conn, "REGISTER", authorization=a["authorization_hash"], action=a["action"])
        return a

    def get(self, authorization_id: str) -> Optional[Dict[str, Any]]:
        with self._tx() as conn:
            row = conn.execute("SELECT auth_json, status FROM authorizations WHERE authorization_id=?", (authorization_id,)).fetchone()
        return {**json.loads(row["auth_json"]), "status": row["status"]} if row else None

    def mark_revoked(self, authorization_id: str, *, reason: str, actor: str) -> None:
        with self._tx("revoke") as conn:
            row = conn.execute("SELECT * FROM authorizations WHERE authorization_id=?", (authorization_id,)).fetchone()
            _require(row, "unknown_authorization")
            _require(row["status"] == "ISSUED", f"cannot_revoke:{row['status']}")
            self._set_status(conn, authorization_id, "REVOKED")
            self._event(conn, "REVOKE", authorization=row["auth_hash"], actor=actor, reason=reason)

    # --- execution -----------------------------------------------------------------------------------------------
    def begin_execution(self, auth: Dict[str, Any], *, execution_id: str,
                        action: str = EXECUTE, bound_head: Optional[str] = None, **scope: Any) -> Dict[str, Any]:
        """Consume an execution approval and record the start, together. Adoption approvals are refused here.

        With `bound_head`, nothing but the registration of this approval may have been written since that history entry."""
        _require(action == EXECUTE, "adoption_requires_commit_adoption")
        a = validate_authorization(auth, action=EXECUTE, **scope)
        owner = _process_identity(os.getpid())
        _require(owner, "process_identity_unavailable")
        with self._tx("start") as conn:
            self._stored_auth(conn, a)
            if bound_head is not None:
                last = conn.execute("SELECT body_json, prev FROM events ORDER BY seq DESC LIMIT 1").fetchone(); body = json.loads(last["body_json"])
                _require(last["prev"] == bound_head and body["event"] == "REGISTER" and body["authorization"] == a["authorization_hash"], "ledger_moved_since_the_request")
            self._set_status(conn, a["authorization_id"], "CONSUMED")
            try:
                conn.execute("INSERT INTO executions VALUES (?,?,?,?,NULL)",
                             (execution_id, a["authorization_id"], "STARTED", owner))
            except sqlite3.IntegrityError as exc:
                raise AuthorizationError(f"execution_not_unique:{exc}") from exc
            self._event(conn, "START", authorization=a["authorization_hash"], execution_id=execution_id)
        return {"authorization_id": a["authorization_id"], "status": "CONSUMED", "execution_id": execution_id}

    def consume(self, auth: Dict[str, Any], *, consumed_by: str = "", **kwargs: Any) -> Dict[str, Any]:
        """Stage 20.26 name for begin_execution."""
        return self.begin_execution(auth, **kwargs)

    def finish_execution(self, execution_id: str, receipt: Dict[str, Any]) -> str:
        """Store the receipt of a started execution and close it, together."""
        with self._tx("finish") as conn:
            row = conn.execute("SELECT * FROM executions JOIN authorizations USING (authorization_id) WHERE execution_id=?",
                               (execution_id,)).fetchone()
            _require(row, "unknown_execution")
            _require(row["state"] == "STARTED", f"execution_not_open:{row['state']}")
            scope = json.loads(row["auth_json"])["scope"]
            self._check_receipt_scope(receipt, scope, execution_id, row["authorization_id"])
            state = "FAILED" if receipt["execution"].get("n_failures") or receipt.get("rejection_reason") else "COMPLETED"
            self._insert_receipt(conn, receipt)
            conn.execute("UPDATE executions SET state=?, receipt_hash=? WHERE execution_id=?",
                         (state, receipt["receipt_hash"], execution_id))
            self._event(conn, "FINISH", execution_id=execution_id, state=state, receipt=receipt["receipt_hash"])
        return state

    def execution_open(self, execution_id: str) -> bool:
        with self._tx() as conn:
            row = conn.execute("SELECT state FROM executions WHERE execution_id=?", (execution_id,)).fetchone()
        return bool(row) and row["state"] == "STARTED"

    @staticmethod
    def _check_receipt_scope(receipt, scope, execution_id, authorization_id):
        try:
            link = receipt["execution"]["authorization"]
            actual = {"candidate_id": receipt["candidate"]["id"], "candidate_code_sha256": receipt["candidate"]["code_sha256"],
                      "task_spec_sha256": receipt["task"]["task_spec_sha256"], "policy_sha256": receipt["policy"]["sha256"],
                      "commit": receipt["evaluator_commit"], "generation": receipt["generation"],
                      "parent_generation": receipt["parent_generation"]}
            _require(link["execution_id"] == execution_id and link["authorization_id"] == authorization_id,
                     "receipt_mismatch:execution")
        except (KeyError, TypeError) as exc:
            raise AuthorizationError("receipt_malformed") from exc
        for key, value in actual.items():
            _require(scope[key] == value, f"receipt_mismatch:{key}")

    @staticmethod
    def _receipt_hash_ok(receipt) -> bool:
        return isinstance(receipt, dict) and receipt.get("receipt_hash") == _sha256(
            {k: v for k, v in receipt.items() if k not in ("receipt_hash", "signature")})

    def _insert_receipt(self, conn, receipt):
        _require(self._receipt_hash_ok(receipt), "receipt_hash_mismatch")
        try:
            conn.execute("INSERT INTO receipts VALUES (?,?,'RECORDED',?,NULL,NULL)",
                         (receipt["receipt_hash"], receipt["receipt_id"], _canon(receipt).decode()))
        except sqlite3.IntegrityError as exc:
            raise ReceiptReplayError("duplicate_receipt") from exc

    def record_receipt(self, receipt: Dict[str, Any]) -> Dict[str, Any]:
        """Verify and store the receipt of an evaluation that ran no program."""
        _require(isinstance(receipt, dict) and isinstance(receipt.get("candidate"), dict), "receipt_malformed")
        _require(receipt["candidate"].get("kind") != "program", "program_receipt_needs_execution")
        with self._tx("record") as conn:
            self._insert_receipt(conn, receipt)
            self._event(conn, "RECEIPT", receipt=receipt["receipt_hash"])
        return self.verify_receipt(receipt["receipt_hash"])

    def verify_receipt(self, receipt_hash: str) -> Dict[str, Any]:
        """Run the separate verifier once and store its answer. VERIFIED does not permit an adoption."""
        stored = self.receipt(receipt_hash)
        _require(stored, "unknown_receipt")
        if stored["status"] == "RECORDED":
            check = {"receipt_hash": receipt_hash, **verify_receipt_out_of_process(stored["receipt"])}
            _require(not check.pop("unavailable"), "verifier_unavailable")  # not a verdict: the receipt stays RECORDED
            if stored["receipt"]["receipt_hash"] != receipt_hash:
                check.update(ok=False, errors=[*check["errors"], "stored_under_another_hash"])
            with self._tx("verify") as conn:
                if conn.execute("UPDATE receipts SET status=?, verification_json=? WHERE receipt_hash=? AND status='RECORDED'",
                                ("VERIFIED" if check["ok"] else "REJECTED", _canon(check).decode(), receipt_hash)).rowcount:
                    self._event(conn, "VERIFY", receipt=receipt_hash, ok=check["ok"], verifier=check["verifier"],
                                verifier_sha256=check["verifier_sha256"])
            stored = self.receipt(receipt_hash)
        _require(stored["status"] == "VERIFIED", f"receipt_refused:{json.loads(stored['verification_json'])['errors']}")
        return {"receipt_hash": receipt_hash, "status": "VERIFIED"}

    def receipt(self, receipt_hash: str) -> Optional[Dict[str, Any]]:
        with self._tx() as conn:
            row = conn.execute("SELECT * FROM receipts WHERE receipt_hash=?", (receipt_hash,)).fetchone()
        return {**dict(row), "receipt": json.loads(row["receipt_json"])} if row else None

    def recover(self) -> Dict[str, Any]:
        """Run after a restart, as often as needed. Repeats no execution and commits no adoption.

        Executions whose process is gone become UNKNOWN; live ones are left alone. Proposals whose parent was replaced
        become REJECTED. Other PENDING proposals are listed: they can still be committed with their approval.
        """
        unknown, rejected = [], []
        with self._tx("recover") as conn:
            for row in conn.execute("SELECT execution_id, owner FROM executions WHERE state='STARTED'").fetchall():
                if _process_identity(int(row["owner"].split(":")[1])) != row["owner"]:
                    conn.execute("UPDATE executions SET state='UNKNOWN' WHERE execution_id=?", (row["execution_id"],))
                    self._event(conn, "UNKNOWN", execution_id=row["execution_id"], reason="owner_process_gone")
                    unknown.append(row["execution_id"])
            for row in conn.execute("SELECT * FROM adoptions WHERE state='PENDING'").fetchall():
                current = conn.execute("SELECT version FROM incumbents WHERE kind=?", (row["kind"],)).fetchone()
                if json.loads(row["proposal_json"])["parent_version"] != current["version"]:
                    self._reject(conn, row["proposal_sha256"], "stale_parent", "recover")
                    rejected.append(row["proposal_sha256"])
            self.fault("recovery_half_written")
        return {"unknown_executions": unknown, "rejected_adoptions": rejected, **self.unfinished()}

    def unfinished(self) -> Dict[str, Any]:
        """What a restarted caller has to look at."""
        with self._tx() as conn:
            some = lambda sql: [r[0] for r in conn.execute(sql)]
            approved = {json.loads(r["auth_json"])["scope"].get("proposal_sha256"): r["authorization_id"]
                        for r in conn.execute("SELECT * FROM authorizations WHERE status='ISSUED'")}
            return {"started_executions": some("SELECT execution_id FROM executions WHERE state='STARTED'"),
                    "unverified_receipts": some("SELECT receipt_hash FROM receipts WHERE status='RECORDED'"),
                    "pending_adoptions": {p: approved.get(p) for p in some("SELECT proposal_sha256 FROM adoptions WHERE state='PENDING'")}}

    # --- exam ---------------------------------------------------------------------------------------------------
    @staticmethod
    def _exams(conn, parent_version: int) -> list:
        return [body for body in (json.loads(r[0]) for r in conn.execute(
            "SELECT body_json FROM events WHERE json_extract(body_json, '$.event')='EXAM' ORDER BY seq"))
                if body["parent_version"] == parent_version]

    def open_exam(self, candidate: Dict[str, Any], auth: Dict[str, Any], **scope: Any) -> Dict[str, Any]:
        """Fix the candidate, then draw the seed of its exam. Every exam counts, also one that is never finished.

        In production the seed follows from the approver's signature, so this program can neither foresee nor redraw
        it. In a local ledger it comes from this machine: someone who controls the process could redraw it.
        """
        _require(self.rules["MECHANISM"] in EXAM_RULES, "rule_has_no_exam")
        candidate = json.loads(_canon(candidate))
        _require(scope.get("candidate_code_sha256") == _sha256(candidate), "candidate_hash_mismatch")
        a = validate_authorization(auth, action=EXAM, **scope)
        ticket, now = None, self.incumbent("MECHANISM")
        if self.witness and now:  # asked before anything is drawn, so an exam that is started and hidden still counts
            asked = {"candidate_sha256": _sha256(candidate), "parent_sha256": now["config_sha256"], "parent_version": now["version"],
                     "approval_sha256": a["authorization_hash"]}
            ticket = self._ask_witness("exam", **asked)
        with self._tx("exam") as conn:
            self._stored_auth(conn, a)
            current = conn.execute("SELECT * FROM incumbents WHERE kind='MECHANISM'").fetchone()
            _require(current, "no_incumbent")
            earlier = self._exams(conn, current["version"])
            _require(all(e["candidate_sha256"] != _sha256(candidate) for e in earlier), "exam_already_opened")
            if self.witness:
                self._witnessed_now(conn, ticket, "exam", **asked)
                _require(ticket["attempt"] > len(earlier) and current["version"] == asked["parent_version"], "witness_entry_mismatch")
            self._set_status(conn, a["authorization_id"], "CONSUMED")
            seed = (hashlib.sha256((a["authorization_hash"] + a["signature"]).encode()).hexdigest()
                    if self.mode == PRODUCTION else secrets.token_hex(32))
            exam = {"seed": seed, "attempt": ticket["attempt"] if ticket else len(earlier) + 1, "candidate_sha256": _sha256(candidate),
                    "parent_version": current["version"], "parent_sha256": current["config_sha256"], "rule": self.rules["MECHANISM"]}
            if ticket:  # neither the approver nor the witness can choose the seed alone
                exam["seed"] = hashlib.sha256((seed + ticket["draw"]).encode()).hexdigest()
                exam["ticket"] = ticket
                if self.mode != PRODUCTION:
                    exam["local_draw"] = seed
            self._event(conn, "EXAM", authorization=a["authorization_hash"], **exam)
        return exam

    # --- adoption -----------------------------------------------------------------------------------------------
    def initialize(self, kind: str, config: Dict[str, Any], auth: Dict[str, Any], *, repo: str, commit: str) -> None:
        """Set the first incumbent. It decides everything after it, so it needs its own approval too."""
        _require(kind in KINDS, "bad_kind")
        a = validate_authorization(auth, action=GENESIS, **genesis_scope(kind, config, repo=repo, commit=commit))
        with self._tx("genesis") as conn:
            _require(not conn.execute("SELECT 1 FROM incumbents WHERE kind=?", (kind,)).fetchone(), "incumbent_exists")
            self._stored_auth(conn, a)
            self._set_status(conn, a["authorization_id"], "CONSUMED")
            conn.execute("INSERT INTO incumbents VALUES (?,0,?,?,?)", (kind, _sha256(config), _canon(config).decode(), a["authorization_id"]))
            self._event(conn, "GENESIS", kind=kind, config_sha256=_sha256(config), authorization=a["authorization_hash"])

    def incumbent(self, kind: str) -> Optional[Dict[str, Any]]:
        """The committed state. Files written by a run are copies of this."""
        with self._tx() as conn:
            row = conn.execute("SELECT * FROM incumbents WHERE kind=?", (kind,)).fetchone()
        if row is None:
            return None
        config = json.loads(row["config_json"])
        _require(_sha256(config) == row["config_sha256"], "ledger_corrupt:incumbent")
        return {"version": row["version"], "config": config, "config_sha256": row["config_sha256"]}

    def _load_proposal(self, conn, digest: str) -> tuple:
        """Stored proposal, incumbent and receipts, each checked against its hash and against the others."""
        row = conn.execute("SELECT * FROM adoptions WHERE proposal_sha256=?", (digest,)).fetchone()
        _require(row, "unknown_proposal")
        proposal = json.loads(row["proposal_json"])
        _require(_sha256(proposal) == digest and _sha256(proposal["candidate"]) == proposal["candidate_sha256"]
                 == row["candidate_sha256"], "ledger_corrupt:proposal")
        return row, proposal

    def _check_adoption(self, conn, proposal: Dict[str, Any], commit: str) -> Any:
        current = conn.execute("SELECT * FROM incumbents WHERE kind=?", (proposal["kind"],)).fetchone()
        _require(current, "no_incumbent")
        _require(_sha256(json.loads(current["config_json"])) == current["config_sha256"], "ledger_corrupt:incumbent")
        _require((current["version"], current["config_sha256"]) == (proposal["parent_version"], proposal["parent_sha256"]),
                 "stale_parent")
        _require(proposal["rule"] == self.rules[proposal["kind"]], "rule_not_allowed_by_ledger")
        receipts = {}
        for name in _evidence_names(proposal):
            row = conn.execute("SELECT * FROM receipts WHERE receipt_hash=?", (proposal[name],)).fetchone()
            _require(row, f"unknown_receipt:{name}")
            _require(row["status"] == "VERIFIED", f"receipt_not_verified:{name}:{row['status']}")
            _require(row["used_by"] is None, f"receipt_already_used:{name}")
            receipt = receipts[name] = json.loads(row["receipt_json"])
            _require(self._receipt_hash_ok(receipt) and receipt["receipt_hash"] == row["receipt_hash"], "ledger_corrupt:receipt")
            if receipt["candidate"]["kind"] == "program":
                execution = conn.execute("SELECT * FROM executions JOIN authorizations USING (authorization_id) WHERE receipt_hash=?",
                                         (proposal[name],)).fetchone()
                _require(execution and execution["state"] == "COMPLETED" and execution["status"] == "CONSUMED",
                         f"execution_not_completed:{name}")
        if proposal["rule"] == "paired_gate.v4":
            check_policy(proposal["candidate"], json.loads(current["config_json"]))
        if proposal["kind"] == "SEARCH_MEMORY":
            check_knowledge(proposal["candidate"], json.loads(current["config_json"]))
        exam = next((e for e in self._exams(conn, current["version"]) if e["candidate_sha256"] == proposal["candidate_sha256"]), None)
        check_evidence(proposal, json.loads(current["config_json"]), receipts, commit, exam)
        return current

    def propose_adoption(self, proposal: Dict[str, Any], *, commit: str) -> str:
        """Store a proposal as PENDING. Returns its hash, which is its id. Adopts nothing."""
        proposal = json.loads(_canon(proposal))
        digest = _sha256(proposal)
        for name in _evidence_names(proposal):
            self.verify_receipt(proposal[name])
        with self._tx("propose") as conn:
            existing = conn.execute("SELECT state FROM adoptions WHERE proposal_sha256=?", (digest,)).fetchone()
            if existing:
                _require(existing["state"] == "PENDING", f"adoption_not_pending:{existing['state']}")
                return digest
            self._check_adoption(conn, proposal, commit)
            conn.execute("INSERT INTO adoptions VALUES (?,?,'PENDING',?,?,?,?,?,NULL,NULL,NULL)",
                         (digest, proposal["kind"], _canon(proposal).decode(), proposal["candidate_sha256"], proposal["parent_sha256"],
                          proposal["candidate_receipt"], proposal["parent_receipt"]))
            self._event(conn, "PROPOSE", proposal=digest, kind=proposal["kind"])
        return digest

    def _reject(self, conn, digest: str, reason: str, actor: str) -> None:
        changed = conn.execute("UPDATE adoptions SET state='REJECTED', reason=? WHERE proposal_sha256=? AND state='PENDING'",
                               (reason, digest)).rowcount
        _require(changed == 1, "adoption_not_pending")
        self._event(conn, "REJECT", proposal=digest, reason=reason, actor=actor)

    def reject_adoption(self, digest: str, *, reason: str, actor: str) -> None:
        with self._tx("reject") as conn:
            self._reject(conn, digest, reason, actor)

    def commit_adoption(self, digest: str, auth: Dict[str, Any], *, repo: str, commit: str) -> Dict[str, Any]:
        """Consume the adoption approval, use the receipts and replace the incumbent: all of it or nothing.

        A refusal changes nothing except a REFUSED line in the history. A stale proposal also becomes REJECTED.
        """
        try:
            entry = None
            if self.witness:
                with self._tx() as conn:
                    row, proposal = self._load_proposal(conn, digest)
                _require(row["state"] == "PENDING", f"adoption_not_pending:{row['state']}")
                asked = {"proposal_sha256": digest, "config_kind": proposal["kind"], "parent_version": proposal["parent_version"]}
                entry = self._ask_witness("adoption", **asked)
            with self._tx("adopt") as conn:
                if self.witness:
                    self._witnessed_now(conn, entry, "adoption", **asked)
                row, proposal = self._load_proposal(conn, digest)
                _require(row["state"] == "PENDING", f"adoption_not_pending:{row['state']}")
                a = validate_authorization(auth, action=ADOPT, proposal_sha256=digest,
                                           **adoption_scope(proposal, repo=repo, commit=commit))
                self._stored_auth(conn, a)
                current = self._check_adoption(conn, proposal, commit)
                version = current["version"] + 1
                self._set_status(conn, a["authorization_id"], "CONSUMED")
                conn.execute("UPDATE receipts SET used_by=? WHERE receipt_hash IN (?,?)",
                             (digest, proposal["candidate_receipt"], proposal["parent_receipt"]))
                self.fault("adoption_half_written")
                conn.execute("UPDATE adoptions SET state='COMMITTED', authorization_id=?, version=? WHERE proposal_sha256=?",
                             (a["authorization_id"], version, digest))
                conn.execute("UPDATE incumbents SET version=?, config_sha256=?, config_json=? WHERE kind=?",
                             (version, proposal["candidate_sha256"], _canon(proposal["candidate"]).decode(), proposal["kind"]))
                transaction = self._event(conn, "ADOPT", authorization=a["authorization_hash"], nonce=a["nonce"], proposal=digest,
                                          kind=proposal["kind"], version=version, parent_sha256=proposal["parent_sha256"],
                                          config_sha256=proposal["candidate_sha256"], **({"witness": entry} if entry else {}))
        except AuthorizationError as exc:
            with self._tx("refuse") as conn:
                self._event(conn, "REFUSED", proposal=str(digest)[:64], reason=str(exc)[:200])
                if str(exc) == "stale_parent":
                    self._reject(conn, digest, "stale_parent", "commit_adoption")
            raise
        done = {}
        if self.witness:
            try:
                self._ask_witness("checkpoint")
            except AuthorizationError as exc:  # it is committed and certified; the next step needs the witness again anyway
                done = {"witness_checkpoint": str(exc)}
        return {**done, "status": "COMMITTED", "proposal_sha256": digest, "version": version, "transaction_id": transaction,
                "authorization_id": a["authorization_id"]}

    def adoption(self, proposal_sha256: str) -> Optional[Dict[str, Any]]:
        """After a crash: state is PENDING, COMMITTED or REJECTED, so a caller never has to commit twice to be sure."""
        with self._tx() as conn:
            row = conn.execute("SELECT * FROM adoptions WHERE proposal_sha256=?", (proposal_sha256,)).fetchone()
        return dict(row) if row else None

    def export(self) -> Dict[str, Any]:
        """Everything in the ledger, for verification/ledger_verifier.py."""
        with self._tx() as conn:
            _require(conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok", "ledger_corrupt:sqlite")
            order = {"events": "seq"}
            return {"schema": "rsix.ledger_export.v1",
                    **{t: [dict(r) for r in conn.execute(f"SELECT * FROM {t} ORDER BY {order.get(t, 1)}")]
                       for t in ("meta", "authorizations", "executions", "receipts", "adoptions", "incumbents", "events")}}


def make_proposal(*, kind: str, candidate: Dict[str, Any], parent: Dict[str, Any], parent_version: int, generation: int,
                  parent_generation: Optional[int], policy_sha256: str, rule: str,
                  candidate_receipt: Optional[str] = None, parent_receipt: Optional[str] = None,
                  task_spec_sha256: Optional[str] = None) -> Dict[str, Any]:
    candidate = json.loads(_canon(candidate))
    return {"schema": PROPOSAL_SCHEMA, "kind": kind, "candidate": candidate, "candidate_sha256": _sha256(candidate),
            "parent_sha256": _sha256(parent), "parent_version": parent_version, "generation": generation, "parent_generation": parent_generation,
            "policy_sha256": policy_sha256, "task_spec_sha256": task_spec_sha256, "rule": rule,
            "candidate_receipt": candidate_receipt, "parent_receipt": parent_receipt}


def genesis_scope(kind: str, config: Dict[str, Any], *, repo: str, commit: str) -> Dict[str, Any]:
    return {"candidate_id": f"{kind}:{config.get('id') or 'first'}", "candidate_code_sha256": _sha256(config),
            "task_spec_sha256": "none", "policy_sha256": "none", "repo": repo, "commit": commit, "generation": 0,
            "parent_generation": None}


def exam_tasks(exam: Dict[str, Any]) -> tuple:
    """(tasks, seeds, hash of the task spec) of an exam. Nobody supplies them; they follow from the drawn seed."""
    from improver.evaluation_engine.evaluator import _task_spec_for_auth, make_task
    from improver.improvement_engine.gate import GATES
    gate = GATES[exam["rule"]]
    if exam["rule"] == "paired_gate.v4":
        from improver.meta_improver.yields import suite
        tasks = suite(exam["seed"], "exam", gate["tasks_per_domain"])
        return tasks, list(gate["seeds"]), _sha256(_task_spec_for_auth(tasks, gate["seeds"], "holdout", gate["pairing"]))
    if exam["rule"] == "paired_gate.v3":  # every task has its own variant, so nothing can be tuned to one variant
        from improver.adaptive_improver.families import make_item_task
        tasks = [make_item_task(d, f"{exam['seed']}/{i}", "exam", i) for d in gate["domains"] for i in range(gate["tasks_per_domain"])]
        return tasks, list(gate["seeds"]), _sha256(_task_spec_for_auth(tasks, gate["seeds"], "holdout", gate["pairing"]))
    tasks = [make_task(d, exam["seed"], "exam", i, gate["pulls"]) for d in gate["domains"] for i in range(gate["tasks_per_domain"])]
    return tasks, list(gate["seeds"]), _sha256(_task_spec_for_auth(tasks, gate["seeds"], "holdout", gate["pairing"]))


def exam_scope(candidate: Dict[str, Any], *, policy_sha256: str, generation: int, parent_generation: Optional[int],
               repo: str, commit: str) -> Dict[str, Any]:
    return {"candidate_id": str(candidate.get("id") or "candidate"), "candidate_code_sha256": _sha256(candidate),
            "task_spec_sha256": "drawn-after-approval", "policy_sha256": policy_sha256, "repo": repo, "commit": commit,
            "generation": generation, "parent_generation": parent_generation}


def adoption_scope(proposal: Dict[str, Any], *, repo: str, commit: str) -> Dict[str, Any]:
    return {"candidate_id": str(proposal["candidate"].get("id") or proposal["kind"]),
            "candidate_code_sha256": proposal["candidate_sha256"],
            "task_spec_sha256": proposal["task_spec_sha256"] or "none", "policy_sha256": proposal["policy_sha256"],
            "repo": repo, "commit": commit, "generation": proposal["generation"],
            "parent_generation": proposal["parent_generation"]}


def _evidence_names(proposal: Dict[str, Any]) -> tuple:
    _require(isinstance(proposal, dict) and set(proposal) == PROPOSAL_FIELDS, "bad_proposal")
    _require(proposal.get("schema") == PROPOSAL_SCHEMA and proposal.get("kind") in KINDS, "bad_proposal")
    _require(_sha256(proposal["candidate"]) == proposal["candidate_sha256"], "candidate_hash_mismatch")
    if proposal["kind"] == "SEARCH_MEMORY":  # steers proposals only; carries no score that could be checked
        _require(proposal["rule"] == "advisory.v1" and not proposal["candidate_receipt"] and not proposal["parent_receipt"], "bad_rule")
        return ()
    _require(proposal["rule"] in RULES, "bad_rule")
    _require(proposal["candidate_receipt"] and proposal["parent_receipt"], "adoption_needs_receipts")
    return ("candidate_receipt", "parent_receipt")


def check_policy(new, old) -> None:
    """A search policy must be well formed, name its true parent and be one generation younger. It cannot carry anything else."""
    from improver.meta_improver import policy as P
    try:
        _require(set(new) == {"id", "kind", "search_policy"} and new["kind"] == "param" and new["id"] == P.check(new["search_policy"])["id"], "policy_malformed")
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise AuthorizationError(f"policy_malformed:{exc}") from exc
    parent = old["search_policy"]
    _require((new["search_policy"]["generation"], new["search_policy"]["parent_sha256"]) == (parent["generation"] + 1, P.sha(parent)), "policy_names_another_parent")


def check_knowledge(new, old) -> None:
    """Search knowledge carries no score, so it cannot be examined. It must keep its kind, be well formed and follow its parent."""
    _require(isinstance(new, dict) and new.get("schema") == old.get("schema"), "knowledge_of_another_kind")
    if new.get("schema") == "rsix.meta_knowledge.v1":
        from improver.meta_improver.learn import check
        try:
            _require(check(new)["generations"] == check(old)["generations"] + 1, "knowledge_skips_a_generation")
        except (ValueError, TypeError, KeyError) as exc:
            raise AuthorizationError(f"knowledge_malformed:{exc}") from exc
    if str(new.get("schema")).startswith("rsix.adaptive_search_state."):
        from improver.adaptive_improver.state import load
        try:
            after, before = load(new), load(old)
        except (ValueError, TypeError) as exc:
            raise AuthorizationError(f"knowledge_malformed:{exc}") from exc
        _require(after.experience.generations == before.experience.generations + 1, "knowledge_skips_a_generation")
        _require((after.strategy, after.policy, after.allocation) == (before.strategy, before.policy, before.allocation), "knowledge_changes_its_limits")


def check_evidence(proposal, incumbent, receipts, commit, exam=None) -> None:
    """The receipts must be about this candidate, this incumbent and the same tasks, and must show the gain."""
    if not receipts:
        return
    for name, config in (("candidate_receipt", proposal["candidate"]), ("parent_receipt", incumbent)):
        r = receipts[name]
        code, body = candidate_hashes(config)
        _require(r["candidate"]["code_sha256"] == code, f"receipt_mismatch:{name}:code")
        _require(r["candidate"]["mechanism_sha256"] == body, f"receipt_mismatch:{name}:candidate")
        _require(r["task"]["task_spec_sha256"] == proposal["task_spec_sha256"], f"receipt_mismatch:{name}:task")
        _require(r["task"].get("purpose") == "holdout", f"not_holdout_evidence:{name}")
        _require(r["result"].get("yields" if proposal["kind"] == "POLICY" else "rows"), f"receipt_without_rows:{name}")
        _require(r["policy"]["sha256"] == proposal["policy_sha256"], f"receipt_mismatch:{name}:policy")
        _require((r["generation"], r["parent_generation"]) == (proposal["generation"], proposal["parent_generation"]),
                 f"receipt_mismatch:{name}:generation")
        _require(r["evaluator_commit"] == commit, f"receipt_mismatch:{name}:commit")
        _require(not r["execution"].get("n_failures") and not r["rejection_reason"], f"failed_evaluation:{name}")
        _require(math.isfinite(r["result"]["mean_quality"]), f"nonfinite_result:{name}")
    new, old = receipts["candidate_receipt"]["result"], receipts["parent_receipt"]["result"]
    if proposal["rule"].startswith("paired_gate."):
        from improver.improvement_engine.gate import GATES, paired_gate
        gate = GATES[proposal["rule"]]
        for name, r in receipts.items():
            _require(r["task"].get("pairing") == gate.get("pairing"), f"wrong_pairing:{name}")
        if proposal["rule"] in EXAM_RULES:
            _require(exam, "no_exam_for_this_candidate")
            _require(exam_tasks(exam)[2] == proposal["task_spec_sha256"], "tasks_are_not_the_exam")
        verdict = paired_gate(new.get("rows") or [], old.get("rows") or [], gate, exam["attempt"] if exam else 1)
        _require(verdict["eligible"], f"gain_not_shown:{verdict['reason']}")
    else:
        _require(new["mean_quality"] > old["mean_quality"], "gain_not_shown:mean")


# --- who approves ------------------------------------------------------------------------------------------------
class LocalDevApprover:
    """Development only: the program approves itself. Not independent, and refused in production."""

    def __init__(self, ledger: AuthorizationLedger):
        _require(ledger.mode == LOCAL and not production_requested(), "production_rejects_local_dev_approver")
        self.ledger = ledger

    def approve(self, action: str, scope: Dict[str, Any], detail: Any = None) -> Dict[str, Any]:
        _require(not production_requested(), "production_rejects_local_dev_approver")
        return self.ledger.register(issue_authorization(issued_by="local-dev-auto", action=action, ledger_id=self.ledger.ledger_id, **scope))


class SignedApprover:
    """Production: writes each request to a folder and accepts only an approval signed by the pinned key.

    The private key belongs somewhere else, with whoever decides (see scripts/sign_approval.py).
    """

    def __init__(self, ledger: AuthorizationLedger, folder: str | Path, *, wait_seconds: float = 0):
        _require(ledger.mode == PRODUCTION, "signed_approver_needs_production_ledger")
        self.ledger, self.folder, self.wait_seconds = ledger, Path(folder), wait_seconds

    def approve(self, action: str, scope: Dict[str, Any], detail: Any = None) -> Dict[str, Any]:
        """`detail` is shown to the approver, for example the full adoption proposal."""
        scope = {**scope, "ledger_id": self.ledger.ledger_id}
        request = {"action": action, "scope": scope}
        self.folder.mkdir(parents=True, exist_ok=True)
        number, deadline = 0, time.monotonic() + self.wait_seconds
        while True:
            stem = f"{_sha256(request)}.{number}"
            try:
                auth = json.loads((self.folder / f"{stem}.approval.json").read_bytes())
            except FileNotFoundError:
                wanted = self.folder / f"{stem}.request.json"
                if not wanted.exists():
                    wanted.write_bytes(_canon({**request, "detail": detail}))
                if time.monotonic() >= deadline:
                    raise ApprovalDenied(f"approval_required:{stem}") from None
                time.sleep(0.2)
                continue
            except ValueError as exc:
                raise AuthorizationError("approval_malformed") from exc
            known = self.ledger.get(_validate_shape(auth)["authorization_id"])
            if known and known["status"] != "ISSUED":
                number += 1  # used before; the same work needs a new approval
                continue
            validate_authorization(auth, action=action, **scope)
            return auth if known else self.ledger.register(auth)


def issue_local_dev_authorization(*, ledger: AuthorizationLedger, action: str, **scope: Any) -> Dict[str, Any]:
    return LocalDevApprover(ledger).approve(action, scope)


class ReceiptLedger:
    """Receipt replay protection on its own ledger file. A receipt is stored only if the verifier accepts it."""

    def __init__(self, path: str | Path):
        self._ledger = AuthorizationLedger(path)

    def record(self, receipt: Dict[str, Any]) -> Dict[str, Any]:
        return self._ledger.record_receipt(receipt)

    def check(self, receipt_hash: str) -> Optional[Dict[str, Any]]:
        return self._ledger.receipt(receipt_hash)
