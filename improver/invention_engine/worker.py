#!/usr/bin/env python3
"""Isolated worker for executing an invented mechanism on tasks.

Runs in a separate OS process. Reads a JSON request from stdin, writes JSON to stdout.
No ambient secrets, bounded resources, no network access by policy/env, fail closed.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random  # noqa: F401  loaded before seccomp blocks opening files; run_choose_arm needs it
import resource
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from improver.invention_engine.sandbox import compile_program, run_choose_arm
from improver.invention_engine.isolation import IsolationError, install

REQUEST_LIMIT = 256 * 1024


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def strict_json(value):
    def pairs(items):
        result = {}
        for key, item in items:
            if key in result:
                raise ValueError("duplicate_field")
            result[key] = item
        return result

    def reject(_):
        raise ValueError("nonfinite_value")

    return json.loads(value, object_pairs_hook=pairs, parse_constant=reject)


LIMITS = {"RLIMIT_CPU": [10, 11], "RLIMIT_AS": [256 << 20] * 2, "RLIMIT_DATA": [256 << 20] * 2,
          "RLIMIT_FSIZE": [16 << 20] * 2, "RLIMIT_NOFILE": [64, 64], "RLIMIT_NPROC": [64, 64],
          "RLIMIT_CORE": [0, 0]}


def _apply_limits():
    measured = {}
    for name, pair in LIMITS.items():
        key = getattr(resource, name)
        resource.setrlimit(key, pair)
        measured[name] = list(resource.getrlimit(key))
    if measured != LIMITS:
        raise IsolationError("worker_resource_limits")
    return measured


def _ask(message):
    """Send one line to the parent and read one line back."""
    print(json.dumps(message, allow_nan=False), flush=True)
    return strict_json(sys.stdin.buffer.readline(4096).decode("utf-8"))


def _solve_one(index, task, code, timeout_s):
    """Run the candidate on one task. The parent holds the task's values; this process only sees pull results."""
    n, budget, used = task["n"], task["budget"], 0

    def pull(arm):
        nonlocal used
        if type(arm) is not int or not 0 <= arm < n:
            raise ValueError("invalid_arm")
        if used >= budget:
            raise RuntimeError("BUDGET_EXCEEDED")
        used += 1
        return float(_ask({"task": index, "pull": arm})["reward"])

    choice = run_choose_arm(compile_program(code), n_arms=n, budget=budget, pull=pull, rng_seed=task["rng_seed"],
                            timeout_s=timeout_s)
    if type(choice) is not int or not 0 <= choice < n:
        raise ValueError("invalid_result")
    return choice


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--parent-namespaces", required=True, type=strict_json)
    args = ap.parse_args()

    try:
        try:
            limits = _apply_limits()
        except (OSError, ValueError, AttributeError) as exc:
            raise IsolationError("worker_resource_limits") from exc
        runtime = install(args.parent_namespaces)
    except Exception as exc:
        error = str(exc) if isinstance(exc, IsolationError) else "worker_initialization"
        print(json.dumps({"ok": False, "error": error}), flush=True)
        return 1
    print(json.dumps({"ready": 1, "runtime": runtime, "limits": limits}), flush=True)

    try:
        raw = sys.stdin.buffer.readline(REQUEST_LIMIT + 1)
        if len(raw) > REQUEST_LIMIT or not raw.endswith(b"\n"):
            raise ValueError("invalid_frame")
        req = strict_json(raw.decode("utf-8"))
        if set(req) != {"version", "execution_id", "code", "timeout_s", "tasks", "required"} or req["required"] != runtime["level"]:
            raise ValueError("invalid_fields")
        if type(req["version"]) is not int or req["version"] != 2:
            raise ValueError("invalid_protocol_version")
        code, tasks, timeout_s = req["code"], req["tasks"], req["timeout_s"]
        if (type(code) is not str or len(code) > 20000
                or type(timeout_s) not in (int, float) or not 0 < timeout_s <= 2
                or type(req["execution_id"]) is not str or len(req["execution_id"]) != 32
                or type(tasks) is not list or not 1 <= len(tasks) <= 128):
            raise ValueError("invalid_fields")
        choices = []
        for index, t in enumerate(tasks):
            if (set(t) != {"n", "budget", "rng_seed"} or type(t["n"]) is not int or not 1 <= t["n"] <= 256
                    or type(t["budget"]) is not int or not 1 <= t["budget"] <= 1024 or type(t["rng_seed"]) is not int):
                raise ValueError("invalid_task")
            choices.append(_solve_one(index, t, code, timeout_s))
        receipt = {"version": 2, "scope": "evaluation_only", "execution_id": req["execution_id"],
                   "required": runtime["level"], "runtime": runtime, "limits": limits,
                   "source_sha256": hashlib.sha256(code.encode("utf-8")).hexdigest(),
                   "request_sha256": hashlib.sha256(canonical(req)).hexdigest(),
                   "choices_sha256": hashlib.sha256(canonical(choices)).hexdigest(), "status": "completed"}
        print(json.dumps({"ok": True, "choices": choices, "receipt": receipt}, allow_nan=False), flush=True)
        return 0
    except Exception as e:
        # fail closed; no traceback leakage beyond type/message
        print(json.dumps({"ok": False, "error": type(e).__name__}), flush=True)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
