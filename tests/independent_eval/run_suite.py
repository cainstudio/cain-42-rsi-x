#!/usr/bin/env python3
"""Run every scenario, and every scenario with its defence removed, in parallel shards.

  sudo python3 -m tests.independent_eval.run_suite [--jobs 4] [--out DIR] [--only A01,A02] [--no-controls]

Each shard uses its own uid range, so shards cannot affect one another. Without root the result is NOT RUN.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Queue

ROOT = Path(__file__).resolve().parents[2]
CMD = "sudo python3 -m tests.independent_eval.run_suite --only {}"


def child(sid: str, control: int) -> None:
    from tests.independent_eval.scenarios import SCENARIOS, execute
    checks, err = execute(sid, SCENARIOS[sid]["controls"][control] if control >= 0 else None)
    print(json.dumps({"checks": checks, "error": err}, default=sorted))


def run(jobs: int = 4, only=None, controls: bool = True) -> dict:
    from tests.independent_eval.scenarios import SCENARIOS
    ids = [i for i in SCENARIOS if not only or i in only]
    work = [(i, -1) for i in ids] + [(i, c) for i in ids for c in range(len(SCENARIOS[i]["controls"])) if controls]
    slots: Queue = Queue()
    [slots.put(k) for k in range(jobs)]

    def one(item):
        slot = slots.get()
        try:
            p = subprocess.run([sys.executable, "-B", "-m", "tests.independent_eval.run_suite", "--child", *map(str, item)],
                               cwd=ROOT, env={**os.environ, "RSIX_BASE_UID": str(64200 + 100 * slot)},
                               capture_output=True, text=True, timeout=180)
            return item, json.loads(p.stdout) if p.returncode == 0 else {"checks": [], "error": p.stderr[-600:]}
        except subprocess.TimeoutExpired:
            return item, {"checks": [], "error": "timeout"}
        finally:
            slots.put(slot)

    root = os.geteuid() == 0
    with ThreadPoolExecutor(jobs) as ex:
        res = dict(ex.map(one, work)) if root else {}
    out = []
    for i in ids:
        s = {k: v for k, v in SCENARIOS[i].items() if k not in ("fn", "controls")}
        r = res.get((i, -1))
        if r is None:
            out.append({**s, "status": "NOT RUN", "reason": "requires root for uid separation"})
            continue
        ok = bool(r["checks"]) and not r["error"] and all(c["ok"] for c in r["checks"])
        cs = []
        for c, patch in enumerate(SCENARIOS[i]["controls"]):
            cr = res.get((i, c))
            if cr is not None:
                failed = [x["check"] for x in cr["checks"] if not x["ok"]]
                cs.append({"defence_removed": sorted(patch), "attack_then_detected_by_test": bool(failed),
                           "failed_checks": failed, "error": cr["error"]})
        out.append({**s, "status": ("PARTIAL" if s["known_gaps"] else "PASS") if ok else "FAIL",
                    "actual": f"{sum(c['ok'] for c in r['checks'])}/{len(r['checks'])} checks as expected",
                    "error": r["error"], "checks": r["checks"], "defence_removal_controls": cs,
                    "evidence_artifact": f"experiments/stage25_36/ADVERSARIAL_TEST_MATRIX.json#{i}",
                    "verification_command": CMD.format(i)})
    count = {k: sum(1 for x in out if x["status"] == k) for k in ("PASS", "PARTIAL", "FAIL", "BLOCKED", "NOT RUN")}
    allc = [c for x in out for c in x.get("defence_removal_controls", [])]
    from independent_eval.common import tree_hash  # noqa: F401  (imported here so --help needs no openssl)
    import hashlib
    src = hashlib.sha256(b"".join(p.read_bytes() for d in ("independent_eval", "tests/independent_eval")
                                  for p in sorted((ROOT / d).glob("*.*")))).hexdigest()
    return {"schema": "rsix.stage25_36.adversarial_matrix.v1", "source_sha256": src,
            "python": platform.python_version(), "kernel": platform.release(),
            "status_rule": "PASS: all checks as expected. PARTIAL: same, but with a disclosed gap in coverage.",
            "counts": count, "checks": sum(len(x.get("checks", [])) for x in out),
            "controls": {"run": len(allc), "effective": sum(c["attack_then_detected_by_test"] for c in allc)},
            "scenarios": out}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("--out")
    ap.add_argument("--only")
    ap.add_argument("--no-controls", action="store_true")
    ap.add_argument("--child", nargs=2)
    a = ap.parse_args()
    if a.child:
        child(a.child[0], int(a.child[1]))
        return 0
    m = run(a.jobs, a.only.split(",") if a.only else None, not a.no_controls)
    if a.out:
        Path(a.out).write_text(json.dumps(m, indent=1) + "\n")
    for x in m["scenarios"]:
        cs = x.get("defence_removal_controls", [])
        print(f"{x['id']} {x['status']:8} controls {sum(c['attack_then_detected_by_test'] for c in cs)}/{len(cs)}  {x['objective']}")
        for c in x.get("checks", []):
            if not c["ok"]:
                print("     ", json.dumps(c))
        if x.get("error"):
            print("     ", x["error"])
        for c in cs:
            if not c["attack_then_detected_by_test"]:
                print("      INEFFECTIVE CONTROL", c)
    print(json.dumps({k: m[k] for k in ("counts", "checks", "controls")}))
    if m["counts"]["NOT RUN"]:
        return 3
    return int(bool(m["counts"]["FAIL"] or m["controls"]["run"] != m["controls"]["effective"]))


if __name__ == "__main__":
    sys.exit(main())
