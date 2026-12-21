"""Shared setup for Stage 10.13 harnesses: authority, signed grant, per-slot tokens,
child environment, ledger snapshots. Harness code never imports run_rsix; it only
spawns real OS processes that call the real run_all()."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE = HERE.parent
REPO = STAGE.parents[2]
sys.path.insert(0, str(STAGE / "src"))
import authority as _auth  # noqa: E402
import bounded_proc as bp  # noqa: E402

# ---- hard limits (every wait in the harness is bounded by one of these) ----
LIMITS = {
    "max_experiment_runtime_s": 600,
    "max_child_lifetime_s": 240,
    "max_fifo_wait_s": 120,
    "child_barrier_max_wait_s": 60,   # child side: give up waiting for SIGKILL after this
    "max_recovery_attempts": 2,       # per operation, enforced by the governor
    "max_executions": 4,              # per ledger, enforced by the governor
    "max_restart_processes": 1,       # the harness starts exactly one fresh process per experiment
}
NUM_PROTECTED_OPS = len(_auth.SLOTS)  # prereg + G0..G5 + analysis = 8


def git_head():
    return subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()


def git_dirty():
    out = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain", "--", "run_rsix.py", "improver",
                          "experiments/governed_rsi_42/stage_10_13/src"], capture_output=True, text=True).stdout
    return out.strip()


def sha256_file(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def tree_hashes(root: Path):
    root = Path(root)
    out = {}
    if root.exists():
        for p in sorted(root.rglob("*")):
            if p.is_file():
                out[str(p.relative_to(root))] = sha256_file(p)
    return out


class RunSetup:
    """One isolated run directory: authority keys, ledger, tokens, outdir, logs."""

    def __init__(self, run_dir: Path, *, max_operations=NUM_PROTECTED_OPS, max_generations=5,
                 grant_id=None, source_commit=None, config_hash="stage10_13_default"):
        self.run_dir = Path(run_dir)
        self.run_dir.mkdir(parents=True, exist_ok=False)  # never reuse/overwrite a run dir
        self.authority_dir = self.run_dir / "authority"
        self.token_dir = self.run_dir / "tokens"
        self.outdir = (self.run_dir / "out").resolve()
        self.ledger = self.run_dir / "ledger" / "ledger.db"
        self.logs = self.run_dir / "logs"
        self.grant_id = grant_id or ("grant-" + os.urandom(6).hex())
        self.experiment_id = "stage10_13-" + self.run_dir.name
        self.source_commit = source_commit or git_head()
        self.config_hash = config_hash
        self.authority = _auth.Authority(self.authority_dir)
        self.grant = self.authority.issue_grant(self.ledger, grant_id=self.grant_id, campaign_id="cain42-stage10_13",
                                                max_operations=max_operations, max_generations=max_generations)
        _auth.write_grant_file(self.token_dir, self.grant)
        self.grant_sha = _auth.sha256(_auth.canon(self.grant))
        self.tokens = self.authority.issue_run_tokens(
            self.token_dir, grant_id=self.grant_id, grant_sha256=self.grant_sha, experiment_id=self.experiment_id,
            outdir=str(self.outdir), source_commit=self.source_commit, config_hash=self.config_hash)
        self.runner = self.run_dir / "runner.py"
        self.runner.write_text(
            "import sys\n"
            f"sys.path.insert(0, {str(REPO)!r})\n"
            "from pathlib import Path\n"
            "from run_rsix import run_all\n"
            f"run_all(Path({str(self.outdir)!r}))\n"
            "print('RUN_ALL_RETURNED', flush=True)\n")
        self.fifo = self.run_dir / "barrier.fifo"

    def env(self, *, barrier=False, fault=None, extra=None):
        e = {k: v for k, v in os.environ.items() if not k.startswith(("RSIX_", "CAIN42_"))}
        e.update({
            "RSIX_GOVERNOR": "1",
            "CAIN42_TRUSTED_LEDGER_PATH": str(self.ledger),
            "CAIN42_AUTHORITY_PUBKEY_PATH": str(self.authority.pubkey_path),  # public key only
            "RSIX_AUTH_TOKEN_DIR": str(self.token_dir),
            "RSIX_GRANT_ID": self.grant_id,
            "RSIX_EXPERIMENT_ID": self.experiment_id,
            "RSIX_SOURCE_COMMIT": self.source_commit,
            "RSIX_CONFIG_HASH": self.config_hash,
            "RSIX_MAX_RECOVERY_ATTEMPTS": str(LIMITS["max_recovery_attempts"]),
            "RSIX_MAX_EXECUTIONS": str(LIMITS["max_executions"]),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONUNBUFFERED": "1",
        })
        if barrier:
            e.update({"RSIX_BARRIER_AT": "post_G0_pre_G1", "RSIX_BARRIER_FIFO": str(self.fifo),
                      "RSIX_BARRIER_MAX_WAIT_S": str(LIMITS["child_barrier_max_wait_s"])})
        if fault:
            e["RSIX_FAULT_INJECT"] = fault
        if extra:
            e.update(extra)
        return e

    def spawn(self, name, env, argv=None):
        return bp.BoundedChild(argv or [sys.executable, str(self.runner)], env=env, cwd=str(self.run_dir),
                               log_dir=self.logs, name=name, max_lifetime_s=LIMITS["max_child_lifetime_s"])

    def snapshot(self):
        return snapshot(self.ledger, self.outdir)


def snapshot(ledger: Path, outdir: Path):
    """Read-only view of the ledger (sqlite URI mode=ro) and the outdir."""
    c = sqlite3.connect(f"file:{ledger}?mode=ro", uri=True, timeout=10)
    try:
        q = lambda sql: [list(r) for r in c.execute(sql).fetchall()]  # noqa: E731
        snap = {
            "grants": q("SELECT grant_id,max_operations,max_generations,revoked,consumed_operations FROM grants"),
            "consumptions": q("SELECT id,operation,target_state,generation,consumer FROM grant_consumptions ORDER BY id"),
            "ops": q("SELECT slot,auth_id,state,manifest_sha256,consumption_id,intent_execution,commit_execution,recovery_attempts FROM g13_ops ORDER BY consumption_id"),
            "executions": q("SELECT execution_id,pid,proc_starttime,boot_id,parent_execution_id,status,note FROM g13_executions ORDER BY started_at"),
            "events": q("SELECT seq,execution_id,kind,body,hash FROM g13_events ORDER BY seq"),
        }
    finally:
        c.close()
    snap["chain_head"] = snap["events"][-1][4] if snap["events"] else None
    snap["files"] = tree_hashes(outdir)
    return snap


def write_json(p: Path, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=2, sort_keys=True, default=str) + "\n")


def run_verifier(run_dir: Path, harness_record: Path, out_json: Path, timeout_s=120):
    """Run the standalone verifier as an isolated process (python -I: no repo imports)."""
    v = STAGE / "verifier" / "verify_stage10_13.py"
    r = subprocess.run([sys.executable, "-I", str(v), "--run-dir", str(run_dir), "--harness-record", str(harness_record),
                        "--json-out", str(out_json)], capture_output=True, text=True, timeout=timeout_s)
    return r.returncode, r.stdout[-4000:], r.stderr[-4000:]
