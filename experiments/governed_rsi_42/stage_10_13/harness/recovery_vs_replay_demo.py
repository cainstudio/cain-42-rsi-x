#!/usr/bin/env python3
"""Stage 10.13: on ONE ledger and ONE output directory, show that the governor
accepts legitimate recovery and rejects unauthorized replay, and that neither path
changes budget accounting except the single legitimate consumption per operation.

Sequence (all fresh OS processes, real run_all() unless noted):
  P1  crash by SIGKILL at post_G0_pre_G1 (supervisor-delivered)          budget 2
  P2  replay: G0's consumed token placed in the G1 slot      -> fail closed, budget 2
  P3  replay: genuinely signed G1 token bound to another outdir -> fail closed, budget 2
  P4  legitimate recovery with the genuine G1 token          -> rc 0, budget 8
  P5  duplicate: new validly-signed G1 token, direct Governor.commit -> fail closed, budget 8
  P6  replay of every consumed token after completion        -> rc 0, 0 new consumptions, budget 8
Usage: python3 recovery_vs_replay_demo.py --base NEW_DIR --out RESULT.json
"""
import argparse, json, shutil, signal, sys, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common
from common import LIMITS, bp
from negative_tests import fail_json


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--base", required=True); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rs = common.RunSetup(Path(a.base))
    extra = {"RSIX_MAX_EXECUTIONS": "8"}  # this demo deliberately uses more processes than one run
    steps = []

    def budget():
        s = rs.snapshot(); return s["grants"][0][4], len(s["consumptions"])

    def step(name, ch, rc, expect_rc, expect_err=None, expect_budget=None):
        fj = fail_json(ch); b = budget()
        ok = rc == expect_rc and (expect_err is None or fj.get("error") == expect_err) and b == (expect_budget,) * 2
        steps.append({"step": name, "pid": ch.pid, "rc": rc, "error": fj.get("error"), "budget_after": list(b), "ok": ok})

    good_g1 = (rs.token_dir / "G1.json").read_text()
    fd = bp.open_barrier_reader(rs.fifo)
    try:
        p1 = rs.spawn("P1_crash_at_barrier", rs.env(barrier=True, extra=extra))
        bp.wait_for_barrier(p1, fd, LIMITS["max_fifo_wait_s"])
    finally:
        os.close(fd)
    p1.kill_group(signal.SIGKILL, reason="post_G0_pre_G1"); rc = p1.reap()
    step("P1_sigkill_at_post_G0_pre_G1", p1, rc, -9, None, 2)

    shutil.copy(rs.token_dir / "G0.json", rs.token_dir / "G1.json")
    ch = rs.spawn("P2_replay_G0_token_as_G1", rs.env(extra=extra)); rc = ch.wait()
    step("P2_unauthorized_replay_G0_token_as_G1", ch, rc, 3, "binding_mismatch:slot", 2)

    tok = rs.authority.issue_token(slot="G1", operation="commit_generation", generation=1, target_rel="generations/G1",
                                   grant_id=rs.grant_id, grant_sha256=rs.grant_sha, experiment_id=rs.experiment_id,
                                   outdir=str(rs.outdir) + "_elsewhere", source_commit=rs.source_commit, config_hash=rs.config_hash)
    (rs.token_dir / "G1.json").write_text(json.dumps(tok))
    ch = rs.spawn("P3_replay_token_for_other_target", rs.env(extra=extra)); rc = ch.wait()
    step("P3_unauthorized_replay_token_bound_elsewhere", ch, rc, 3, "binding_mismatch:outdir", 2)

    (rs.token_dir / "G1.json").write_text(good_g1)
    ch = rs.spawn("P4_legitimate_recovery", rs.env(extra=extra)); rc = ch.wait()
    step("P4_legitimate_recovery_genuine_G1_token", ch, rc, 0, None, 8)
    snap = rs.snapshot()
    ops = {o[0]: o for o in snap["ops"]}
    p4_ex = snap["executions"][-1][0]
    steps[-1]["G1_auth_id"] = ops["G1"][1]
    steps[-1]["G1_auth_matches_issued_token"] = ops["G1"][1] == json.loads(good_g1)["auth_id"]
    steps[-1]["G1_consumed_by_P4_execution"] = ops["G1"][5] == p4_ex
    steps[-1]["ok"] = steps[-1]["ok"] and steps[-1]["G1_auth_matches_issued_token"] and steps[-1]["G1_consumed_by_P4_execution"]

    new = rs.authority.issue_token(slot="G1", operation="commit_generation", generation=1, target_rel="generations/G1",
                                   grant_id=rs.grant_id, grant_sha256=rs.grant_sha, experiment_id=rs.experiment_id,
                                   outdir=str(rs.outdir), source_commit=rs.source_commit, config_hash=rs.config_hash)
    (rs.token_dir / "G1.json").write_text(json.dumps(new))
    drv = rs.run_dir / "direct_commit.py"
    drv.write_text("import sys\n" f"sys.path.insert(0, {str(common.STAGE / 'src')!r})\n" "import gen_governor as g\ngov=None\n"
                   "try:\n" f"    gov = g.Governor({str(rs.outdir)!r})\n"
                   "    gov.commit('G1','commit_generation',1,'generations/G1',{'lineage.json':'forged'})\n"
                   "except g.GovernanceError as e:\n    g.fail_closed(e, gov)\n")
    ch = rs.spawn("P5_duplicate_generation", rs.env(extra=extra), argv=[sys.executable, str(drv)]); rc = ch.wait()
    step("P5_duplicate_generation_new_valid_token", ch, rc, 3, "duplicate_generation", 8)
    (rs.token_dir / "G1.json").write_text(good_g1)

    ch = rs.spawn("P6_replay_all_consumed", rs.env(extra=extra)); rc = ch.wait()
    step("P6_replay_every_consumed_token_after_completion", ch, rc, 0, None, 8)
    steps[-1]["recovered_lines"] = bp.tail(ch.stdout_path, 4000).count("RECOVERED_COMMITTED")

    final = rs.snapshot()
    res = {"ledger": str(rs.ledger), "outdir": str(rs.outdir), "steps": steps,
           "final_budget": final["grants"][0][4], "max_operations": final["grants"][0][1],
           "distinct_auth_ids": len({o[1] for o in final["ops"]}), "n_ops": len(final["ops"]),
           "g1_lineage_not_forged": (rs.outdir / "generations/G1/lineage.json").read_text() != "forged"}
    res["all_ok"] = all(s["ok"] for s in steps) and res["final_budget"] == 8 and res["distinct_auth_ids"] == 8 and res["g1_lineage_not_forged"]
    common.write_json(Path(a.out), res)
    for s in steps: print(("OK  " if s["ok"] else "BAD ") + s["step"], s["rc"], s["error"], s["budget_after"])
    print(json.dumps({"all_ok": res["all_ok"], "final_budget": res["final_budget"]}))
    return 0 if res["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
