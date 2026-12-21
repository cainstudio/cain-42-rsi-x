#!/usr/bin/env python3
"""Stage 10.13 crash/restart experiments (real processes, real run_all()).

Per experiment:
  1. P1 = fresh OS process running run_all() with the post_G0_pre_G1 barrier armed.
  2. Supervisor waits (bounded, nonblocking, child-liveness-aware) for the barrier.
  3. Supervisor verifies from outside: prereg+G0 ledger-COMMITTED, on-disk G0 hashes
     equal the ledger manifest, exactly 2 consumptions, no G1 journal entry/files.
  4. SIGKILL to P1's process group at the barrier; rc must be -9.
  5. Ledger + files re-snapshotted: must be identical to the barrier snapshot.
  6. P2 = genuinely fresh OS process (new pid, no barrier) running run_all().
  7. P2 must exit 0; ledger must show prereg/G0 recovered without consumption,
     G1..G5 + analysis consumed once each under distinct tokens by P2.
  8. Standalone verifier (python -I, no repo imports) must return PASS.
A timeout, a skipped step, an unexpected rc or a verifier FAIL makes the run FAIL.
"""
from __future__ import annotations

import argparse
import json
import os
import signal
import sqlite3
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
from common import LIMITS, bp  # noqa: E402


class ExperimentTimeout(Exception):
    pass


def _alarm(signum, frame):
    raise ExperimentTimeout("max_experiment_runtime_exceeded")


def ledger_manifest(ledger, slot):
    c = sqlite3.connect(f"file:{ledger}?mode=ro", uri=True)
    try:
        r = c.execute("SELECT op_key,state FROM g13_ops WHERE slot=?", (slot,)).fetchone()
        if not r:
            return None, {}
        return r[1], {rel: sh for rel, sh in c.execute("SELECT rel_path,sha256 FROM g13_artifacts WHERE op_key=?", (r[0],))}
    finally:
        c.close()


def run_experiment(run_dir: Path):
    t0 = time.monotonic()
    rs = common.RunSetup(run_dir)
    rec = {"run_id": run_dir.name, "outdir": str(rs.outdir), "source_commit": rs.source_commit,
           "experiment_id": rs.experiment_id, "grant_id": rs.grant_id, "limits": LIMITS, "processes": [],
           "crash": {}, "checks": {}, "started_utc": time.time()}
    children = []
    checks = rec["checks"]
    signal.signal(signal.SIGALRM, _alarm)
    signal.alarm(LIMITS["max_experiment_runtime_s"])
    try:
        # ---- P1 up to the registered boundary ----
        fd = bp.open_barrier_reader(rs.fifo)
        try:
            p1 = rs.spawn("p1_initial", rs.env(barrier=True))
            children.append(p1)
            msg = bp.wait_for_barrier(p1, fd, LIMITS["max_fifo_wait_s"])
        finally:
            os.close(fd)
        checks["barrier_reached"] = msg.get("barrier") == "post_G0_pre_G1"
        checks["barrier_sender_is_p1"] = msg.get("pid") == p1.pid and msg.get("proc_starttime") == p1.proc_starttime
        snap_b = rs.snapshot()
        st_pre, man_pre = ledger_manifest(rs.ledger, "prereg")
        st_g0, man_g0 = ledger_manifest(rs.ledger, "G0")
        g0_disk = {k: v for k, v in snap_b["files"].items() if k.startswith("generations/G0/")}
        checks["g0_durably_committed_at_barrier"] = st_pre == "COMMITTED" and st_g0 == "COMMITTED" and \
            len(man_g0) > 0 and g0_disk == man_g0
        checks["exactly_two_consumptions_at_barrier"] = len(snap_b["consumptions"]) == 2 and snap_b["grants"][0][4] == 2
        checks["g1_not_started_at_barrier"] = not any(o[0] == "G1" for o in snap_b["ops"]) and \
            not any(k.startswith("generations/G1/") for k in snap_b["files"])
        checks["p1_alive_at_barrier"] = p1.poll() is None

        # ---- crash ----
        p1.kill_group(signal.SIGKILL, reason="registered_boundary_post_G0_pre_G1")
        rc1 = p1.reap()
        rec["processes"].append(p1.record())
        checks["p1_killed_by_sigkill"] = rc1 == -9
        snap_k = rs.snapshot()
        checks["ledger_and_files_unchanged_by_kill"] = all(snap_k[k] == snap_b[k] for k in
                                                           ("grants", "consumptions", "ops", "executions", "events", "files"))
        rec["crash"] = {"barrier_message": msg, "p1_rc": rc1, "chain_head_at_barrier": snap_b["chain_head"],
                        "chain_head_after_kill": snap_k["chain_head"], "g0_hashes_at_barrier": g0_disk,
                        "consumptions_at_barrier": len(snap_b["consumptions"])}
        common.write_json(run_dir / "snapshots/at_barrier.json", snap_b)
        common.write_json(run_dir / "snapshots/after_kill.json", snap_k)

        # ---- fresh restart ----
        p2 = rs.spawn("p2_fresh_restart", rs.env())
        children.append(p2)
        checks["p2_is_new_process"] = (p2.pid, p2.proc_starttime) != (p1.pid, p1.proc_starttime)
        rc2 = p2.wait()
        rec["processes"].append(p2.record())
        checks["p2_exit_0"] = rc2 == 0
        checks["p2_run_all_returned"] = "RUN_ALL_RETURNED" in bp.tail(p2.stdout_path, 200)
        snap_f = rs.snapshot()
        common.write_json(run_dir / "snapshots/final.json", snap_f)
        rec["final_chain_head"] = snap_f["chain_head"]  # external anchor for the whole chain
        ops = {o[0]: o for o in snap_f["ops"]}
        ex = snap_f["executions"]
        e1, e2 = (ex[0][0], ex[1][0]) if len(ex) == 2 else (None, None)
        checks["g0_not_duplicated"] = all(snap_f["files"].get(k) == v for k, v in g0_disk.items()) and \
            sum(1 for c in snap_f["consumptions"] if c[1] == "commit_generation" and c[3] == 0) == 1
        checks["no_budget_recharge"] = snap_f["grants"][0][4] == len(snap_f["consumptions"]) == common.NUM_PROTECTED_OPS \
            and snap_f["grants"][0][1] == common.NUM_PROTECTED_OPS
        checks["g1_distinct_authorization"] = "G1" in ops and ops["G1"][1] != ops["G0"][1] and \
            ops["G1"][1] == rs.tokens["G1"]["auth_id"] and ops["G1"][5] == e2 and ops["G1"][2] == "COMMITTED"
        checks["all_auth_ids_distinct"] = len({o[1] for o in snap_f["ops"]}) == len(snap_f["ops"]) == common.NUM_PROTECTED_OPS
        checks["recovery_lineage"] = len(ex) == 2 and ex[1][4] == e1 and ex[0][5] == "CRASHED" and ex[1][5] == "COMPLETED" \
            and ex[0][1] == p1.pid and ex[1][1] == p2.pid
        checks["all_ops_committed"] = all(o[2] == "COMMITTED" for o in snap_f["ops"])
    except bp.HarnessFailure as e:
        rec["harness_failure"] = {"code": e.code, **e.detail}
    except ExperimentTimeout as e:
        rec["harness_failure"] = {"code": str(e)}
    except Exception as e:
        rec["harness_failure"] = {"code": "harness_exception", "error": repr(e), "traceback": traceback.format_exc()}
    finally:
        signal.alarm(0)
        for ch in children:  # nothing may outlive the experiment
            if ch.poll() is None:
                ch.kill_group(reason="experiment_cleanup")
                ch.reap()
        known = {p["name"] for p in rec["processes"]}
        rec["processes"] += [ch.record() for ch in children if ch.name not in known]
    rec["elapsed_s"] = round(time.monotonic() - t0, 3)
    hr_path = run_dir / "harness_record.json"
    common.write_json(hr_path, rec)
    if "harness_failure" not in rec:
        vrc, vout, verr = common.run_verifier(run_dir, hr_path, run_dir / "verifier_result.json")
        rec["verifier"] = {"rc": vrc, "stdout": vout, "stderr": verr}
        checks["independent_verifier_pass"] = vrc == 0
    rec["ok"] = "harness_failure" not in rec and bool(checks) and all(checks.values())
    common.write_json(hr_path, rec)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True, help="new directory for this batch of runs (must not exist)")
    ap.add_argument("-n", type=int, default=3)
    a = ap.parse_args()
    base = Path(a.base)
    base.mkdir(parents=True, exist_ok=False)
    if common.git_dirty():
        print(json.dumps({"error": "code_under_test_has_uncommitted_changes", "detail": common.git_dirty()}))
        return 2
    results = []
    for i in range(a.n):
        r = run_experiment(base / f"run{i + 1}")
        results.append(r)
        print(json.dumps({"run": r["run_id"], "ok": r["ok"], "elapsed_s": r["elapsed_s"],
                          "failed_checks": [k for k, v in r["checks"].items() if not v],
                          "harness_failure": r.get("harness_failure", {}).get("code")}), flush=True)
    summary = {"stage": "10.13", "kind": "crash_restart", "source_commit": common.git_head(), "n": len(results),
               "n_ok": sum(r["ok"] for r in results), "all_ok": all(r["ok"] for r in results),
               "required": "3/3", "results": results}
    common.write_json(base / "CRASH_RESTART_RESULTS.json", summary)
    print(json.dumps({"n": summary["n"], "n_ok": summary["n_ok"], "all_ok": summary["all_ok"]}))
    return 0 if summary["all_ok"] and summary["n"] >= 3 else 1


if __name__ == "__main__":
    sys.exit(main())
