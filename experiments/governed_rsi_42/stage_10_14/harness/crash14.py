#!/usr/bin/env python3
"""Stage 10.14 crash/restart experiment under privilege separation (3 independent runs).

  python3 crash14.py --commit <sha> --campaign <name> [--runs 3] [--dev]

Each run: fresh run dir, fresh grant, fresh keys. Execution p1 (fresh UID) runs actual
run_all() via the broker; at the registered post_G0_pre_G1 barrier the broker reports
to the supervisor, which SIGKILLs the child's AND the broker's process groups
(SUPERVISOR-DELIVERED; the governed code does not choose the moment). Execution p2 is
a fresh OS process under a different fresh UID with a fresh broker.
"""
import argparse
import json
import os
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sup14 as S  # noqa: E402
import authority14 as A  # noqa: E402
from adv14 import Checks, ops, consumed, kinds  # noqa: E402


def one(code, commit, runs_root, export, i):
    C = Checks()
    run = S.Run14(runs_root / f"run{i}", code, commit)
    p1 = run.execution("p1", barrier=True)
    bev = p1.wait_event("barrier")
    at = run.snapshot()
    o_at = ops(at)
    g0_files = {k: v for k, v in at["files"].items() if k.startswith("generations/G0/")}
    C("1 G0 durably committed before kill (ledger COMMITTED + 6 hashed files)", o_at.get("G0", {}).get("state") == "COMMITTED" and len(g0_files) == 6,
      {"G0": o_at.get("G0"), "files": len(g0_files)})
    C("1 barrier reported by broker with p1 identity", bev["child_pid"] == p1.child_pid and bev["child_uid"] == p1.uid)
    p1.kill_all("supervisor_sigkill_at_post_G0_pre_G1")
    run.anchor("after_p1_kill")
    C("2 SIGKILL delivered by supervisor: child rc -9, broker rc -9", p1.child.returncode == -9 and p1.broker.returncode == -9,
      [p1.child.returncode, p1.broker.returncode])
    C("2 no process of p1's UID survives", not p1.leftover_uid_processes and
      not os.popen(f"pgrep -U {p1.uid}").read().split(), p1.leftover_uid_processes)
    after_kill = run.snapshot()
    C("2 nothing beyond the barrier was committed (2 consumed, G1 absent)", consumed(after_kill) == 2 and "G1" not in ops(after_kill))
    p2 = run.execution("p2")
    C("3 fresh process: new PID, new starttime, new UID", p2.child_pid != p1.child_pid and p2.child_starttime != p1.child_starttime and
      p2.uid != p1.uid, [p1.child_pid, p2.child_pid, p1.uid, p2.uid])
    rc = p2.wait()
    run.anchor("after_p2")
    s = run.snapshot()
    o = ops(s)
    exids = [e[0] for e in s["executions"]]
    C("4 G0 not re-executed: same auth_id + consumption id, recovered not consumed",
      o["G0"]["auth_id"] == o_at["G0"]["auth_id"] and o["G0"]["cid"] == o_at["G0"]["cid"] and
      sum(1 for c in s["consumptions"] if c[2] == "commit_generation" and c[4] == 0) == 1)
    p2_events = [e for e in s["events"] if e[1] == exids[-1]]
    C("4 p2 recovered prereg and G0 without consumption", [json.loads(e[3]).get("slot") for e in p2_events if e[2] == "RECOVERED_COMMITTED"][:2] ==
      ["prereg", "G0"] and not any(e[2] == "AUTH_CONSUMED" and json.loads(e[3]).get("slot") in ("prereg", "G0") for e in p2_events))
    C("4 G0 files byte-identical after restart", all(s["files"][k] == v for k, v in g0_files.items()))
    C("5 G1 authorization distinct from G0 and consumed by p2", o["G1"]["auth_id"] != o["G0"]["auth_id"] and
      s["ops"][[x[0] for x in s["ops"]].index("G1")][5] == exids[-1])
    C("6 G1 committed (NEW) by p2; run completes rc 0", rc == 0 and o["G1"]["state"] == "COMMITTED" and o["G1"]["disposition"] == "NEW",
      [rc, o.get("G1"), p2.child_error()])
    C("7 budget 8/8, 8 ops committed, 124 files", consumed(s) == 8 and len(s["ops"]) == 8 and len(s["files"]) == 124,
      [consumed(s), len(s["ops"]), len(s["files"])])
    C("7 lineage: p2 parent = p1, p1 CRASHED, one CRASH_DETECTED", s["executions"][1][5] == s["executions"][0][0] and
      s["executions"][0][6] == "CRASHED" and kinds(s).count("CRASH_DETECTED") == 1)
    fin = S.finalize(run, f"run{i}", expected={"outcome": "COMPLETE", "consumed": 8, "dispositions": {"G0": "NEW", "G1": "NEW"}},
                     fault_source="supervisor-delivered", export_root=export,
                     extra={"barrier_event": bev, "g0_auth_id": o["G0"]["auth_id"], "g1_auth_id": o["G1"]["auth_id"]})
    C("7 independent verifier PASS (ledger/manifest/hash/lineage/budget reconciliation)", fin["verdict"] == "PASS", fin["failed_checks"])
    seven = {"1_g0_commit": {"auth_id": o_at["G0"]["auth_id"], "consumption_id": o_at["G0"]["cid"], "files": len(g0_files),
                             "chain_head_at_barrier": bev["chain_head"]},
             "2_sigkill": {"p1_child_rc": p1.child.returncode, "p1_broker_rc": p1.broker.returncode, "delivered_by": "supervisor",
                           "killed": p1.killed},
             "3_fresh_process": {"p1": [p1.child_pid, p1.child_starttime, p1.uid], "p2": [p2.child_pid, p2.child_starttime, p2.uid]},
             "4_no_duplicate_g0": {"g0_consumptions": 1, "budget_after_kill": consumed(after_kill), "budget_final": consumed(s)},
             "5_g1_authorization": {"auth_id": o["G1"]["auth_id"], "consumed_by_execution": exids[-1]},
             "6_g1_outcome": {"state": o["G1"]["state"], "disposition": o["G1"]["disposition"], "p2_rc": rc},
             "7_reconciliation": {"verifier": fin["verdict"], "failed": fin["failed_checks"], "files": len(s["files"]),
                                  "events": len(s["events"]), "final_chain_head": s["chain_head"]}}
    return {"run": i, "pass": C.ok, "checks": C.items, "seven_items": seven}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--commit", required=True)
    ap.add_argument("--campaign", required=True)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--dev", action="store_true")
    a = ap.parse_args()
    if os.geteuid() != 0:
        sys.exit("must run as root")
    code = S.REPO  # the tree this script runs from
    if not str(code).startswith(str(S.BASE / "code") + "/"):
        sys.exit("run from a frozen code export (see run_campaign14.sh)")
    if not a.dev and code.name != a.commit:
        sys.exit("code export does not match --commit")
    root = S.BASE / "campaigns" / a.campaign
    export = root / "export/crash_restart"
    export.mkdir(parents=True, exist_ok=True)
    commit = "DEV-UNCOMMITTED" if a.dev else a.commit
    res = []
    for i in range(1, a.runs + 1):
        t0 = time.time()
        try:
            r = one(code, commit, root / "runs/crash_restart", export, i)
        except Exception as e:  # a harness failure is a FAILED run, never skipped
            r = {"run": i, "pass": False, "error": f"{type(e).__name__}: {e} {getattr(e, 'detail', '')}"}
        r["elapsed_s"] = round(time.time() - t0, 2)
        res.append(r)
        print(f"run{i} {'PASS' if r['pass'] else 'FAIL'}", r.get("error", ""), flush=True)
        for c in r.get("checks", []):
            if not c["pass"]:
                print("   FAILED", c["check"], json.dumps(c["observed"], default=str)[:500])
    out = {"schema": A.SCHEMA, "suite": "crash_restart", "source_commit": commit, "dev": a.dev, "runs": res,
           "passed": sum(r["pass"] for r in res), "total": len(res)}
    (root / "crash_restart_results.json").write_text(json.dumps(out, indent=2, sort_keys=True, default=str) + "\n")
    print(f"CRASH_RESTART {out['passed']}/{out['total']}")
    return 0 if out["passed"] == out["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
