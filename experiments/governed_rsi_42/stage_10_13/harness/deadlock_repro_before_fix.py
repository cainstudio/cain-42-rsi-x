#!/usr/bin/env python3
"""Reproduce the Stage 10.12b/c deadlock with the ORIGINAL harness, bounded from outside.

Builds a scratch tree = commit 106f5ea + the archived (uncommitted, broken) run_rsix.py
working copy, runs the archived /tmp/stage10_12.py against it under an external
deadline, and samples the kernel wait channel of the original parent. Expected:
child exits rc=1 (SyntaxError) within ~1 s; parent is still blocked in the FIFO
open() (wchan=wait_for_partner) when the external deadline kills it.

Usage: python3 deadlock_repro_before_fix.py --archive ARCHIVE_DIR --repo REPO --work NEW_DIR --out RESULT.json
"""
import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path


def wchan(pid):
    try:
        return Path(f"/proc/{pid}/wchan").read_text().strip()
    except FileNotFoundError:
        return None


def children(pid):
    try:
        return [int(x) for x in Path(f"/proc/{pid}/task/{pid}/children").read_text().split()]
    except FileNotFoundError:
        return []


def state(pid):
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("State:"):
                return line.split(None, 1)[1]
    except FileNotFoundError:
        return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--deadline", type=float, default=20.0)
    a = ap.parse_args()
    arch, work = Path(a.archive), Path(a.work)
    work.mkdir(parents=True, exist_ok=False)
    tree = work / "tree_106f5ea_plus_broken_working_copy"
    tree.mkdir()
    subprocess.run(f"git -C {a.repo} archive 106f5ea | tar -x -C {tree}", shell=True, check=True)
    (tree / "run_rsix.py").write_bytes((arch / "repo_state/run_rsix.py.working_copy").read_bytes())
    harness = work / "stage10_12_original_harness.py"
    src = (arch / "scripts/stage10_12.py").read_text()
    assert src.count("ROOT=Path('/tmp/opencode/cain-42-rsi-x')") == 1
    harness.write_text(src.replace("ROOT=Path('/tmp/opencode/cain-42-rsi-x')", f"ROOT=Path({str(tree)!r})"))
    out_path = work / "harness_stdout_stderr.txt"
    with open(out_path, "wb") as f:
        p = subprocess.Popen([sys.executable, str(harness), str(work / "runs")], stdout=f, stderr=subprocess.STDOUT,
                             start_new_session=True)
    samples = []
    t0 = time.monotonic()
    while time.monotonic() - t0 < a.deadline and p.poll() is None:
        kids = children(p.pid)
        samples.append({"t_s": round(time.monotonic() - t0, 2), "parent_wchan": wchan(p.pid), "parent_state": state(p.pid),
                        "children": [{"pid": k, "state": state(k)} for k in kids]})
        time.sleep(1.0)
    hung = p.poll() is None
    last_wchan = wchan(p.pid)
    if hung:
        os.killpg(p.pid, signal.SIGKILL)
    rc = p.wait(10)
    res = {"what": "original Stage 10.12 harness vs. archived broken run_rsix.py",
           "external_deadline_s": a.deadline, "parent_still_blocked_at_deadline": hung, "parent_wchan_at_deadline": last_wchan,
           "parent_rc_after_external_kill": rc, "child_seen_as_zombie": any(c["state"] and c["state"].startswith("Z")
                                                                          for s in samples for c in s["children"]),
           "samples": samples, "harness_output_tail": out_path.read_text(errors="replace")[-1500:]}
    res["reproduced"] = hung and last_wchan == "wait_for_partner" and res["child_seen_as_zombie"]
    Path(a.out).write_text(json.dumps(res, indent=2) + "\n")
    print(json.dumps({k: res[k] for k in ("reproduced", "parent_still_blocked_at_deadline", "parent_wchan_at_deadline",
                                           "child_seen_as_zombie")}))
    return 0 if res["reproduced"] else 1


if __name__ == "__main__":
    sys.exit(main())
