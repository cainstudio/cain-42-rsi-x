"""Root-side launcher: creates the uid-separated layout and starts each role.

Root (the operator) is in the trusted base and can read everything. That is why this architecture is
option C, technical isolation, and not independent custody.
"""
from __future__ import annotations

import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import grants
from .common import Client, digest, gen_key, load_json, sha256, tree_hash
from .sandbox import spawn

REPO = Path(__file__).resolve().parents[1]
BASE_UID = int(os.environ.get("RSIX_BASE_UID", "64200"))  # numeric only; no accounts are created
SERVICES = ("custodian", "witness")
EVAL_ROLES = SERVICES + ("registrar", "executor", "scorer_a", "scorer_b", "adjudicator", "analyst")
UIDS = {r: BASE_UID + i for i, r in enumerate(EVAL_ROLES + ("generator", "candidate"), 1)}
EVAL_GID = BASE_UID
FIXTURE_DATASETS = {
    "calibration": {"domains": ["REPAIR", "MATH", "CAUSAL"], "per_domain": 1, "budget": 16, "max_sessions": 3},
    "confirmatory": {"domains": ["REPAIR", "MATH", "CAUSAL"], "per_domain": 1, "budget": 16, "max_sessions": 1},
    "transfer": {"domains": ["SCHED", "ROUTE"], "per_domain": 1, "budget": 20, "max_sessions": 1},
}
BOOT = "import sys,runpy;c,m=sys.argv[1:3];sys.path.insert(0,c);sys.argv=[m]+sys.argv[3:];" \
       "runpy.run_module(m,run_name='__main__')"


class Deployment:
    def __init__(self, datasets: Optional[Dict[str, Any]] = None,
                 patches: Optional[Dict[str, List[Tuple[str, str]]]] = None):
        """patches edits the STAGED code only; the test suite uses it for defence-removal controls."""
        if os.geteuid() != 0:
            raise PermissionError("uid separation requires root")
        self.state = Path(tempfile.mkdtemp(prefix="rsix-eval-"))
        os.chmod(self.state, 0o711)
        self.procs: Dict[str, subprocess.Popen] = {}
        for d in ("trust", "private", "exchange", "run", "code"):
            (self.state / d).mkdir(mode=0o755)
        os.chmod(self.state / "private", 0o711)
        os.chmod(self.state / "exchange", 0o711)
        self._stage(patches or {})
        trust = {}
        for role in EVAL_ROLES:
            uid = UIDS[role]
            for base, mode in (("private", 0o700), ("exchange", 0o750)):
                p = self.state / base / role
                p.mkdir()
                os.chown(p, uid, EVAL_GID)
                os.chmod(p, mode)
            key = self.state / "private" / role / "key.pem"
            trust[role] = gen_key(key)
            os.chown(key, uid, EVAL_GID)
        for s in SERVICES:
            (self.state / "run" / s).mkdir()
            os.chown(self.state / "run" / s, UIDS[s], EVAL_GID)
        self.inbox = self.state / "inbox"
        self.inbox.mkdir()
        os.chown(self.inbox, UIDS["generator"], UIDS["generator"])
        bk = self.state / "private/custodian/backup.key"
        bk.write_text(os.urandom(32).hex())
        os.chown(bk, UIDS["custodian"], EVAL_GID)
        os.chmod(bk, 0o600)
        (self.state / "private/authority").mkdir(mode=0o700)
        self.authority = self.state / "private/authority/key.pem"
        trust["authority"] = gen_key(self.authority)
        self.datasets = datasets or FIXTURE_DATASETS
        self._put("trust/trust.json", trust)
        self._put("trust/config.json", {"uids": UIDS, "datasets": self.datasets, "mode": grants.MODE})
        self.start("witness")
        g = self.grant_file(self.grant("SEAL_DATASET", "holdout-store",
                                       {"dataset_config_sha256": digest(self.datasets)}, "custodian"))
        r = self.run_role("custodian", "custodian", str(g))
        if r.returncode:
            raise RuntimeError(f"seal failed: {r.stderr}")
        self.start("custodian")

    def _stage(self, patches: Dict[str, List[Tuple[str, str]]]) -> None:
        code = self.state / "code"
        for pkg in ("independent_eval", "governance"):
            shutil.copytree(REPO / pkg, code / pkg, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
        (code / "solver").mkdir()
        shutil.copy(REPO / "improver/evaluation_engine/evaluator.py", code / "solver/evaluator.py")
        for rel, edits in patches.items():
            p = code / rel
            text = p.read_text()
            for old, new in edits:
                if text.count(old) != 1:
                    raise ValueError(f"patch target not unique in {rel}: {old!r}")
                text = text.replace(old, new)
            p.write_text(text)
        for p in [code, *code.rglob("*")]:
            os.chown(p, 0, 0)
            os.chmod(p, 0o755 if p.is_dir() else 0o644)

    def _put(self, rel: str, obj: Any) -> Path:
        p = self.state / rel
        p.write_text(json.dumps(obj, sort_keys=True))
        os.chmod(p, 0o644)
        return p

    # ----------------------------------------------------------------- processes
    def _popen(self, role: str, argv: List[str], **kw: Any) -> subprocess.Popen:
        gid = EVAL_GID if role in EVAL_ROLES else UIDS[role]
        return subprocess.Popen(argv, user=UIDS[role], group=gid, extra_groups=[], cwd="/", umask=0o027,
                                env={"PATH": "/usr/bin:/bin"}, stdin=subprocess.DEVNULL, text=True, **kw)

    def _argv(self, module: str, *args: str) -> List[str]:
        return [sys.executable, "-I", "-B", "-c", BOOT, str(self.state / "code"), f"independent_eval.{module}",
                str(self.state), *args]

    def start(self, service: str, expect_ok: bool = True) -> Tuple[bool, str]:
        sock = self.state / "run" / service / "sock"
        if sock.exists():
            sock.unlink()
        err = open(self.state / "run" / f"{service}.err", "a+")
        pos = err.seek(0, 2)
        p = self._popen(service, self._argv(service), stdout=subprocess.DEVNULL, stderr=err)
        end = time.monotonic() + 20
        while time.monotonic() < end and p.poll() is None:
            try:
                Client(str(sock), 5).close()
                self.procs[service] = p
                return True, ""
            except OSError:
                time.sleep(0.02)
        p.kill()
        p.wait()
        err.seek(pos)
        msg = err.read().strip()
        if expect_ok:
            raise RuntimeError(f"{service} did not start: {msg}")
        return False, msg

    def kill(self, service: str, sig: int = signal.SIGKILL) -> None:
        p = self.procs.pop(service)
        p.send_signal(sig)
        p.wait()

    def run_role(self, role: str, module: str, *args: str) -> subprocess.CompletedProcess:
        p = self._popen(role, self._argv(module, *args), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        out, err = p.communicate(timeout=120)
        return subprocess.CompletedProcess(p.args, p.returncode, out, err)

    def run_python(self, role: str, code: str, *args: str) -> subprocess.CompletedProcess:
        """Run arbitrary code as a role's uid. Used to attack the real boundary."""
        p = self._popen(role, [sys.executable, "-I", "-B", "-c", code, str(self.state), *args],
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        out, err = p.communicate(timeout=60)
        return subprocess.CompletedProcess(p.args, p.returncode, out, err)

    def start_executor(self, split: str, registry: str, grant: Path, seeds: List[int]) -> "Execution":
        return Execution(self, split, registry, grant, seeds)

    # ----------------------------------------------------------------- authority (test fixture key)
    def grant(self, op: str, target: str, bindings: Dict[str, Any], actor: str, **kw: Any) -> Dict[str, Any]:
        kw.setdefault("approver", "test-harness-fixture-authority")
        return grants.issue(self.authority, op=op, target=target, actor=actor, bindings=bindings, **kw)

    def grant_file(self, rec: Any) -> Path:
        return self._put(f"trust/grant_{sha256(os.urandom(8))[:12]}.json", rec)

    def record(self, role: str, name: str) -> Dict[str, Any]:
        return load_json(self.state / "exchange" / role / name)

    def body(self, role: str, name: str) -> Dict[str, Any]:
        return self.record(role, name)["body"]

    def eval_bindings(self, split: str, registry: str, seeds: List[int]) -> Dict[str, Any]:
        rules = (self.state / "code/independent_eval/SCORING_RULES.json").read_bytes()
        return {"registry_sha256": digest(self.body("registrar", f"registry_{registry}.json")),
                "evaluator_code_sha256": tree_hash(self.state / "code"), "rules_sha256": sha256(rules),
                "dataset_root": self.body("custodian", "manifest.json")["splits"][split]["root"], "seeds": seeds}

    def eval_grant(self, split: str, registry: str, seeds: List[int], **kw: Any) -> Dict[str, Any]:
        return self.grant("EVALUATE_HOLDOUT", split, self.eval_bindings(split, registry, seeds), "executor", **kw)

    def score_grant(self, split: str, session: str, scorer: str) -> Dict[str, Any]:
        rules = (self.state / "code/independent_eval/SCORING_RULES.json").read_bytes()
        return self.grant("READ_SCORING_INPUTS", split,
                          {"session": session, "scorer": scorer, "rules_sha256": sha256(rules)}, "scorer")

    def operator(self, op: str, **kw: Any) -> Any:
        c = Client(str(self.state / "run/custodian/sock"))
        try:
            return c.call(op, **kw)
        finally:
            c.close()

    # ----------------------------------------------------------------- pipeline steps
    def submit(self, name: str, sub: Any, raw: Optional[bytes] = None) -> None:
        p = self.inbox / name
        p.write_bytes(raw if raw is not None else json.dumps(sub).encode())
        os.chown(p, UIDS["generator"], UIDS["generator"])

    def register(self, name: str = "r1") -> Dict[str, Any]:
        r = self.run_role("registrar", "registrar", "register", name)
        if r.returncode:
            raise RuntimeError(r.stderr)
        return self.body("registrar", f"registry_{name}.json")

    def evaluate(self, split: str, registry: str = "r1", seeds: Optional[List[int]] = None,
                 grant: Any = None) -> Dict[str, Any]:
        seeds = seeds or [11]
        g = self.grant_file(grant or self.eval_grant(split, registry, seeds))
        return self.start_executor(split, registry, g, seeds).finish()

    def score(self, split: str, session: str) -> None:
        for s in ("scorer_a", "scorer_b"):
            r = self.run_role(s, s, session, str(self.grant_file(self.score_grant(split, session, s))))
            if r.returncode:
                raise RuntimeError(r.stderr)

    def adjudicate(self, session: str) -> Dict[str, Any]:
        r = self.run_role("adjudicator", "adjudicator", session)
        if r.returncode:
            raise RuntimeError(r.stderr)
        return self.body("adjudicator", f"adjudication_{session}.json")

    def analyse(self, session: str, registry: str = "r1") -> Dict[str, Any]:
        r = self.run_role("analyst", "analyst", session, registry)
        if r.returncode:
            raise RuntimeError(r.stderr)
        return self.body("analyst", f"analysis_{session}.json")

    def close(self) -> None:
        for p in self.procs.values():
            p.kill()
            p.wait()
        shutil.rmtree(self.state)


def sweep(uid: int) -> None:
    """Kill anything still running as the reserved candidate uid.

    A candidate can call setsid() and clear its parent-death signal, so killing the group is not enough.
    """
    for _ in range(200):
        alive = 0
        for pid in filter(str.isdigit, os.listdir("/proc")):
            try:
                text = Path(f"/proc/{pid}/status").read_text()
                if f"\nUid:\t{uid}\t" in text and "\nState:\tZ" not in text:
                    alive += 1
                    os.kill(int(pid), signal.SIGKILL)
            except (FileNotFoundError, ProcessLookupError):
                pass
        if not alive:
            return
        time.sleep(0.01)
    raise RuntimeError("candidate processes survived the sweep")


class Execution:
    """One executor process plus the root loop that spawns sandboxes on its request."""

    def __init__(self, dep: Deployment, split: str, registry: str, grant: Path, seeds: List[int]):
        self.dep = dep
        self.ctl, theirs = socket.socketpair()
        fd = theirs.fileno()
        argv = dep._argv("executor", split, registry, str(grant), json.dumps(seeds))
        shim = [sys.executable, "-I", "-B", "-c",
                "import os,sys;os.dup2(int(sys.argv[1]),3);os.execv(sys.argv[2],sys.argv[2:])", str(fd), *argv]
        self.p = dep._popen("executor", shim, stdout=subprocess.PIPE, stderr=subprocess.PIPE, pass_fds=(fd,))
        theirs.close()
        self.child: Optional[int] = None
        self.spawned = 0

    def _reap(self) -> int:
        if self.child is None:
            return -1
        try:
            os.killpg(self.child, signal.SIGKILL)
        except ProcessLookupError:
            pass
        _, st = os.waitpid(self.child, 0)
        self.child = None
        sweep(UIDS["candidate"])
        return os.waitstatus_to_exitcode(st)

    def step(self) -> bool:
        """Serve one spawn or reap request. False once the executor has gone away."""
        msg = self.ctl.recv(1)
        if msg == b"S":
            self._reap()
            self.child, conn = spawn(UIDS["candidate"], str(self.dep.state), [])
            self.spawned += 1
            socket.send_fds(self.ctl, [b"F"], [conn.fileno()])
            conn.close()
            return True
        if msg == b"R":
            self.ctl.sendall(str(self._reap()).encode())
            return True
        return False

    def finish(self) -> Dict[str, Any]:
        while self.step():
            pass
        self._reap()
        out, err = self.p.communicate(timeout=60)
        self.ctl.close()
        lines = [json.loads(l) for l in out.splitlines()]
        return {"rc": self.p.returncode, "stderr": err, **{k: v for l in lines for k, v in l.items()}}
