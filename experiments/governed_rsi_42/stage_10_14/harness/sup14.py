"""Stage 10.14 supervisor library (trusted base; must run as root).

Permission layout of one run directory (owner root unless stated):
  run/            0755
    authority/    0700  authority private key (+ public key 0644 inside, unreadable to others via dir)
    supervisor/   0700  seal key, broker configs
    ledger/       0700  ledger.db (0600) + lock
    tokens/       0700  grant + per-slot tokens (0600)
    anchors/      0700  append-only anchor log
    quarantine/   0700  files removed from out/ by quarantine
    logs/         0700  child/broker stdout+stderr (child writes via inherited fds only)
    public/       0755  public keys for verification
    out/          0755  protected outputs: written ONLY by the broker; child read-only
    sock/         0711  per-execution broker socket, owned by that execution's UID, 0600
    child_ro/     0755  runner script (0644)
    work/<exec>/  0700  owned by the execution's UID: its only writable directory
Each execution runs under a fresh, otherwise unused UID (no passwd entry, no groups,
no capabilities, no_new_privs, RLIMIT_NPROC/NOFILE/CPU), so no other process shares it.
"""
from __future__ import annotations

import hashlib
import json
import os
import select
import signal
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
REPO = STAGE.parents[2]
sys.path.insert(0, str(STAGE / "src"))
import authority14 as A  # noqa: E402

BASE = Path(os.environ.get("CAIN42_S1014_BASE", "/srv/cain42-stage10_14"))
UID_MIN, UID_MAX = 64100, 64999
LIMITS = {"max_child_lifetime_s": 240, "max_broker_lifetime_s": 300, "max_event_wait_s": 120,
          "barrier_max_wait_s": 60, "pause_max_wait_s": 60, "max_recovery_attempts": 2, "max_executions": 6,
          "rlimit_nproc": 256, "rlimit_nofile": 512, "rlimit_cpu_s": 300}


class SupervisorFailure(Exception):
    def __init__(self, code, **detail):
        super().__init__(code)
        self.code = code
        self.detail = detail


def sh(*cmd, **kw):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kw).stdout


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tree_hashes(root: Path):
    root = Path(root)
    return {str(p.relative_to(root)): sha256_file(p) for p in sorted(root.rglob("*")) if p.is_file()} if root.exists() else {}


def mkd(p: Path, mode, uid=0):
    p.mkdir(parents=True, exist_ok=True)
    os.chown(p, uid, uid)
    os.chmod(p, mode)
    return p


def uids_in_use():
    used = set()
    for d in Path("/proc").iterdir():
        if d.name.isdigit():
            try:
                for line in (d / "status").read_text().splitlines():
                    if line.startswith("Uid:"):
                        used.update(int(x) for x in line.split()[1:])
                        break
            except (FileNotFoundError, ProcessLookupError, PermissionError):
                pass
    return used


def allocate_uid():
    """Fresh UID: monotonically allocated from a root-only counter, never reused, and
    checked against every live process and the passwd database."""
    counter = BASE / "uid_counter"
    mkd(BASE, 0o755)
    n = int(counter.read_text()) if counter.exists() else UID_MIN
    used = uids_in_use()
    import pwd
    while True:
        if n > UID_MAX:
            raise SupervisorFailure("uid_range_exhausted")
        try:
            pwd.getpwuid(n)
            taken = True
        except KeyError:
            taken = False
        if n not in used and not taken:
            break
        n += 1
    A.fsync_write(counter, str(n + 1).encode(), mode=0o600)
    return n


def prepare_code(commit: str) -> Path:
    """Read-only export of the exact commit under test (what the child executes)."""
    dst = BASE / "code" / commit
    if not dst.exists():
        tmp = BASE / "code" / (commit + ".partial")
        if tmp.exists():
            subprocess.run(["rm", "-rf", str(tmp)], check=True)
        mkd(tmp, 0o755)
        subprocess.run(f"git -C {REPO} archive {commit} | tar -x -C {tmp}", shell=True, check=True)
        subprocess.run(["chown", "-R", "root:root", str(tmp)], check=True)
        subprocess.run(["chmod", "-R", "u=rwX,go=rX", str(tmp)], check=True)
        os.replace(tmp, dst)
    return dst


def prepare_code_dev_worktree(tag: str) -> Path:
    """DEVELOPMENT ONLY: export the working tree (uncommitted). Evidence runs must use
    prepare_code(commit); results from this path are never counted."""
    dst = BASE / "code" / f"DEV-{tag}"
    if dst.exists():
        subprocess.run(["rm", "-rf", str(dst)], check=True)
    mkd(dst, 0o755)
    subprocess.run(["rsync", "-a", "--exclude=.git", "--exclude=__pycache__", "--exclude=experiments/*/stage_10_13/evidence",
                    "--exclude=experiments/governed_rsi_42/stage_10_14/evidence", f"{REPO}/", f"{dst}/"], check=True)
    subprocess.run(["chown", "-R", "root:root", str(dst)], check=True)
    subprocess.run(["chmod", "-R", "u=rwX,go=rX", str(dst)], check=True)
    return dst


def proc_status(pid):
    out = {}
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            k, _, v = line.partition(":")
            if k in ("Uid", "Gid", "Groups", "CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb", "NoNewPrivs", "Seccomp"):
                out[k] = v.strip()
    except FileNotFoundError:
        pass
    return out


def starttime(pid):
    s = Path(f"/proc/{pid}/stat").read_text()
    return int(s[s.rindex(")") + 2:].split()[19])


class Run14:
    def __init__(self, run_dir: Path, code_dir: Path, source_commit: str, *, max_operations=8,
                 grant_ttl_s=7200, token_ttl_s=7200, grant_id=None, config_hash="stage10_14_default", max_executions=None):
        self.run_dir = Path(run_dir)
        self.max_executions = int(max_executions or LIMITS["max_executions"])
        if self.run_dir.exists():
            raise SupervisorFailure("run_dir_exists", path=str(run_dir))
        mkd(self.run_dir.parent, 0o755)
        mkd(self.run_dir, 0o755)
        d = self.dirs = {k: mkd(self.run_dir / k, m) for k, m in [
            ("authority", 0o700), ("supervisor", 0o700), ("ledger", 0o700), ("tokens", 0o700), ("anchors", 0o700),
            ("quarantine", 0o700), ("logs", 0o700), ("public", 0o755), ("out", 0o755), ("sock", 0o711),
            ("child_ro", 0o755), ("work", 0o711)]}
        self.code_dir = Path(code_dir)
        self.source_commit = source_commit
        self.config_hash = config_hash
        self.outdir = d["out"].resolve()
        self.ledger = d["ledger"] / "ledger.db"
        self.anchor_path = d["anchors"] / "anchors.jsonl"
        self.grant_id = grant_id or ("grant-" + os.urandom(6).hex())
        self.experiment_id = "stage10_14-" + self.run_dir.name
        self.authority = A.Authority(d["authority"])
        self.sealer = A.Signer(d["supervisor"], "supervisor")
        for s in (self.authority, self.sealer):
            (d["public"] / s.pubkey_path.name).write_bytes(s.pubkey_path.read_bytes())
        now = time.time()
        self.grant = self.authority.issue_grant(self.ledger, grant_id=self.grant_id, campaign_id="cain42-stage10_14",
                                                max_operations=max_operations, max_generations=5,
                                                expires_utc_epoch=now + grant_ttl_s)
        A.write_token(d["tokens"], "grant.json", self.grant)
        self.grant_sha = A.sha256(A.canon(self.grant))
        self.binding = {"outdir": str(self.outdir), "grant_id": self.grant_id, "grant_sha256": self.grant_sha,
                        "experiment_id": self.experiment_id, "source_commit": source_commit, "config_hash": config_hash}
        self.tokens = {}
        for slot, *_ in A.SLOTS:
            self.tokens[slot] = self.authority.token(slot=slot, binding=self.binding, expires_utc_epoch=now + token_ttl_s)
            A.write_token(d["tokens"], f"{slot}.json", self.tokens[slot])
        A.append_anchor(self.anchor_path, self.ledger, "after_grant_registration")
        runner = d["child_ro"] / "runner.py"
        runner.write_text("import sys\n"
                          f"sys.path.insert(0, {str(self.code_dir)!r})\n"
                          "from pathlib import Path\n"
                          "from run_rsix import run_all\n"
                          f"run_all(Path({str(self.outdir)!r}))\n"
                          "print('RUN_ALL_RETURNED', flush=True)\n")
        os.chmod(runner, 0o644)
        self.executions = []

    def reauthorize(self, slot, supersedes_auth_id, ttl_s=7200):
        tok = self.authority.token(slot=slot, binding=self.binding, expires_utc_epoch=time.time() + ttl_s,
                                   supersedes_auth_id=supersedes_auth_id)
        A.write_token(self.dirs["tokens"], f"{slot}.reauth.json", tok)
        return tok

    def anchor(self, note):
        return A.append_anchor(self.anchor_path, self.ledger, note)

    def snapshot(self):
        c = sqlite3.connect(str(self.ledger), timeout=10)  # rw: lets SQLite roll back a hot journal left by a killed writer
        try:
            q = lambda sql: [list(r) for r in c.execute(sql).fetchall()]  # noqa: E731
            s = {"grants": q("SELECT grant_id,max_operations,max_generations,revoked,consumed_operations FROM grants"),
                 "consumptions": q("SELECT id,auth_id,operation,target_state,generation,consumer FROM grant_consumptions ORDER BY id"),
                 "ops": q("SELECT slot,auth_id,state,disposition,consumption_id,intent_execution,commit_execution,recovery_attempts,supersedes_auth_id FROM g14_ops ORDER BY consumption_id"),
                 "quarantine": q("SELECT slot,auth_id,reason,superseded_by_auth_id FROM g14_quarantine"),
                 "executions": q("SELECT execution_id,pid,proc_starttime,uid,mode,parent_execution_id,status,note FROM g14_executions ORDER BY started_at"),
                 "events": q("SELECT seq,execution_id,kind,body,hash FROM g14_events ORDER BY seq")}
        finally:
            c.close()
        s["chain_head"] = s["events"][-1][4] if s["events"] else None
        s["files"] = tree_hashes(self.outdir)
        return s

    def execution(self, name, **kw):
        ex = Execution14(self, name, **kw)
        self.executions.append(ex)
        return ex

    def seal(self, harness_record_path: Path):
        hr = Path(harness_record_path)
        body = {"schema": A.SCHEMA, "kind": "evidence_seal", "run_id": self.run_dir.name,
                "ledger_sha256": sha256_file(self.ledger), "anchors_sha256": sha256_file(self.anchor_path),
                "harness_record_sha256": sha256_file(hr),
                "out_manifest_root": A.sha256(A.canon(sorted(tree_hashes(self.outdir).items()))),
                "quarantine_manifest_root": A.sha256(A.canon(sorted(tree_hashes(self.dirs["quarantine"]).items()))),
                "authority_fpr": self.authority.fingerprint, "sealed_at": time.time()}
        seal = self.sealer.sign(body)
        (self.run_dir / "seal.json").write_text(json.dumps(seal, indent=2, sort_keys=True) + "\n")
        return seal


class Execution14:
    """One governed execution = one broker (root) + one child (fresh UID)."""

    def __init__(self, run: Run14, name, *, barrier=False, pause=None, child_argv=None, child_env=None,
                 uid=None, start=True):
        self.run, self.name = run, name
        self.uid = uid if uid is not None else allocate_uid()
        self.events = []
        self.pause = pause
        self.barrier = barrier
        logs = run.dirs["logs"]
        self.work = mkd(run.dirs["work"] / name, 0o700, uid=self.uid)
        self.sock = str(run.dirs["sock"] / f"{name}.sock")
        cfg = {"outdir": str(run.outdir), "ledger_path": str(run.ledger),
               "pubkey_path": str(run.authority.pubkey_path), "token_dir": str(run.dirs["tokens"]),
               "grant_id": run.grant_id, "experiment_id": run.experiment_id, "source_commit": run.source_commit,
               "config_hash": run.config_hash, "anchor_path": str(run.anchor_path), "quarantine_dir": str(run.dirs["quarantine"]),
               "max_recovery": LIMITS["max_recovery_attempts"], "max_executions": run.max_executions, "pause": pause,
               "socket_path": self.sock, "child_uid": self.uid, "broker_max_lifetime_s": LIMITS["max_broker_lifetime_s"],
               "barrier_max_wait_s": LIMITS["barrier_max_wait_s"], "pause_max_wait_s": LIMITS["pause_max_wait_s"],
               "barrier_enabled": bool(barrier)}
        self.cfg_path = run.dirs["supervisor"] / f"broker_{name}.json"
        A.fsync_write(self.cfg_path, json.dumps(cfg, indent=2).encode(), mode=0o600)
        self.broker_err = open(logs / f"{name}.broker.stderr.log", "wb")
        self.child_out = open(logs / f"{name}.child.stdout.log", "wb")
        self.child_err = open(logs / f"{name}.child.stderr.log", "wb")
        self.t0 = time.monotonic()
        self.broker = subprocess.Popen([sys.executable, "-I", str(STAGE / "src/broker.py"), str(self.cfg_path)],
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.broker_err,
                                       start_new_session=True, cwd=str(run.dirs["supervisor"]))
        os.set_blocking(self.broker.stdout.fileno(), False)
        self._buf = b""
        ev = self.next_event(15)
        if not ev or ev.get("event") != "ready":
            self.kill_all("broker_not_ready")
            raise SupervisorFailure("broker_not_ready", event=ev, stderr=self._tail(logs / f"{name}.broker.stderr.log"))
        env = {"PATH": "/usr/bin:/bin", "HOME": str(self.work), "TMPDIR": str(self.work), "LANG": "C.UTF-8",
               "RSIX_GOVERNOR": "broker", "RSIX_BROKER_SOCKET": self.sock, "PYTHONDONTWRITEBYTECODE": "1"}
        env.update(child_env or {})
        argv = child_argv or [sys.executable, "-I", str(run.dirs["child_ro"] / "runner.py")]
        cmd = ["prlimit", f"--nproc={LIMITS['rlimit_nproc']}", f"--nofile={LIMITS['rlimit_nofile']}",
               f"--cpu={LIMITS['rlimit_cpu_s']}", "--",
               "setpriv", f"--reuid={self.uid}", f"--regid={self.uid}", "--clear-groups", "--no-new-privs",
               "--inh-caps=-all", "--bounding-set=-all", "--", *argv]
        self.child = subprocess.Popen(cmd, env=env, cwd=str(self.work), stdin=subprocess.DEVNULL, stdout=self.child_out,
                                      stderr=self.child_err, start_new_session=True, close_fds=True)
        self.child_pid = self.child.pid
        self.child_starttime = starttime(self.child_pid)
        self.broker.stdin.write((json.dumps({"child_pid": self.child_pid, "child_starttime": self.child_starttime}) + "\n").encode())
        self.broker.stdin.flush()
        # Outside observation of the child's credentials once it has exec'd the interpreter.
        self.child_creds = {}
        t = time.monotonic() + 3
        while time.monotonic() < t and self.child.poll() is None:
            st = proc_status(self.child_pid)
            if st.get("Uid", "").split()[:1] == [str(self.uid)]:
                self.child_creds = st
                break
            time.sleep(0.01)

    # -------------------------------------------------------------- events
    def _tail(self, p, n=1500):
        try:
            return Path(p).read_bytes()[-n:].decode(errors="replace")
        except FileNotFoundError:
            return ""

    def next_event(self, timeout):
        deadline = time.monotonic() + timeout
        while True:
            if b"\n" in self._buf:
                line, self._buf = self._buf.split(b"\n", 1)
                try:
                    ev = json.loads(line)
                except ValueError:
                    ev = {"event": "unparseable", "raw": line[:200].decode(errors="replace")}
                self.events.append(ev)
                return ev
            r, _, _ = select.select([self.broker.stdout], [], [], 0.05)
            if r:
                try:
                    chunk = os.read(self.broker.stdout.fileno(), 65536)
                except BlockingIOError:
                    chunk = b""
                if chunk:
                    self._buf += chunk
                    continue
                if self.broker.poll() is not None:
                    return None
            if time.monotonic() > deadline:
                return None

    def wait_event(self, kind, timeout=None):
        """Wait for a broker event of `kind`, failing fast if either process dies."""
        timeout = timeout or LIMITS["max_event_wait_s"]
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            ev = self.next_event(0.2)
            if ev and ev.get("event") == kind:
                return ev
            if ev and ev.get("event") in ("exit", "governor_error") and kind not in ("exit", "governor_error"):
                raise SupervisorFailure("broker_ended_before_" + kind, event=ev)
            if ev is None and self.broker.poll() is not None:
                raise SupervisorFailure("broker_died_before_" + kind, rc=self.broker.returncode,
                                        stderr=self._tail(self.run.dirs["logs"] / f"{self.name}.broker.stderr.log"))
            if self.child.poll() is not None and kind in ("barrier", "paused"):
                time.sleep(0.2)
                ev = self.next_event(0.5)
                if ev and ev.get("event") == kind:
                    return ev
                raise SupervisorFailure("child_exited_before_" + kind, rc=self.child.returncode,
                                        stderr=self._tail(self.run.dirs["logs"] / f"{self.name}.child.stderr.log"))
        self.kill_all("event_wait_timeout")
        raise SupervisorFailure("event_wait_timeout", waited_for=kind, timeout_s=timeout)

    def release(self):
        self.broker.stdin.write(b"release\n")
        self.broker.stdin.flush()

    # -------------------------------------------------------------- lifecycle
    def kill_all(self, reason):
        """SUPERVISOR-DELIVERED SIGKILL to the child's and the broker's process groups,
        then to every remaining process of this execution's unique UID."""
        self.killed = {"reason": reason, "at_elapsed_s": round(time.monotonic() - self.t0, 3)}
        for p in (self.child, self.broker):
            if p.poll() is None:
                try:
                    os.killpg(p.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
        subprocess.run(["pkill", "-KILL", "-U", str(self.uid)], capture_output=True)
        self.reap()

    def reap(self, timeout=15):
        rcs = []
        for p in (self.child, self.broker):
            try:
                rcs.append(p.wait(timeout=timeout))
            except subprocess.TimeoutExpired:
                os.killpg(p.pid, signal.SIGKILL)
                rcs.append(p.wait(timeout=10))
        while self.next_event(0.05):
            pass
        for f in (self.broker_err, self.child_out, self.child_err):
            if not f.closed:
                f.close()
        try:
            self.broker.stdin.close()
        except OSError:
            pass
        leftover = subprocess.run(["pgrep", "-U", str(self.uid)], capture_output=True, text=True).stdout.split()
        if leftover:
            subprocess.run(["pkill", "-KILL", "-U", str(self.uid)], capture_output=True)
        self.leftover_uid_processes = leftover
        return rcs

    def wait(self, timeout=None):
        timeout = timeout or LIMITS["max_child_lifetime_s"]
        try:
            self.child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            self.kill_all("child_lifetime_exceeded")
            raise SupervisorFailure("child_lifetime_exceeded", timeout_s=timeout)
        try:
            self.broker.wait(timeout=20)
        except subprocess.TimeoutExpired:
            self.kill_all("broker_did_not_exit")
        self.reap()
        return self.child.returncode

    def child_error(self):
        for line in reversed(self._tail(self.run.dirs["logs"] / f"{self.name}.child.stderr.log", 6000).strip().splitlines()):
            if line.strip().startswith("{"):
                try:
                    return json.loads(line)
                except ValueError:
                    pass
        return {}

    def record(self):
        return {"name": self.name, "uid": self.uid, "child_pid": self.child_pid, "child_starttime": self.child_starttime,
                "child_rc": self.child.returncode, "broker_pid": self.broker.pid, "broker_rc": self.broker.returncode,
                "child_creds_observed_by_supervisor": self.child_creds, "pause": self.pause, "barrier": self.barrier,
                "killed_by_supervisor": getattr(self, "killed", None), "broker_events": self.events,
                "leftover_uid_processes": getattr(self, "leftover_uid_processes", None),
                "child_error": self.child_error()}


EXPORT_EXCLUDE_SUFFIXES = (".key",)


def finalize(run: Run14, test_id, *, expected, fault_source, export_root: Path, notes=None, extra=None):
    """Write the supervisor's harness record, anchor, seal; export the run WITHOUT
    private keys or work dirs; run the standalone verifier on the exported copy."""
    run.anchor("finalize")
    snap = run.snapshot()
    rec = {"schema": A.SCHEMA, "run_id": run.run_dir.name, "test_id": test_id, "fault_source": fault_source,
           "source_commit": run.source_commit, "code_dir": str(run.code_dir), "outdir": str(run.outdir),
           "experiment_id": run.experiment_id, "config_hash": run.config_hash, "grant_id": run.grant_id,
           "authority_fpr": run.authority.fingerprint, "supervisor_fpr": run.sealer.fingerprint,
           "expected": expected, "executions": [e.record() for e in run.executions],
           "final_chain_head": snap["chain_head"], "final_consumed": snap["grants"][0][4] if snap["grants"] else None,
           "limits": LIMITS, "notes": notes, "extra": extra}
    hrp = run.run_dir / "harness_record.json"
    hrp.write_text(json.dumps(rec, indent=2, sort_keys=True, default=str) + "\n")
    run.seal(hrp)
    dest = Path(export_root) / test_id
    if dest.exists():
        raise SupervisorFailure("export_exists", path=str(dest))
    dest.mkdir(parents=True)
    for p in sorted(run.run_dir.rglob("*")):
        rel = p.relative_to(run.run_dir)
        if rel.parts[0] in ("work", "sock") or p.name.endswith(EXPORT_EXCLUDE_SUFFIXES) or p.name.endswith(".lock"):
            continue
        if p.is_dir():
            (dest / rel).mkdir(parents=True, exist_ok=True)
        elif p.is_file():
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            (dest / rel).write_bytes(p.read_bytes())
    tkp = Path(export_root).parent / "TRUSTED_KEYS.json"
    tk = json.loads(tkp.read_text()) if tkp.exists() else {}
    if run.run_dir.name in tk:
        raise SupervisorFailure("duplicate_run_id_in_trusted_keys", run_id=run.run_dir.name)
    tk[run.run_dir.name] = {"authority": run.authority.fingerprint, "supervisor": run.sealer.fingerprint}
    tkp.write_text(json.dumps(tk, indent=2, sort_keys=True) + "\n")
    vr = subprocess.run([sys.executable, "-I", str(STAGE / "verifier/verify14.py"), str(dest), "--trusted-keys", str(tkp),
                         "--json", str(dest / "verifier_report.json")], capture_output=True, text=True, timeout=300)
    rep = json.loads((dest / "verifier_report.json").read_text())
    return {"dest": str(dest), "verifier_rc": vr.returncode, "verdict": rep["verdict"], "failed_checks": rep["failed_checks"],
            "snapshot": snap}
