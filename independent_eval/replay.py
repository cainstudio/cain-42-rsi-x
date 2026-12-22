"""After release: re-run every candidate in the sandbox and compare with the logged outputs.

Catches an executor that reported a different choice or different pulls than the candidate made.
A nondeterministic candidate also mismatches, so a mismatch calls for inspection; it is not proof of fraud.
"""
from __future__ import annotations

from typing import Any, Dict, List

from .common import Ctx, Denied, digest
from .custodian import observe
from .deployment import UIDS, sweep
from .executor import run_one
from .sandbox import spawn


class ReleasedOracle:
    """Answers run_one() from released data under the custodian's rules."""

    def __init__(self, ds: Dict[str, Any]):
        self.ds, self.pulls, self.final = ds, [], None

    def call(self, op: str, *, tid: str, seed: int, **kw: Any) -> Any:
        t = self.ds["tasks"][tid]
        if op == "task_info":
            self.pulls = []
            return {"n": t["n"], "budget": t["budget"]}
        if op == "pull":
            arm = kw["arm"]
            if type(arm) is not int or not 0 <= arm < t["n"]:
                raise Denied("invalid_arm")
            if len(self.pulls) >= t["budget"]:
                raise Denied("budget_exceeded")
            k = sum(1 for a, _ in self.pulls if a == arm)
            obs = observe(bytes.fromhex(self.ds["observation_key"]), t, tid, seed, arm, k)
            self.pulls.append((arm, obs))
            return {"obs": obs}
        ok = kw["status"] == "OK" and type(kw["choice"]) is int and 0 <= kw["choice"] < t["n"]
        if ok and kw["choice"] not in {a for a, _ in self.pulls}:
            self.final = ("NO_VALID_OBSERVATION", None)
            return {"status": self.final[0]}
        self.final = ("OK", kw["choice"]) if ok else ("INVALID_OUTPUT" if kw["status"] == "OK" else kw["status"], None)
        return {"status": self.final[0]}


class LocalLauncher:
    def __init__(self, state: str):
        self.state, self.pid = state, 0

    def spawn(self) -> Any:
        self.pid, conn = spawn(UIDS["candidate"], self.state, [])
        return conn

    def reap(self) -> int:
        import os
        import signal
        try:
            os.killpg(self.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        _, st = os.waitpid(self.pid, 0)
        sweep(UIDS["candidate"])
        return os.waitstatus_to_exitcode(st)


def replay(ctx: Ctx, split: str, registry: str = "r1") -> List[Dict[str, Any]]:
    rel = ctx.read_signed("custodian", f"release_{split}.json", "release")
    reg = ctx.read_signed("registrar", f"registry_{registry}.json", "registry")
    cands = {c["blind"]: c for c in reg["candidates"]}
    oracle, launcher = ReleasedOracle(rel["dataset"]), LocalLauncher(str(ctx.state))
    solver, bad = (ctx.code / "solver/evaluator.py").read_text(), []
    for o in rel["outputs"]:
        run_one(oracle, launcher, o["session"], cands[o["blind"]], o["tid"], o["seed"], solver)
        got = (*oracle.final, digest(oracle.pulls))
        if got != (o["status"], o["choice"], o["pulls_sha256"]):
            bad.append({"blind": o["blind"], "tid": o["tid"], "seed": o["seed"], "logged": o["choice"], "replayed": got[1]})
    return bad
