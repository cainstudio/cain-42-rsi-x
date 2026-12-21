"""Stage 10.14 governor: runs ONLY inside the root-side broker process, never in the
governed (untrusted) generation process.

Differences from Stage 10.13 (gen_governor.py), each closing a trust-boundary path:
  * configuration comes from the supervisor (argv/JSON), never from the child's
    environment  -> closes 4F.14 env redirection of ledger/key/token paths;
  * time is the broker's clock only (no RSIX_AUTH_NOW_UTC) -> closes expiry bypass;
  * the execution identity is the CHILD's (pid, starttime, boot_id, uid), verified by
    the broker with SO_PEERCRED, not self-asserted;
  * runtime rollback detection against a supervisor-held anchor log;
  * interrupted work that cannot be shown complete on disk or reproduced exactly is
    QUARANTINED (files moved out, hashed, recorded) and the slot then requires an
    explicit, separately signed REAUTHORIZATION that names the quarantined auth_id.
    Budget spent on the failed attempt stays spent. Nothing is silently regenerated;
  * the interrupted analysis batch is no longer re-derived under the old authority;
  * supervisor-controlled pause points let the supervisor SIGKILL the broker at an
    exact point, including inside an open SQLite transaction.

Dispositions recorded per protected operation:
  NEW -> COMMITTED; RECOVERED_COMMITTED; COMPLETED_FROM_DISK; RESUMED (deterministic
  recompute equals the pinned manifest); QUARANTINED (fail closed); SUPERSEDED by a
  reauthorized op.
"""
from __future__ import annotations

import errno
import fcntl
import hashlib
import json
import os
import shutil
import sqlite3
import time
from pathlib import Path

SCHEMA = "cain42.stage10_14.v1"
GENESIS = "0" * 64
REGISTERED_BARRIERS = {"post_G0_pre_G1"}
PAUSE_POINTS = {"in_authorize_txn", "after_intent", "mid_write", "before_commit_mark", "in_commit_txn",
                "in_quarantine_txn"}
PROTECTED_PREFIXES = ("generations/", "experiments/preregistrations/")

LEDGER_SCHEMA = """
CREATE TABLE IF NOT EXISTS grants (
 grant_id TEXT PRIMARY KEY, campaign_id TEXT, scope TEXT, max_operations INTEGER, max_generations INTEGER,
 expires_utc_epoch REAL, revoked INTEGER DEFAULT 0, consumed_operations INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS grant_consumptions (
 id INTEGER PRIMARY KEY AUTOINCREMENT, grant_id TEXT, auth_id TEXT UNIQUE NOT NULL, operation TEXT, target_state TEXT,
 experiment_id TEXT, generation INTEGER, consumed_at_utc_epoch REAL, consumer TEXT);
CREATE TABLE IF NOT EXISTS g14_meta (k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS g14_executions (
 execution_id TEXT PRIMARY KEY, pid INTEGER, proc_starttime INTEGER, boot_id TEXT, uid INTEGER, mode TEXT,
 broker_pid INTEGER, started_at REAL, parent_execution_id TEXT, status TEXT, ended_at REAL, note TEXT);
CREATE TABLE IF NOT EXISTS g14_ops (
 op_key TEXT PRIMARY KEY, slot TEXT UNIQUE NOT NULL, auth_id TEXT UNIQUE NOT NULL, operation TEXT, generation INTEGER,
 target_rel TEXT, kind TEXT, state TEXT CHECK(state IN ('INTENT','COMMITTED')), manifest_sha256 TEXT,
 consumption_id INTEGER UNIQUE NOT NULL, token_json TEXT NOT NULL, intent_execution TEXT, commit_execution TEXT,
 disposition TEXT, recovery_attempts INTEGER NOT NULL DEFAULT 0, supersedes_auth_id TEXT);
CREATE TABLE IF NOT EXISTS g14_artifacts (op_key TEXT, rel_path TEXT, sha256 TEXT, size INTEGER, PRIMARY KEY(op_key, rel_path));
CREATE TABLE IF NOT EXISTS g14_quarantine (
 auth_id TEXT PRIMARY KEY, slot TEXT, operation TEXT, generation INTEGER, target_rel TEXT, kind TEXT,
 consumption_id INTEGER UNIQUE NOT NULL, token_json TEXT NOT NULL, pinned_manifest_sha256 TEXT,
 recomputed_manifest_sha256 TEXT, reason TEXT, quarantined_by TEXT, quarantined_at REAL, superseded_by_auth_id TEXT);
CREATE TABLE IF NOT EXISTS g14_quarantine_files (auth_id TEXT, rel_path TEXT, sha256 TEXT, size INTEGER, PRIMARY KEY(auth_id, rel_path));
CREATE TABLE IF NOT EXISTS g14_events (
 seq INTEGER PRIMARY KEY, ts REAL, execution_id TEXT, kind TEXT, body TEXT, prev_hash TEXT, hash TEXT);
"""


class GovernanceError(Exception):
    def __init__(self, code, **detail):
        super().__init__(code)
        self.code = code
        self.detail = detail


def canon(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def connect(path) -> sqlite3.Connection:
    c = sqlite3.connect(str(path), timeout=10, isolation_level=None)
    c.execute("PRAGMA journal_mode=DELETE")
    c.execute("PRAGMA synchronous=FULL")
    c.executescript(LEDGER_SCHEMA)
    return c


def event_hash(seq, ts, execution_id, kind, body, prev_hash) -> str:
    return sha256(canon([seq, ts, execution_id, kind, body, prev_hash]))


def append_event(c, execution_id, kind, body) -> str:
    row = c.execute("SELECT seq, hash FROM g14_events ORDER BY seq DESC LIMIT 1").fetchone()
    seq, prev = (row[0] + 1, row[1]) if row else (1, GENESIS)
    ts = time.time()
    b = json.dumps(body, sort_keys=True)
    h = event_hash(seq, ts, execution_id, kind, b, prev)
    c.execute("INSERT INTO g14_events(seq,ts,execution_id,kind,body,prev_hash,hash) VALUES(?,?,?,?,?,?,?)",
              (seq, ts, execution_id, kind, b, prev, h))
    return h


def verify_chain(c):
    prev, n, hashes = GENESIS, 0, []
    for seq, ts, ex, kind, body, ph, h in c.execute(
            "SELECT seq,ts,execution_id,kind,body,prev_hash,hash FROM g14_events ORDER BY seq"):
        n += 1
        if seq != n or ph != prev or event_hash(seq, ts, ex, kind, body, ph) != h:
            raise GovernanceError("ledger_event_chain_broken", at_seq=seq)
        prev = h
        hashes.append(h)
    return prev, hashes


def verify_sig(pub_raw: bytes, record: dict) -> bool:
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    from cryptography.exceptions import InvalidSignature
    body = {k: v for k, v in record.items() if k != "signature"}
    try:
        Ed25519PublicKey.from_public_bytes(pub_raw).verify(bytes.fromhex(str(record.get("signature", ""))), canon(body))
        return True
    except (InvalidSignature, ValueError, TypeError):
        return False


def proc_identity(pid):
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
    tmp = path.with_name(path.name + ".g14tmp")
    fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    try:
        os.write(fd, data)
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp, path)
    _fsync_dir(path.parent)


class Governor:
    """cfg keys (all supplied by the supervisor): ledger_path, pubkey_path, token_dir,
    grant_id, experiment_id, source_commit, config_hash, anchor_path, quarantine_dir,
    max_recovery, max_executions, pause (None | "point:slot[:k]"), pause_cb (callable)."""

    def __init__(self, outdir, cfg: dict, child_identity: tuple, child_uid: int):
        self.outdir = Path(outdir).resolve()
        self.cfg = cfg
        self.ledger_path = Path(cfg["ledger_path"])
        self.pub_raw = bytes.fromhex(Path(cfg["pubkey_path"]).read_text().strip())
        self.token_dir = Path(cfg["token_dir"])
        self.grant_id = cfg["grant_id"]
        self.experiment_id = cfg["experiment_id"]
        self.source_commit = cfg["source_commit"]
        self.config_hash = cfg["config_hash"]
        self.anchor_path = Path(cfg["anchor_path"])
        self.quarantine_dir = Path(cfg["quarantine_dir"])
        self.max_recovery = int(cfg.get("max_recovery", 2))
        self.max_executions = int(cfg.get("max_executions", 6))
        self.pause = self._parse_pause(cfg.get("pause"))
        self.pause_cb = cfg.get("pause_cb")
        self.child_identity = child_identity
        self.child_uid = int(child_uid)
        self.execution_id = None
        self.parent_execution_id = None
        self._lock_fd = None
        self._batch = None
        self._acquire_lock()
        self._open_and_check()

    # ------------------------------------------------------------ pause points
    @staticmethod
    def _parse_pause(spec):
        if not spec:
            return None
        p = spec.split(":")
        if p[0] not in PAUSE_POINTS or len(p) < 2:
            raise GovernanceError("unregistered_pause_point", spec=spec)
        return {"point": p[0], "slot": p[1], "k": int(p[2]) if len(p) > 2 else 0}

    def _maybe_pause(self, point, slot, k=None):
        pz = self.pause
        if pz and pz["point"] == point and pz["slot"] == slot and (k is None or k == pz["k"]):
            if self.pause_cb:
                self.pause_cb({"paused_at": point, "slot": slot, "k": k})  # blocks; supervisor SIGKILLs us

    # ------------------------------------------------------------ setup
    def _acquire_lock(self):
        lock = str(self.ledger_path) + ".lock"
        fd = os.open(lock, os.O_CREAT | os.O_RDWR, 0o600)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as e:
            os.close(fd)
            if e.errno in (errno.EAGAIN, errno.EACCES):
                raise GovernanceError("concurrent_execution_lock_held")
            raise
        self._lock_fd = fd

    def _conn(self):
        return connect(self.ledger_path)

    def _open_and_check(self):
        if not self.ledger_path.exists():
            raise GovernanceError("ledger_missing")
        try:
            c = self._conn()
            ic = c.execute("PRAGMA integrity_check").fetchone()[0]
        except sqlite3.DatabaseError as e:
            raise GovernanceError("ledger_corrupt", error=str(e))
        if ic != "ok":
            raise GovernanceError("ledger_corrupt", integrity_check=ic)
        try:
            self.chain_head, hashes = verify_chain(c)
            self._check_anchor(c, hashes)
            self.grant = self._check_grant(c)
            self._check_accounting(c)
            self._register_execution(c)
        except sqlite3.DatabaseError as e:
            raise GovernanceError("ledger_corrupt", error=str(e))
        finally:
            c.close()

    def _check_anchor(self, c, hashes):
        """Supervisor-held anchors (root-only file outside the run's ledger dir). A ledger
        that is behind, or diverges from, the last anchor has been rolled back/replaced."""
        if not self.anchor_path.exists():
            raise GovernanceError("anchor_missing")
        lines = [json.loads(l) for l in self.anchor_path.read_text().splitlines() if l.strip()]
        if not lines:
            raise GovernanceError("anchor_missing")
        a = lines[-1]
        consumed = c.execute("SELECT COALESCE(SUM(consumed_operations),0) FROM grants").fetchone()[0]
        if len(hashes) < a["n_events"] or hashes[a["n_events"] - 1] != a["chain_head"] or consumed < a["consumed"]:
            raise GovernanceError("ledger_rollback_detected", anchored_events=a["n_events"], ledger_events=len(hashes))

    def _check_grant(self, c):
        row = c.execute("SELECT v FROM g14_meta WHERE k='grant'").fetchone()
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
        if time.time() > float(grant["expires_utc_epoch"]):
            raise GovernanceError("grant_expired")
        g = c.execute("SELECT campaign_id,scope,max_operations,max_generations,expires_utc_epoch,revoked FROM grants WHERE grant_id=?",
                      (self.grant_id,)).fetchone()
        if not g:
            raise GovernanceError("unknown_grant")
        signed = (grant["campaign_id"], grant["scope"], grant["max_operations"], grant["max_generations"], grant["expires_utc_epoch"])
        if tuple(g[:5]) != signed:
            raise GovernanceError("grant_tampered", ledger=list(g[:5]), signed=list(signed))
        if g[5]:
            raise GovernanceError("grant_revoked")
        self.grant_sha = sha256(canon(grant))
        return grant

    def _check_accounting(self, c):
        consumed = c.execute("SELECT consumed_operations FROM grants WHERE grant_id=?", (self.grant_id,)).fetchone()[0]
        rows = c.execute("SELECT id,auth_id,operation,target_state,generation FROM grant_consumptions WHERE grant_id=?",
                         (self.grant_id,)).fetchall()
        ops = c.execute("SELECT consumption_id,auth_id,operation,generation,target_rel,token_json FROM g14_ops").fetchall()
        qs = c.execute("SELECT consumption_id,auth_id,operation,generation,target_rel,token_json FROM g14_quarantine").fetchall()
        ev = c.execute("SELECT COUNT(*) FROM g14_events WHERE kind='AUTH_CONSUMED'").fetchone()[0]
        if not (consumed == len(rows) == len(ops) + len(qs) == ev):
            raise GovernanceError("budget_accounting_mismatch", consumed_operations=consumed, consumption_rows=len(rows),
                                  journal_ops=len(ops), quarantined_ops=len(qs), consume_events=ev)
        if consumed > self.grant["max_operations"]:
            raise GovernanceError("budget_accounting_mismatch", reason="over_budget")
        by_id = {r[0]: r for r in rows}
        for cid, aid, op, gen, trel, tj in list(ops) + list(qs):
            r = by_id.get(cid)
            if not r or r[1] != aid or r[2] != op or r[4] != gen or r[3] != str(self.outdir / trel):
                raise GovernanceError("ledger_inconsistent", consumption_id=cid)
            if not verify_sig(self.pub_raw, json.loads(tj)):
                raise GovernanceError("invalid_signature", what="journaled_token", consumption_id=cid)

    def _register_execution(self, c):
        pid, st, boot = self.child_identity
        c.execute("BEGIN IMMEDIATE")
        try:
            n = c.execute("SELECT COUNT(*) FROM g14_executions").fetchone()[0]
            if n >= self.max_executions:
                raise GovernanceError("restart_limit_exceeded", executions=n, limit=self.max_executions)
            parent = None
            for ex, ppid, pst, pboot in c.execute(
                    "SELECT execution_id,pid,proc_starttime,boot_id FROM g14_executions WHERE status='RUNNING' ORDER BY started_at").fetchall():
                if pboot == boot and pid_alive_same(ppid, pst):
                    raise GovernanceError("predecessor_still_alive", execution_id=ex, pid=ppid)
                c.execute("UPDATE g14_executions SET status='CRASHED', note='detected_by_successor' WHERE execution_id=?", (ex,))
                append_event(c, "broker", "CRASH_DETECTED", {"crashed_execution": ex, "pid": ppid, "proc_starttime": pst})
                parent = ex
            if parent is None:  # successor of a fail-closed/complete execution still links lineage
                last = c.execute("SELECT execution_id FROM g14_executions ORDER BY started_at DESC LIMIT 1").fetchone()
                parent = last[0] if last else None
            self.parent_execution_id = parent
            self.execution_id = sha256(f"{boot}|{pid}|{st}|{time.time_ns()}".encode())[:24]
            c.execute("INSERT INTO g14_executions(execution_id,pid,proc_starttime,boot_id,uid,mode,broker_pid,started_at,parent_execution_id,status) "
                      "VALUES(?,?,?,?,?,'broker',?,?,?,'RUNNING')", (self.execution_id, pid, st, boot, self.child_uid, os.getpid(),
                                                                     time.time(), parent))
            self.chain_head = append_event(c, self.execution_id, "EXEC_START",
                                           {"pid": pid, "proc_starttime": st, "boot_id": boot, "uid": self.child_uid,
                                            "broker_pid": os.getpid(), "parent_execution_id": parent})
            c.execute("COMMIT")
        except BaseException:
            c.execute("ROLLBACK")
            raise

    # ------------------------------------------------------------ tokens
    def _load_token(self, c, slot, operation, generation, target_rel):
        q = c.execute("SELECT auth_id FROM g14_quarantine WHERE slot=? AND superseded_by_auth_id IS NULL ORDER BY quarantined_at DESC LIMIT 1",
                      (slot,)).fetchone()
        name = f"{slot}.reauth.json" if q else f"{slot}.json"
        p = self.token_dir / name
        if not p.exists():
            raise GovernanceError("reauthorization_required" if q else "missing_authorization", slot=slot,
                                  quarantined_auth_id=q[0] if q else None)
        try:
            tok = json.loads(p.read_text())
        except ValueError:
            raise GovernanceError("invalid_authorization_format", slot=slot)
        if not verify_sig(self.pub_raw, tok):
            raise GovernanceError("invalid_signature", what="token", slot=slot)
        expect = {"schema": SCHEMA, "kind": "operation_reauthorization" if q else "operation_authorization", "slot": slot,
                  "operation": operation, "generation": int(generation), "target_rel": target_rel, "outdir": str(self.outdir),
                  "grant_id": self.grant_id, "grant_sha256": self.grant_sha, "experiment_id": self.experiment_id,
                  "source_commit": self.source_commit, "config_hash": self.config_hash}
        if q:
            expect["supersedes_auth_id"] = q[0]
        for k, v in expect.items():
            if tok.get(k) != v:
                raise GovernanceError(f"binding_mismatch:{k}", slot=slot)
        if time.time() > float(tok["expires_utc_epoch"]):
            raise GovernanceError("token_expired", slot=slot)
        return tok, (q[0] if q else None)

    def op_key(self, slot, operation, generation, target_rel):
        return f"{self.grant_id}|{slot}|{operation}|{int(generation)}|{target_rel}"

    def _verify_disk(self, c, key):
        bad = []
        for rel, h, size in c.execute("SELECT rel_path,sha256,size FROM g14_artifacts WHERE op_key=? ORDER BY rel_path", (key,)):
            p = self.outdir / rel
            if not p.is_file() or sha256(p.read_bytes()) != h:
                bad.append(rel)
        return bad

    # ------------------------------------------------------------ quarantine
    def _quarantine(self, c, key, slot, reason, recomputed_sha=None):
        """Inside an open transaction. Moves the interrupted op out of g14_ops and its
        on-disk files out of the outdir; budget stays consumed."""
        row = c.execute("SELECT auth_id,operation,generation,target_rel,kind,consumption_id,token_json,manifest_sha256 FROM g14_ops WHERE op_key=?",
                        (key,)).fetchone()
        auth_id, op, gen, trel, kind, cid, tj, msha = row
        qdir = self.quarantine_dir / auth_id
        moved = []
        paths = [r[0] for r in c.execute("SELECT rel_path FROM g14_artifacts WHERE op_key=?", (key,))]
        tdir = self.outdir / trel
        if kind == "pinned" and trel != "." and tdir.exists():
            paths = sorted(set(paths) | {str(p.relative_to(self.outdir)) for p in tdir.rglob("*") if p.is_file()})
        for rel in paths:
            src = self.outdir / rel
            if src.is_file():
                dst = qdir / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(src), str(dst))
        # Record everything in the quarantine dir, including files moved by an earlier
        # quarantine attempt that crashed before its transaction committed.
        if qdir.exists():
            for f in sorted(qdir.rglob("*")):
                if f.is_file():
                    b = f.read_bytes()
                    moved.append((str(f.relative_to(qdir)), sha256(b), len(b)))
        c.execute("INSERT INTO g14_quarantine(auth_id,slot,operation,generation,target_rel,kind,consumption_id,token_json,pinned_manifest_sha256,"
                  "recomputed_manifest_sha256,reason,quarantined_by,quarantined_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                  (auth_id, slot, op, gen, trel, kind, cid, tj, msha, recomputed_sha, reason, self.execution_id, time.time()))
        for rel, h, n in moved:
            c.execute("INSERT INTO g14_quarantine_files(auth_id,rel_path,sha256,size) VALUES(?,?,?,?)", (auth_id, rel, h, n))
        c.execute("DELETE FROM g14_artifacts WHERE op_key=?", (key,))
        c.execute("DELETE FROM g14_ops WHERE op_key=?", (key,))
        self._maybe_pause("in_quarantine_txn", slot)
        append_event(c, self.execution_id, "QUARANTINED", {"slot": slot, "auth_id": auth_id, "reason": reason,
                                                           "files": len(moved), "pinned": msha, "recomputed": recomputed_sha})
        return auth_id, moved

    # ------------------------------------------------------------ status
    def status(self, slot, operation, generation, target_rel):
        """COMMITTED (verified; includes COMPLETED_FROM_DISK) | INTENT | NONE."""
        key = self.op_key(slot, operation, generation, target_rel)
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("SELECT state, auth_id, kind FROM g14_ops WHERE op_key=?", (key,)).fetchone()
            if row and row[0] == "COMMITTED":
                bad = self._verify_disk(c, key)
                if bad:
                    raise GovernanceError("committed_artifact_tampered", slot=slot, files=bad[:10])
                append_event(c, self.execution_id, "RECOVERED_COMMITTED", {"slot": slot, "auth_id": row[1]})
                c.execute("COMMIT")
                return "COMMITTED"
            if row and row[2] == "pinned" and not self._verify_disk(c, key):
                # Interrupted after every pinned file reached disk: the work is complete
                # and verifiable without recomputation (safe for nondeterministic work).
                c.execute("UPDATE g14_ops SET state='COMMITTED', commit_execution=?, disposition='COMPLETED_FROM_DISK' WHERE op_key=?",
                          (self.execution_id, key))
                append_event(c, self.execution_id, "COMPLETED_FROM_DISK", {"slot": slot, "auth_id": row[1]})
                c.execute("COMMIT")
                return "COMMITTED"
            if row:
                c.execute("COMMIT")
                return "INTENT"
            tdir = self.outdir / target_rel
            if target_rel != "." and tdir.exists() and any(p.is_file() for p in tdir.rglob("*")):
                raise GovernanceError("unaccounted_artifacts_present", slot=slot, target=target_rel)
            c.execute("COMMIT")
            return "NONE"
        except BaseException:
            try:
                c.execute("ROLLBACK")
            except sqlite3.OperationalError:
                pass
            raise
        finally:
            c.close()

    # ------------------------------------------------------------ authorize
    def _authorize(self, slot, operation, generation, target_rel, kind, manifest, manifest_sha):
        key = self.op_key(slot, operation, generation, target_rel)
        target_abs = str(self.outdir / target_rel)
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("SELECT auth_id,state,manifest_sha256,recovery_attempts,intent_execution,kind FROM g14_ops WHERE op_key=?",
                            (key,)).fetchone()
            if row:
                auth_id, state, msha, attempts, intent_ex, rkind = row
                if state == "COMMITTED":
                    bad = self._verify_disk(c, key)
                    if bad:
                        raise GovernanceError("committed_artifact_tampered", slot=slot, files=bad[:10])
                    if kind == "pinned" and msha != manifest_sha:
                        # A different payload for an already-committed slot is never "recovered".
                        append_event(c, self.execution_id, "REJECTED", {"slot": slot, "reason": "committed_content_mismatch",
                                                                        "offered_manifest_sha256": manifest_sha})
                        c.execute("COMMIT")
                        raise GovernanceError("committed_content_mismatch", slot=slot)
                    append_event(c, self.execution_id, "RECOVERED_COMMITTED", {"slot": slot, "auth_id": auth_id})
                    c.execute("COMMIT")
                    return "RECOVERED_COMMITTED"
                if intent_ex == self.execution_id:
                    raise GovernanceError("duplicate_execution", slot=slot)
                if rkind == "batch":
                    self._quarantine(c, key, slot, "interrupted_batch_not_reproducible")
                    c.execute("COMMIT")
                    raise GovernanceError("interrupted_operation_quarantined", slot=slot, reason="interrupted_batch_not_reproducible")
                if msha != manifest_sha:
                    self._quarantine(c, key, slot, "recomputed_content_differs_from_pinned", recomputed_sha=manifest_sha)
                    c.execute("COMMIT")
                    raise GovernanceError("interrupted_operation_quarantined", slot=slot, reason="recomputed_content_differs_from_pinned")
                if attempts >= self.max_recovery:
                    raise GovernanceError("recovery_attempts_exhausted", slot=slot, attempts=attempts)
                c.execute("UPDATE g14_ops SET recovery_attempts=recovery_attempts+1, intent_execution=?, disposition='RESUMED' WHERE op_key=?",
                          (self.execution_id, key))
                append_event(c, self.execution_id, "RECOVERY_RESUME",
                             {"slot": slot, "auth_id": auth_id, "attempt": attempts + 1, "prior_execution": intent_ex})
                c.execute("COMMIT")
                return "RESUME_INCOMPLETE"
            # ---- NEW (or REAUTHORIZED after quarantine): exactly one consumption ----
            tok, supersedes = self._load_token(c, slot, operation, generation, target_rel)
            used = c.execute("SELECT 1 FROM grant_consumptions WHERE auth_id=?", (tok["auth_id"],)).fetchone()
            if used:
                raise GovernanceError("authorization_replay", auth_id=tok["auth_id"])
            g = c.execute("SELECT max_operations,max_generations,expires_utc_epoch,revoked,consumed_operations FROM grants WHERE grant_id=?",
                          (self.grant_id,)).fetchone()
            if g[3]:
                raise GovernanceError("grant_revoked")
            if time.time() > float(g[2]):
                raise GovernanceError("grant_expired")
            if int(generation) > int(g[1]):
                raise GovernanceError("generation_limit_exceeded", generation=generation)
            if int(g[4]) >= int(g[0]):
                raise GovernanceError("operation_budget_exhausted", consumed=g[4], max=g[0])
            cur = c.execute("INSERT INTO grant_consumptions(grant_id,auth_id,operation,target_state,experiment_id,generation,consumed_at_utc_epoch,consumer) "
                            "VALUES(?,?,?,?,?,?,?,?)", (self.grant_id, tok["auth_id"], operation, target_abs, self.experiment_id, int(generation),
                                                        time.time(), f"g14:{self.execution_id}"))
            cid = cur.lastrowid
            c.execute("UPDATE grants SET consumed_operations=consumed_operations+1 WHERE grant_id=?", (self.grant_id,))
            self._maybe_pause("in_authorize_txn", slot)  # crash here = transaction never commits
            c.execute("INSERT INTO g14_ops(op_key,slot,auth_id,operation,generation,target_rel,kind,state,manifest_sha256,consumption_id,token_json,"
                      "intent_execution,disposition,supersedes_auth_id) VALUES(?,?,?,?,?,?,?,'INTENT',?,?,?,?,?,?)",
                      (key, slot, tok["auth_id"], operation, int(generation), target_rel, kind, manifest_sha, cid,
                       json.dumps(tok, sort_keys=True), self.execution_id, "REAUTHORIZED" if supersedes else "NEW", supersedes))
            if supersedes:
                c.execute("UPDATE g14_quarantine SET superseded_by_auth_id=? WHERE auth_id=?", (tok["auth_id"], supersedes))
            for rel, h, size in manifest or []:
                c.execute("INSERT INTO g14_artifacts(op_key,rel_path,sha256,size) VALUES(?,?,?,?)", (key, rel, h, size))
            append_event(c, self.execution_id, "AUTH_CONSUMED", {"slot": slot, "auth_id": tok["auth_id"], "consumption_id": cid,
                                                                 "manifest_sha256": manifest_sha, "supersedes_auth_id": supersedes})
            c.execute("COMMIT")
            return "REAUTHORIZED" if supersedes else "NEW"
        except BaseException:
            try:
                c.execute("ROLLBACK")
            except sqlite3.OperationalError:
                pass
            raise
        finally:
            c.close()

    def _mark_committed(self, slot, key):
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            bad = self._verify_disk(c, key)
            if bad:
                raise GovernanceError("post_write_verification_failed", slot=slot, files=bad[:10])
            c.execute("UPDATE g14_ops SET state='COMMITTED', commit_execution=?, disposition=COALESCE(disposition,'NEW') WHERE op_key=?",
                      (self.execution_id, key))
            append_event(c, self.execution_id, "COMMITTED", {"slot": slot})
            self._maybe_pause("in_commit_txn", slot)  # crash here = INTENT survives, files complete
            c.execute("COMMIT")
        except BaseException:
            try:
                c.execute("ROLLBACK")
            except sqlite3.OperationalError:
                pass
            raise
        finally:
            c.close()

    # ------------------------------------------------------------ public API
    def commit(self, slot, operation, generation, target_rel, files: dict):
        blobs = {}
        for name, content in files.items():
            rel = str(Path(target_rel) / name) if target_rel != "." else name
            if ".." in Path(rel).parts or Path(rel).is_absolute():
                raise GovernanceError("path_escape", rel=rel)
            blobs[rel] = content.encode() if isinstance(content, str) else bytes(content)
        manifest = sorted((rel, sha256(b), len(b)) for rel, b in blobs.items())
        manifest_sha = sha256(canon(manifest))
        mode = self._authorize(slot, operation, generation, target_rel, "pinned", manifest, manifest_sha)
        if mode == "RECOVERED_COMMITTED":
            return mode
        key = self.op_key(slot, operation, generation, target_rel)
        self._maybe_pause("after_intent", slot)
        for i, (rel, b) in enumerate(sorted(blobs.items())):
            atomic_write(self.outdir / rel, b)
            self._maybe_pause("mid_write", slot, k=i + 1)
        self._maybe_pause("before_commit_mark", slot)
        self._mark_committed(slot, key)
        return mode

    def begin_batch(self, slot, operation, generation, target_rel="."):
        mode = self._authorize(slot, operation, generation, target_rel, "batch", None, None)
        if mode == "RECOVERED_COMMITTED":
            return mode
        self._batch = {"slot": slot, "key": self.op_key(slot, operation, generation, target_rel), "n": 0}
        return mode

    def batch_write(self, rel, data: bytes):
        if self._batch is None:
            raise GovernanceError("write_outside_authorized_operation", path=str(rel))
        p = (self.outdir / rel).resolve()
        try:
            rel = str(p.relative_to(self.outdir))
        except ValueError:
            raise GovernanceError("write_outside_outdir", path=str(p))
        if rel.startswith(PROTECTED_PREFIXES) or rel.startswith("."):
            raise GovernanceError("batch_write_to_protected_state", path=rel)
        c = self._conn()
        try:  # record before writing, so an interruption leaves a complete list of partial files
            c.execute("BEGIN IMMEDIATE")
            c.execute("INSERT OR REPLACE INTO g14_artifacts(op_key,rel_path,sha256,size) VALUES(?,?,?,?)",
                      (self._batch["key"], rel, sha256(data), len(data)))
            c.execute("COMMIT")
        finally:
            c.close()
        atomic_write(p, data)
        self._batch["n"] += 1
        self._maybe_pause("mid_write", self._batch["slot"], k=self._batch["n"])

    def end_batch(self):
        bt = self._batch
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            rows = sorted(c.execute("SELECT rel_path,sha256,size FROM g14_artifacts WHERE op_key=?", (bt["key"],)).fetchall())
            c.execute("UPDATE g14_ops SET manifest_sha256=? WHERE op_key=?", (sha256(canon([list(r) for r in rows])), bt["key"]))
            c.execute("COMMIT")
        finally:
            c.close()
        self._maybe_pause("before_commit_mark", bt["slot"])
        self._mark_committed(bt["slot"], bt["key"])
        self._batch = None

    def barrier_record(self, name, require_committed=()):
        if name not in REGISTERED_BARRIERS:
            raise GovernanceError("unregistered_barrier", name=name)
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            for slot in require_committed:
                r = c.execute("SELECT state, op_key FROM g14_ops WHERE slot=?", (slot,)).fetchone()
                if not r or r[0] != "COMMITTED" or self._verify_disk(c, r[1]):
                    raise GovernanceError("barrier_precondition_failed", slot=slot)
            head = append_event(c, self.execution_id, "BARRIER_REACHED", {"barrier": name})
            c.execute("COMMIT")
            return head
        except BaseException:
            c.execute("ROLLBACK")
            raise
        finally:
            c.close()

    def record_event(self, kind, body):
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            append_event(c, self.execution_id, kind, body)
            c.execute("COMMIT")
        finally:
            c.close()

    def close(self, status, note=None):
        c = self._conn()
        try:
            c.execute("BEGIN IMMEDIATE")
            c.execute("UPDATE g14_executions SET status=?, ended_at=?, note=? WHERE execution_id=?", (status, time.time(), note, self.execution_id))
            append_event(c, self.execution_id, "EXEC_END", {"status": status, "note": note})
            c.execute("COMMIT")
        finally:
            c.close()
            self.release()

    def release(self):
        if self._lock_fd is not None:
            os.close(self._lock_fd)
            self._lock_fd = None
