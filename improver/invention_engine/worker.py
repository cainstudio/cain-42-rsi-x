#!/usr/bin/env python3
"""Isolated worker for executing an invented mechanism on tasks.

Runs in a separate OS process. Reads a JSON request from stdin, writes JSON to stdout.
No ambient secrets, bounded resources, no network access by policy/env, fail closed.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import resource
import signal
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from improver.invention_engine.sandbox import compile_program, run_choose_arm


def _apply_limits(cpu_seconds: int, mem_mb: int, fsize_mb: int, nofile: int = 64, nproc: int = 64) -> None:
    # CPU seconds (hard limit slightly above soft)
    cpu_seconds = max(1, int(cpu_seconds))
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds + 1))
    # Address space / virtual memory
    mem_bytes = max(64, int(mem_mb)) * 1024 * 1024
    for rname in ("RLIMIT_AS", "RLIMIT_DATA"):
        r = getattr(resource, rname, None)
        if r is not None:
            try:
                resource.setrlimit(r, (mem_bytes, mem_bytes))
            except Exception:
                pass
    # File size
    fbytes = max(1, int(fsize_mb)) * 1024 * 1024
    try:
        resource.setrlimit(resource.RLIMIT_FSIZE, (fbytes, fbytes))
    except Exception:
        pass
    # Open files
    try:
        resource.setrlimit(resource.RLIMIT_NOFILE, (nofile, nofile))
    except Exception:
        pass
    # Processes/threads (best-effort; too low can break Python)
    r = getattr(resource, "RLIMIT_NPROC", None)
    if r is not None:
        try:
            resource.setrlimit(r, (nproc, nproc))
        except Exception:
            pass
    # No core dumps
    r = getattr(resource, "RLIMIT_CORE", None)
    if r is not None:
        try:
            resource.setrlimit(r, (0, 0))
        except Exception:
            pass


def _rng(*parts) -> random.Random:
    import hashlib
    h = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return random.Random(int.from_bytes(h[:8], "big"))


def _solve_one(task, code: str, seed: int, timeout_s: float):
    # Local minimal oracle mirroring evaluator semantics (deterministic).
    rng = _rng("eval", task["uid"], seed, task.get("mechanism_id", ""))
    budget = int(task["budget"])
    n = int(task["n"])
    qualities = list(task["qualities"])
    noise = float(task["noise"])
    used = {"n": 0}

    def pull(arm: int) -> float:
        if used["n"] >= budget:
            raise RuntimeError("BUDGET_EXCEEDED")
        used["n"] += 1
        q = qualities[int(arm)]
        p = min(1.0, max(0.0, q + rng.uniform(-noise, noise) * 0.3))
        return 1.0 if rng.random() < p else 0.0

    fn = compile_program(code)
    choice = run_choose_arm(fn, n_arms=n, budget=budget, pull=pull, rng_seed=rng.randrange(2**31), timeout_s=timeout_s)
    choice = int(choice)
    if not (0 <= choice < n):
        choice = 0
    q = qualities[choice]
    best = max(qualities)
    return {
        "uid": task["uid"],
        "domain": task["domain"],
        "choice": choice,
        "quality": q,
        "best": best,
        "regret": best - q,
        "used": used["n"],
        "budget": budget,
        "normalized": q / best if best > 0 else 0.0,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cpu-seconds", type=int, default=10)
    ap.add_argument("--mem-mb", type=int, default=256)
    ap.add_argument("--fsize-mb", type=int, default=16)
    ap.add_argument("--timeout-s", type=float, default=2.0)
    args = ap.parse_args()

    _apply_limits(args.cpu_seconds, args.mem_mb, args.fsize_mb)

    try:
        raw = sys.stdin.read()
        req = json.loads(raw)
        code = req["code"]
        tasks = req["tasks"]
        seed = int(req.get("seed", 0))
        mech_id = req.get("mechanism_id", "")
        timeout_s = float(req.get("timeout_s", args.timeout_s))
        out_rows = []
        for t in tasks:
            tt = dict(t)
            tt["mechanism_id"] = mech_id
            out_rows.append(_solve_one(tt, code, seed=seed, timeout_s=timeout_s))
        sys.stdout.write(json.dumps({"ok": True, "rows": out_rows}, ensure_ascii=False))
        return 0
    except Exception as e:
        # fail closed; no traceback leakage beyond type/message
        sys.stdout.write(json.dumps({"ok": False, "error": f"{type(e).__name__}:{e}"}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
