"""Stage 10.13 recovery-aware generation governor (execution side).

Replaces "re-run run_all() from the top and hope every protected write is new"
(the Stage 10.12 behaviour that produced `already_consumed_for_target`) with an
explicit operation journal that distinguishes:

  NEW                   no journal entry, token unused     -> consume budget once, write
  RECOVERED_COMMITTED   journal COMMITTED, same token,     -> verify on-disk hashes, no
                        disk matches manifest                 consumption, no write
  RESUME_INCOMPLETE     journal INTENT (authorized, the     -> no consumption; content must
                        writer crashed before commit),        hash to the manifest pinned at
                        same token                            intent time; bounded attempts
  authorization_replay  token already bound to another op  -> fail closed
  duplicate_generation  op already has authority, a       -> fail closed, token NOT consumed
                        different token is presented
  binding_mismatch:*    token bound to another op/target/  -> fail closed
                        outdir/grant/commit/config
  invalid_signature     token or grant not signed by the   -> fail closed
                        authority public key

Recovery never consumes budget and never creates authority: only the authority
(private key holder, see authority.py) can issue tokens.

Every fail-closed exit uses exit code 3 and prints one JSON object on stderr.
"""
from __future__ import annotations

import errno
import fcntl
import hashlib
import json
import os
import signal
import sqlite3
import sys
import time
from pathlib import Path

SCHEMA = "cain42.stage10_13.v1"
EXIT_FAIL_CLOSED = 3
EXIT_BARRIER = 4
GENESIS = "0" * 64
REGISTERED_BARRIERS = {"post_G0_pre_G1"}
FAULT_POINTS = {"after_intent", "mid_write", "before_commit_mark", "after_commit"}
PROTECTED_PREFIXES = ("generations/", "experiments/preregistrations/")

LEDGER_SCHEMA = """
CREATE TABLE IF NOT EXISTS grants (
 grant_id TEXT PRIMARY KEY, campaign_id TEXT, scope TEXT, max_operations INTEGER, max_generations INTEGER,
 expires_utc_epoch REAL, revoked INTEGER DEFAULT 0, consumed_operations INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS grant_consumptions (
 id INTEGER PRIMARY KEY AUTOINCREMENT, grant_id TEXT, operation TEXT, target_state TEXT, experiment_id TEXT,
 generation INTEGER, consumed_at_utc_epoch REAL, consumer TEXT, UNIQUE(grant_id, operation, target_state, generation));
CREATE TABLE IF NOT EXISTS artifact_manifest (
 id INTEGER PRIMARY KEY AUTOINCREMENT, grant_id TEXT, operation TEXT, target_state TEXT, artifact_path TEXT,
 artifact_sha256 TEXT, generation INTEGER, status TEXT, UNIQUE(grant_id, operation, artifact_path, generation));
CREATE TABLE IF NOT EXISTS g13_meta (k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS g13_executions (
 execution_id TEXT PRIMARY KEY, pid INTEGER, proc_starttime INTEGER, boot_id TEXT, started_at REAL,
 parent_execution_id TEXT, status TEXT, ended_at REAL, note TEXT);
CREATE TABLE IF NOT EXISTS g13_ops (
 op_key TEXT PRIMARY KEY, slot TEXT UNIQUE NOT NULL, auth_id TEXT UNIQUE NOT NULL, operation TEXT, generation INTEGER,
 target_rel TEXT, state TEXT CHECK(state IN ('INTENT','COMMITTED')), manifest_sha256 TEXT,
 consumption_id INTEGER UNIQUE NOT NULL, token_json TEXT NOT NULL, intent_execution TEXT, commit_execution TEXT,
 recovery_attempts INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS g13_artifacts (op_key TEXT, rel_path TEXT, sha256 TEXT, size INTEGER, PRIMARY KEY(op_key, rel_path));
CREATE TABLE IF NOT EXISTS g13_events (
 seq INTEGER PRIMARY KEY, ts REAL, execution_id TEXT, kind TEXT, body TEXT, prev_hash TEXT, hash TEXT);
"""


class GovernanceError(Exception):
    def __init__(self, code, **detail):
        super().__init__(code)
        self.code = code
        self.detail = detail


# ---------------------------------------------------------------- primitives
def canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def connect(path) -> sqlite3.Connection:
    """Rollback-journal mode (not WAL): a single self-contained file that a
    SIGKILL cannot split from its -wal sidecar; synchronous=FULL for durability."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(str(path), timeout=10, isolation_level=None)
    c.execute("PRAGMA journal_mode=DELETE")
    c.execute("PRAGMA synchronous=FULL")
    c.executescript(LEDGER_SCHEMA)
    return c


def event_hash(seq, ts, execution_id, kind, body, prev_hash) -> str:
    return sha256(canon([seq, ts, execution_id, kind, body, prev_hash]))


def append_event(c, execution_id, kind, body) -> str:
    row = c.execute("SELECT seq, hash FROM g13_events ORDER BY seq DESC LIMIT 1").fetchone()
    seq, prev = (row[0] + 1, row[1]) if row else (1, GENESIS)
    ts = time.time()
    b = json.dumps(body, sort_keys=True)
    h = event_hash(seq, ts, execution_id, kind, b, prev)
    c.execute("INSERT INTO g13_events(seq,ts,execution_id,kind,body,prev_hash,hash) VALUES(?,?,?,?,?,?,?)",
              (seq, ts, execution_id, kind, b, prev, h))
    return h


def verify_chain(c):
    prev = GENESIS
    n = 0
    for seq, ts, ex, kind, body, ph, h in c.execute(
            "SELECT seq,ts,execution_id,kind,body,prev_hash,hash FROM g13_events ORDER BY seq"):
        n += 1
        if seq != n or ph != prev or event_hash(seq, ts, ex, kind, body, ph) != h:
            raise GovernanceError("ledger_event_chain_broken", at_seq=seq)
        prev = h
    return prev, n


def verify_sig(pub_raw: bytes, record: dict) -> bool:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    body = {k: v for k, v in record.items() if k != "signature"}
    try:
        Ed25519PublicKey.from_public_bytes(pub_raw).verify(bytes.fromhex(str(record.get("signature", ""))), canon(body))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def proc_identity(pid=None):
    pid = pid or os.getpid()
    s = Path(f"/proc/{pid}/stat").read_text()
    starttime = int(s[s.rindex(")") + 2:].split()[19])
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    return pid, starttime, boot


def pid_alive_same(pid, starttime) -> bool:
    try:
        return proc_identity(pid)[1] == starttime
    except (FileNotFoundError, ProcessLookupError, IndexError, ValueError):
        return False


def _fsync_dir(d: Path):
    fd = os.open(str(d), os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def atomic_write(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".g13tmp")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        os.write(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp, path)
    _fsync_dir(path.parent)


def _env(name, default=None, required=False):
    v = os.environ.get(name, default)
    if required and not v:
        raise GovernanceError("missing_configuration", variable=name)
    return v


# ---------------------------------------------------------------- governor
class Governor:
    """One instance per OS process. Holds an exclusive flock on the ledger for its
    whole lifetime; the kernel releases it when the process dies (incl. SIGKILL),
    which is what makes 'the previous holder is dead' a sound recovery precondition."""

    def __init__(self, outdir: Path):
        self.outdir = Path(outdir).resolve()
        self.ledger_path = Path(_env("CAIN42_TRUSTED_LEDGER_PATH", required=True))
        self.pub_raw = bytes.fromhex(Path(_env("CAIN42_AUTHORITY_PUBKEY_PATH", required=True)).read_text().strip())
        self.token_dir = Path(_env("RSIX_AUTH_TOKEN_DIR", required=True))
        self.grant_id = _env("RSIX_GRANT_ID", required=True)
        self.experiment_id = _env("RSIX_EXPERIMENT_ID", required=True)
        self.source_commit = _env("RSIX_SOURCE_COMMIT", required=True)
        self.config_hash = _env("RSIX_CONFIG_HASH", required=True)
        self.max_recovery = int(_env("RSIX_MAX_RECOVERY_ATTEMPTS", "2"))
        self.max_executions = int(_env("RSIX_MAX_EXECUTIONS", "4"))
        self.fault = self._parse_fault(_env("RSIX_FAULT_INJECT", ""))
        self.execution_id = None
        self.parent_execution_id = None
        self._lock_fd = None
        self._batch = None
        self._acquire_lock()
        self._open_and_check()

    # -- setup -------------------------------------------------------------
    @staticmethod
    def _parse_fault(spec):
        if not spec:
            return None
        parts = spec.split(":")
        if parts[0] not in FAULT_POINTS or len(parts) < 2:
            raise GovernanceError("unregistered_fault_point", spec=spec)
        return {"point": parts[0], "slot": parts[1], "k": int(parts[2]) if len(parts) > 2 else 0}

    def _maybe_fault(self, point, slot, written=None):
        f = self.fault
        if f and f["point"] == point and f["slot"] == slot and (written is None or written == f["k"]):
            sys.stdout.flush()
            sys.stderr.flush()
            os.kill(os.getpid(), signal.SIGKILL)  # a genuine crash, not a simulated return
            time.sleep(10)  # unreachable

    def _acquire_lock(self):
        lock = str(self.ledger_path) + ".lock"
        fd = os.open(lock, os.O_CREAT | os.O_RDWR, 0o644)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            os.close(fd)
            if e.errno in (errno.EAGAIN, errno.EACCES):
                raise GovernanceError("concurrent_execution_lock_held", lock=lock)
            raise
        self._lock_fd = fd

    def _conn(self):
        return connect(self.ledger_path)

    def _open_and_check(self):
        if not self.ledger_path.exists():
            raise GovernanceError("ledger_missing", path=str(self.ledger_path))
        try:
            c = self._conn()
            ic = c.execute("PRAGMA integrity_check").fetchone()[0]
        except sqlite3.DatabaseError as e:
            raise GovernanceError("ledger_corrupt", error=str(e))
        if ic != "ok":
            raise GovernanceError("ledger_corrupt", integrity_check=ic)
        try:
            self.chain_head, _ = verify_chain(c)
            self.grant = self._check_grant(c)
            self._check_accounting(c)
            self._register_execution(c)
        except sqlite3.DatabaseError as e:
            raise GovernanceError("ledger_corrupt", error=str(e))
        finally:
            c.close()

    def _check_grant(self, c):
        row = c.execute("SELECT v FROM g13_meta WHERE k='grant'").fetchone()
        if not row:
            raise GovernanceError("grant_missing")
        grant = json.loads(row[0])
        if not verify_sig(self.pub_raw, grant):
            raise GovernanceError("invalid_signature", what="grant")
        file_grant = json.loads((self.token_dir / "grant.json").read_text())
        if canon(file_grant) != canon(grant):
            raise GovernanceError("grant_tampered", what="ledger_grant_differs_from_issued_grant")
        if grant["grant_id"] != self.grant_id:
            raise GovernanceError("binding_mismatch:grant_id")
        g = c.execute("SELECT campaign_id,scope,max_operations,max_generations,expires_utc_epoch,revoked,consumed_operations "
                      "FROM grants WHERE grant_id=?", (self.grant_id,)).fetchone()
        if not g:
            raise GovernanceError("unknown_grant")
        signed = (grant["campaign_id"], grant["scope"], grant["max_operations"], grant["max_generations"],
                  grant["expires_utc_epoch"])
        if tuple(g[:5]) != signed:
            raise GovernanceError("grant_tampered", ledger=list(g[:5]), signed=list(signed))
        if g[5]:
            raise GovernanceError("grant_revoked")
        self.grant_sha = sha256(canon(grant))
        return grant

    def _check_accounting(self, c):
        consumed = c.execute("SELECT consumed_operations FROM grants WHERE grant_id=?", (self.grant_id,)).fetchone()[0]
        rows = c.execute("SELECT id,operation,target_state,generation FROM grant_consumptions WHERE grant_id=? ORDER BY id",
                         (self.grant_id,)).fetchall()
        ops = c.execute("SELECT consumption_id,operation,generation,target_rel,token_json FROM g13_ops").fetchall()
        ev = c.execute("SELECT COUNT(*) FROM g13_events WHERE kind='AUTH_CONSUMED'").fetchone()[0]
        if consumed != len(rows) or consumed != len(ops) or consumed != ev:
            raise GovernanceError("budget_accounting_mismatch", consumed_operations=consumed,
                                  consumption_rows=len(rows), journal_ops=len(ops), consume_events=ev)
        if consumed > self.grant["max_operations"]:
            raise GovernanceError("budget_accounting_mismatch", reason="over_budget")
        by_id = {r[0]: r for r in rows}
        for cid, op, gen, trel, tj in ops:
            r = by_id.get(cid)
            if not r or r[1] != op or r[3] != gen or r[2] != str(self.outdir / trel):
                raise GovernanceError("ledger_inconsistent", consumption_id=cid)
            if not verify_sig(self.pub_raw, json.loads(tj)):
                raise GovernanceError("invalid_signature", what="journaled_token", consumption_id=cid)

    def _register_execution(self, c):
        pid, st, boot = proc_identity()
        c.execute("BEGIN IMMEDIATE")
        try:
            n = c.execute("SELECT COUNT(*) FROM g13_executions").fetchone()[0]
            if n >= self.max_executions:
                raise GovernanceError("restart_limit_exceeded", executions=n, limit=self.max_executions)
            # We hold the flock, so every RUNNING predecessor is dead. Confirm independently.
            parent = None
            for ex, ppid, pst, pboot in c.execute(
                    "SELECT execution_id,pid,proc_starttime,boot_id FROM g13_executions WHERE status='RUNNING' ORDER BY started_at").fetchall():
                if pboot == boot and pid_alive_same(ppid, pst):
                    raise GovernanceError("predecessor_still_alive", execution_id=ex, pid=ppid)
                c.execute("UPDATE g13_executions SET status='CRASHED', note='detected_by_successor' WHERE execution_id=?", (ex,))
                append_event(c, "governor", "CRASH_DETECTED", {"crashed_execution": ex, "pid": ppid, "proc_starttime": pst})
                parent = ex
            self.parent_execution_id = parent
            self.execution_id = sha256(f"{boot}|{pid}|{st}|{time.time_ns()}".encode())[:24]
            c.execute("INSERT INTO g13_executions(execution_id,pid,proc_starttime,boot_id,started_at,parent_execution_id,status) "
                      "VALUES(?,?,?,?,?,?,'RUNNING')", (self.execution_id, pid, st, boot, time.time(), parent))
            self.chain_head = append_event(c, self.execution_id, "EXEC_START",
                                           {"pid": pid, "proc_starttime": st, "boot_id": boot, "parent_execution_id": parent,
                                            "recovery": parent is not None})
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK")
            raise

    # -- tokens ------------------------------------------------------------
    def _load_token(self, slot, operation, generation, target_rel):
        p = self.token_dir / f"{slot}.json"
        if not p.exists():
            raise GovernanceError("missing_authorization", slot=slot)
        try:
            tok = json.loads(p.read_text())
        except ValueError:
            raise GovernanceError("invalid_authorization_format", slot=slot)
        if not verify_sig(self.pub_raw, tok):
            raise GovernanceError("invalid_signature", what="token", slot=slot)
        now = float(_env("RSIX_AUTH_NOW_UTC") or time.time())
        expect = {"schema": SCHEMA, "kind": "operation_authorization", "slot": slot, "operation": operation,
                  "generation": int(generation), "target_rel": target_rel, "outdir": str(self.outdir),
                  "grant_id": self.grant_id, "grant_sha256": self.grant_sha, "experiment_id": self.experiment_id,
                  "source_commit": self.source_commit, "config_hash": self.config_hash}
        for k, v in expect.items():
            if tok.get(k) != v:
                raise GovernanceError(f"binding_mismatch:{k}", slot=slot, token_value=tok.get(k), expected=v)
        if now > float(tok["expires_utc_epoch"]):
            raise GovernanceError("expired", slot=slot)
        return tok

    def op_key(self, slot, operation, generation, target_rel):
        return f"{self.grant_id}|{slot}|{operation}|{int(generation)}|{target_rel}"

    # -- status ------------------------------------------------------------
    def _verify_disk(self, c, key):
        bad = []
        for rel, h, size in c.execute("SELECT rel_path,sha256,size FROM g13_artifacts WHERE op_key=? ORDER BY rel_path", (key,)):
            p = self.outdir / rel
            if not p.is_file() or sha256(p.read_bytes()) != h:
                bad.append(rel)
        return bad

    def status(self, slot, operation, generation, target_rel):
        key = self.op_key(slot, operation, generation, target_rel)
        c = self._conn()
        try:
            row = c.execute("SELECT state, auth_id FROM g13_ops WHERE op_key=?", (key,)).fetchone()
            if row and row[0] == "COMMITTED":
                c.execute("BEGIN IMMEDIATE")
                bad = self._verify_disk(c, key)
                if bad:
                    c.execute("ROLLBACK")
                    raise GovernanceError("committed_artifact_tampered", slot=slot, files=bad[:10])
                append_event(c, self.execution_id, "RECOVERED_COMMITTED", {"slot": slot, "auth_id": row[1], "via": "status"})
                c.execute("COMMIT")
                return "COMMITTED"
            if row:
                return "INTENT"
            tdir = self.outdir / target_rel
            if target_rel != "." and tdir.exists() and any(p.is_file() for p in tdir.rglob("*")):
                raise GovernanceError("unaccounted_artifacts_present", slot=slot, target=target_rel)
            return "NONE"
        finally:
            c.close()

    # -- authorize ---------------------------------------------------------
    def _authorize(self, slot, operation, generation, target_rel, manifest, manifest_sha):
        """Returns mode in {NEW, RESUME_INCOMPLETE, RECOVERED_COMMITTED}. One transaction."""
        tok = self._load_token(slot, operation, generation, target_rel)
        key = self.op_key(slot, operation, generation, target_rel)
        target_abs = str(self.outdir / target_rel)
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            by_auth = c.execute("SELECT op_key FROM g13_ops WHERE auth_id=?", (tok["auth_id"],)).fetchone()
            if by_auth and by_auth[0] != key:
                raise GovernanceError("authorization_replay", auth_id=tok["auth_id"], bound_to=by_auth[0])
            row = c.execute("SELECT auth_id,state,manifest_sha256,recovery_attempts,intent_execution FROM g13_ops WHERE op_key=?",
                            (key,)).fetchone()
            if row:
                auth_id, state, msha, attempts, intent_ex = row
                if auth_id != tok["auth_id"]:
                    raise GovernanceError("duplicate_generation", slot=slot, existing_auth_id=auth_id,
                                          presented_auth_id=tok["auth_id"])
                if state == "COMMITTED":
                    bad = self._verify_disk(c, key)
                    if bad:
                        raise GovernanceError("committed_artifact_tampered", slot=slot, files=bad[:10])
                    append_event(c, self.execution_id, "RECOVERED_COMMITTED", {"slot": slot, "auth_id": auth_id})
                    c.execute("COMMIT")
                    return "RECOVERED_COMMITTED", tok
                if intent_ex == self.execution_id:
                    raise GovernanceError("duplicate_execution", slot=slot)
                if attempts >= self.max_recovery:
                    raise GovernanceError("recovery_attempts_exhausted", slot=slot, attempts=attempts)
                if msha is not None and manifest_sha is not None and msha != manifest_sha:
                    raise GovernanceError("recovery_content_mismatch", slot=slot, pinned=msha, recomputed=manifest_sha)
                c.execute("UPDATE g13_ops SET recovery_attempts=recovery_attempts+1, intent_execution=? WHERE op_key=?",
                          (self.execution_id, key))
                append_event(c, self.execution_id, "RECOVERY_RESUME",
                             {"slot": slot, "auth_id": auth_id, "attempt": attempts + 1, "prior_execution": intent_ex})
                c.execute("COMMIT")
                return "RESUME_INCOMPLETE", tok
            # ---- NEW: consume budget exactly once ----
            g = c.execute("SELECT max_operations,max_generations,expires_utc_epoch,revoked,consumed_operations FROM grants WHERE grant_id=?",
                          (self.grant_id,)).fetchone()
            now = float(_env("RSIX_AUTH_NOW_UTC") or time.time())
            if g[3]:
                raise GovernanceError("grant_revoked")
            if now > float(g[2]):
                raise GovernanceError("grant_expired")
            if int(generation) > int(g[1]):
                raise GovernanceError("generation_limit_exceeded", generation=generation)
            if int(g[4]) >= int(g[0]):
                raise GovernanceError("operation_budget_exhausted", consumed=g[4], max=g[0])
            if c.execute("SELECT 1 FROM grant_consumptions WHERE grant_id=? AND operation=? AND target_state=? AND generation=?",
                         (self.grant_id, operation, target_abs, int(generation))).fetchone():
                raise GovernanceError("ledger_inconsistent", reason="consumption_without_journal", slot=slot)
            cur = c.execute("INSERT INTO grant_consumptions(grant_id,operation,target_state,experiment_id,generation,consumed_at_utc_epoch,consumer) "
                            "VALUES(?,?,?,?,?,?,?)", (self.grant_id, operation, target_abs, self.experiment_id, int(generation), now,
                                                      f"g13:{self.execution_id}"))
            cid = cur.lastrowid
            c.execute("UPDATE grants SET consumed_operations=consumed_operations+1 WHERE grant_id=?", (self.grant_id,))
            c.execute("INSERT INTO g13_ops(op_key,slot,auth_id,operation,generation,target_rel,state,manifest_sha256,consumption_id,token_json,intent_execution) "
                      "VALUES(?,?,?,?,?,?,'INTENT',?,?,?,?)", (key, slot, tok["auth_id"], operation, int(generation), target_rel,
                                                              manifest_sha, cid, json.dumps(tok, sort_keys=True), self.execution_id))
            for rel, h, size in manifest or []:
                c.execute("INSERT INTO g13_artifacts(op_key,rel_path,sha256,size) VALUES(?,?,?,?)", (key, rel, h, size))
                c.execute("INSERT OR REPLACE INTO artifact_manifest(grant_id,operation,target_state,artifact_path,artifact_sha256,generation,status) "
                          "VALUES(?,?,?,?,?,?,'EXPECTED')", (self.grant_id, operation, target_abs, str(self.outdir / rel), h, int(generation)))
            append_event(c, self.execution_id, "AUTH_CONSUMED", {"slot": slot, "auth_id": tok["auth_id"], "consumption_id": cid,
                                                                 "manifest_sha256": manifest_sha})
            c.execute("COMMIT")
            return "NEW", tok
        except BaseException:
            try:
                c.execute("ROLLBACK")
            except sqlite3.OperationalError:
                pass
            raise
        finally:
            c.close()

    def _mark_committed(self, slot, key, operation, generation, target_rel):
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            bad = self._verify_disk(c, key)
            if bad:
                raise GovernanceError("post_write_verification_failed", slot=slot, files=bad[:10])
            c.execute("UPDATE g13_ops SET state='COMMITTED', commit_execution=? WHERE op_key=?", (self.execution_id, key))
            c.execute("UPDATE artifact_manifest SET status='COMMITTED' WHERE grant_id=? AND operation=? AND generation=? AND target_state=?",
                      (self.grant_id, operation, int(generation), str(self.outdir / target_rel)))
            append_event(c, self.execution_id, "COMMITTED", {"slot": slot})
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK")
            raise
        finally:
            c.close()

    # -- public: pinned-content operations (prereg, generations) -----------
    def commit(self, slot, operation, generation, target_rel, files: dict):
        """files: {name relative to target_rel: str|bytes}. Content is pinned in the
        ledger at intent time; a recovering writer must reproduce it exactly."""
        blobs = {}
        for name, content in files.items():
            rel = str(Path(target_rel) / name) if target_rel != "." else name
            blobs[rel] = content.encode() if isinstance(content, str) else bytes(content)
        manifest = sorted((rel, sha256(b), len(b)) for rel, b in blobs.items())
        manifest_sha = sha256(canon(manifest))
        mode, tok = self._authorize(slot, operation, generation, target_rel, manifest, manifest_sha)
        if mode == "RECOVERED_COMMITTED":
            return mode
        key = self.op_key(slot, operation, generation, target_rel)
        self._maybe_fault("after_intent", slot)
        for i, (rel, b) in enumerate(sorted(blobs.items())):
            atomic_write(self.outdir / rel, b)
            self._maybe_fault("mid_write", slot, written=i + 1)
        self._maybe_fault("before_commit_mark", slot)
        self._mark_committed(slot, key, operation, generation, target_rel)
        self._maybe_fault("after_commit", slot)
        return mode

    # -- public: derived-output batch (post-run analysis) -------------------
    def begin_batch(self, slot, operation, generation, target_rel="."):
        """Analysis outputs are derived from committed generations and include
        timestamps, so their content is pinned at commit, not at intent. A resumed
        batch is re-derived under the same single authorization."""
        mode, _ = self._authorize(slot, operation, generation, target_rel, None, None)
        if mode == "RECOVERED_COMMITTED":
            return mode
        key = self.op_key(slot, operation, generation, target_rel)
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            c.execute("DELETE FROM g13_artifacts WHERE op_key=?", (key,))
            c.execute("COMMIT")
        finally:
            c.close()
        self._batch = {"slot": slot, "key": key, "operation": operation, "generation": generation,
                       "target_rel": target_rel, "files": {}}
        return mode

    def batch_write(self, path, data):
        if self._batch is None:
            raise GovernanceError("write_outside_authorized_operation", path=str(path))
        p = Path(path).resolve()
        try:
            rel = str(p.relative_to(self.outdir))
        except ValueError:
            raise GovernanceError("write_outside_outdir", path=str(p))
        if rel.startswith(PROTECTED_PREFIXES) or rel.startswith(".cain42"):
            raise GovernanceError("batch_write_to_protected_state", path=rel)
        b = data.encode() if isinstance(data, str) else bytes(data)
        atomic_write(p, b)
        self._batch["files"][rel] = (sha256(b), len(b))
        self._maybe_fault("mid_write", self._batch["slot"], written=len(self._batch["files"]))

    def end_batch(self):
        bt = self._batch
        manifest = sorted((rel, h, n) for rel, (h, n) in bt["files"].items())
        msha = sha256(canon(manifest))
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            for rel, h, n in manifest:
                c.execute("INSERT INTO g13_artifacts(op_key,rel_path,sha256,size) VALUES(?,?,?,?)", (bt["key"], rel, h, n))
            c.execute("UPDATE g13_ops SET manifest_sha256=? WHERE op_key=?", (msha, bt["key"]))
            c.execute("COMMIT")
        finally:
            c.close()
        self._maybe_fault("before_commit_mark", bt["slot"])
        self._mark_committed(bt["slot"], bt["key"], bt["operation"], bt["generation"], bt["target_rel"])
        self._batch = None

    # -- barrier -----------------------------------------------------------
    def barrier(self, name, require_committed=()):
        if name not in REGISTERED_BARRIERS:
            raise GovernanceError("unregistered_barrier", name=name)
        if _env("RSIX_BARRIER_AT") != name:
            return
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            for slot in require_committed:
                r = c.execute("SELECT state, op_key FROM g13_ops WHERE slot=?", (slot,)).fetchone()
                if not r or r[0] != "COMMITTED" or self._verify_disk(c, r[1]):
                    raise GovernanceError("barrier_precondition_failed", slot=slot)
            head = append_event(c, self.execution_id, "BARRIER_REACHED", {"barrier": name})
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK")
            raise
        finally:
            c.close()
        pid, st, _ = proc_identity()
        here = Path(__file__).resolve().parent
        import importlib.util as iu
        spec = iu.spec_from_file_location("_g13_bounded", str(here / "bounded_proc.py"))
        bp = iu.module_from_spec(spec)
        spec.loader.exec_module(bp)
        bp.child_barrier(name, {"execution_id": self.execution_id, "pid": pid, "proc_starttime": st, "chain_head": head})

    # -- teardown ----------------------------------------------------------
    def close(self, status="COMPLETED", note=None):
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            c.execute("UPDATE g13_executions SET status=?, ended_at=?, note=? WHERE execution_id=?",
                      (status, time.time(), note, self.execution_id))
            append_event(c, self.execution_id, "EXEC_END", {"status": status, "note": note})
            c.execute("COMMIT")
        finally:
            c.close()
            if self._lock_fd is not None:
                os.close(self._lock_fd)
                self._lock_fd = None


def fail_closed(err: GovernanceError, gov: Governor | None = None):
    """Report and exit (code 3). The ledger is only written to if it was verified
    trustworthy when this process opened it; corruption-class errors never write."""
    msg = {"ok": False, "fail_closed": True, "error": err.code, **err.detail}
    if gov is not None and gov.execution_id and not err.code.startswith(("ledger_", "budget_", "grant_tampered")):
        try:
            gov.close("FAILED_CLOSED", note=err.code)
        except Exception as e:  # report, but still exit fail-closed
            msg["close_error"] = repr(e)
    print(json.dumps(msg, sort_keys=True, default=str), file=sys.stderr, flush=True)
    raise SystemExit(EXIT_FAIL_CLOSED)
