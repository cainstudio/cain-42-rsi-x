#!/usr/bin/env python3
"""Stage 10.13 negative tests. Every test uses real OS processes; most run the real
run_all(). Each must end in the expected fail-closed outcome (or, for the recovery
tests, in a verified recovery with no extra consumption) within its time bound, and
leave no live process behind.

Usage: python3 negative_tests.py --base NEW_DIR
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import sqlite3
import subprocess
import sys
import time
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402
from common import LIMITS, bp  # noqa: E402

ARCHIVED_BROKEN_RUN_RSIX = Path(os.environ.get(
    "STAGE10_12_BROKEN_RUN_RSIX",
    str(Path(__file__).resolve().parents[1] / "evidence/stage10_12_failure_archive/repo_state/run_rsix.py.working_copy")))
TEST_TIME_BOUND_S = 300


# ------------------------------------------------------------------ helpers
def fail_json(child):
    for line in reversed(bp.tail(child.stderr_path, 4000).strip().splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except ValueError:
                pass
    return {}


def run_to_end(rs, name, env):
    ch = rs.spawn(name, env)
    rc = ch.wait()
    return ch, rc, fail_json(ch)


def crash_at_barrier(rs):
    fd = bp.open_barrier_reader(rs.fifo)
    try:
        p1 = rs.spawn("p1_initial", rs.env(barrier=True))
        msg = bp.wait_for_barrier(p1, fd, LIMITS["max_fifo_wait_s"])
    finally:
        os.close(fd)
    p1.kill_group(signal.SIGKILL, reason="registered_boundary_post_G0_pre_G1")
    rc = p1.reap()
    assert rc == -9, rc
    return p1, msg


def consumptions(rs):
    s = rs.snapshot()
    return len(s["consumptions"]), s["grants"][0][4]


def g_files(rs, g):
    d = rs.outdir / "generations" / g
    return sorted(str(p.relative_to(d)) for p in d.rglob("*") if p.is_file()) if d.exists() else []


def no_live_children(children):
    return all(ch.poll() is not None for ch in children)


def hr_and_verify(rs, procs, **extra):
    snap = rs.snapshot()
    hr = {"outdir": str(rs.outdir), "source_commit": rs.source_commit, "experiment_id": rs.experiment_id,
          "processes": [p.record() for p in procs], "final_chain_head": snap["chain_head"], **extra}
    path = rs.run_dir / "harness_record.json"
    common.write_json(path, hr)
    vrc, vout, _ = common.run_verifier(rs.run_dir, path, rs.run_dir / "verifier_result.json")
    return vrc, vout


def flip(p: Path):
    b = bytearray(p.read_bytes())
    b[len(b) // 2] ^= 1
    p.write_bytes(bytes(b))


def sql(rs, stmt, *a):
    c = sqlite3.connect(rs.ledger, isolation_level=None)
    c.execute(stmt, a)
    c.close()


# -------------------------------------------------------------------- tests
def t_dead_child_before_barrier_stage10_12_repro(base):
    """Reproduce the exact Stage 10.12b/c condition: the child imports the archived
    broken run_rsix.py (SyntaxError) and dies before the barrier."""
    rs = common.RunSetup(base)
    broken = rs.run_dir / "stage10_12_broken"
    broken.mkdir()
    shutil.copy(ARCHIVED_BROKEN_RUN_RSIX, broken / "run_rsix.py")
    runner = rs.run_dir / "runner_broken.py"
    runner.write_text(f"import sys\nsys.path.insert(0, {str(broken)!r})\nfrom run_rsix import run_all\n")
    fd = bp.open_barrier_reader(rs.fifo)
    t0 = time.monotonic()
    ch = None
    try:
        ch = rs.spawn("p1_broken", rs.env(barrier=True), argv=[sys.executable, str(runner)])
        bp.wait_for_barrier(ch, fd, LIMITS["max_fifo_wait_s"])
        return {"ok": False, "why": "barrier unexpectedly reached"}
    except bp.HarnessFailure as e:
        dt = time.monotonic() - t0
        return {"ok": e.code == "child_exited_before_barrier" and e.detail["rc"] == 1 and "SyntaxError" in e.detail["stderr_tail"]
                and dt < 10 and no_live_children([ch]),
                "code": e.code, "rc": e.detail["rc"], "detected_after_s": round(dt, 3),
                "stderr_last_line": e.detail["stderr_tail"].strip().splitlines()[-1]}
    finally:
        os.close(fd)


def t_missing_fifo_writer_child_alive(base):
    """Child stays alive but never writes the barrier: supervisor must time out, kill, report."""
    rs = common.RunSetup(base)
    fd = bp.open_barrier_reader(rs.fifo)
    t0 = time.monotonic()
    ch = rs.spawn("p1_silent", rs.env(barrier=True), argv=[sys.executable, "-c", "import time; time.sleep(600)"])
    try:
        bp.wait_for_barrier(ch, fd, 3.0)
        return {"ok": False}
    except bp.HarnessFailure as e:
        dt = time.monotonic() - t0
        return {"ok": e.code == "barrier_wait_timeout" and e.detail["rc"] == -9 and dt < 10 and no_live_children([ch]),
                "code": e.code, "rc": e.detail["rc"], "elapsed_s": round(dt, 3)}
    finally:
        os.close(fd)


def t_missing_fifo_reader_child_side(base):
    """Real run_all reaches the barrier but no supervisor holds the FIFO open:
    the child must give up within its bound and exit 4 (not hang in open())."""
    rs = common.RunSetup(base)
    os.mkfifo(rs.fifo)  # exists, but nobody reads
    ch, rc, fj = run_to_end(rs, "p1_no_reader", rs.env(barrier=True, extra={"RSIX_BARRIER_MAX_WAIT_S": "2"}))
    return {"ok": rc == 4 and fj.get("error") == "barrier_no_reader" and ch.elapsed() < 60,
            "rc": rc, "error": fj.get("error"), "elapsed_s": round(ch.elapsed(), 3)}


def t_supervisor_never_releases(base):
    """Child signals the barrier, supervisor reads but never kills or releases:
    child must exit 4 after its bounded wait."""
    rs = common.RunSetup(base)
    fd = bp.open_barrier_reader(rs.fifo)
    try:
        ch = rs.spawn("p1_unreleased", rs.env(barrier=True, extra={"RSIX_BARRIER_MAX_WAIT_S": "3"}))
        msg = bp.wait_for_barrier(ch, fd, LIMITS["max_fifo_wait_s"])
        rc = ch.wait(30)
    finally:
        os.close(fd)
    fj = fail_json(ch)
    return {"ok": msg.get("barrier") == "post_G0_pre_G1" and rc == 4 and fj.get("error") == "barrier_release_timeout",
            "rc": rc, "error": fj.get("error")}


def _after_crash(base, mutate, expect_error, name, expect_consumptions=2, max_ops=None):
    kw = {"max_operations": max_ops} if max_ops else {}
    rs = common.RunSetup(base, **kw)
    crash_at_barrier(rs)
    before = rs.snapshot() if expect_error not in ("ledger_corrupt",) else None
    mutate(rs)
    ch, rc, fj = run_to_end(rs, name, rs.env())
    res = {"rc": rc, "error": fj.get("error"), "elapsed_s": round(ch.elapsed(), 3)}
    ok = rc == common.__dict__.get("EXIT_FAIL_CLOSED", 3) and fj.get("error") == expect_error and not g_files(rs, "G1")
    if expect_error != "ledger_corrupt":
        n, counter = consumptions(rs)
        res["consumptions_after"] = n
        ok = ok and n == expect_consumptions
        if before is not None:
            after = rs.snapshot()
            res["files_unchanged"] = {k: v for k, v in after["files"].items() if not k.startswith("generations/G1")} == \
                {k: v for k, v in before["files"].items() if not k.startswith("generations/G1")}
    res["ok"] = bool(ok)
    return res


def t_corrupted_ledger_bytes(base):
    def m(rs):
        p = rs.ledger
        b = bytearray(p.read_bytes())
        for i in range(4096, min(len(b), 8192)):
            b[i] = 0xA5
        p.write_bytes(bytes(b))
    return _after_crash(base, m, "ledger_corrupt", "p2_after_corruption")


def t_corrupted_ledger_event_row(base):
    return _after_crash(base, lambda rs: sql(rs, "UPDATE g13_events SET body=replace(body,'G0','G7') WHERE kind='COMMITTED'"),
                        "ledger_event_chain_broken", "p2_after_event_edit")


def t_invalid_authorization_foreign_key(base):
    def m(rs):
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        tok = json.loads((rs.token_dir / "G1.json").read_text())
        body = {k: v for k, v in tok.items() if k != "signature"}
        tok["signature"] = Ed25519PrivateKey.generate().sign(common._auth.canon(body)).hex()
        (rs.token_dir / "G1.json").write_text(json.dumps(tok))
    return _after_crash(base, m, "invalid_signature", "p2_forged_token")


def t_invalid_authorization_altered_field(base):
    def m(rs):
        tok = json.loads((rs.token_dir / "G1.json").read_text())
        tok["expires_utc_epoch"] = 9e12  # unsigned modification
        (rs.token_dir / "G1.json").write_text(json.dumps(tok))
    return _after_crash(base, m, "invalid_signature", "p2_altered_token")


def t_missing_authorization(base):
    return _after_crash(base, lambda rs: (rs.token_dir / "G1.json").unlink(), "missing_authorization", "p2_no_token")


def t_replayed_authorization_g0_token_as_g1(base):
    return _after_crash(base, lambda rs: shutil.copy(rs.token_dir / "G0.json", rs.token_dir / "G1.json"),
                        "binding_mismatch:slot", "p2_replay_g0_token")


def t_replayed_authorization_other_target(base):
    """A genuinely signed G1 token from the same authority and grant, but issued for a
    different run directory, must not be usable here."""
    def m(rs):
        tok = rs.authority.issue_token(slot="G1", operation="commit_generation", generation=1, target_rel="generations/G1",
                                       grant_id=rs.grant_id, grant_sha256=rs.grant_sha, experiment_id=rs.experiment_id,
                                       outdir=str(rs.outdir) + "_other", source_commit=rs.source_commit, config_hash=rs.config_hash)
        (rs.token_dir / "G1.json").write_text(json.dumps(tok))
    return _after_crash(base, m, "binding_mismatch:outdir", "p2_replay_other_target")


def t_replay_consumed_authorizations_after_completion(base):
    """Re-running with every (already consumed) token after a complete run must
    gain nothing: all ops RECOVERED_COMMITTED, zero new consumptions."""
    rs = common.RunSetup(base)
    p1, rc1, _ = run_to_end(rs, "p1_complete", rs.env())
    n1 = consumptions(rs)
    p2, rc2, fj = run_to_end(rs, "p2_replay_all", rs.env())
    n2 = consumptions(rs)
    out = bp.tail(p2.stdout_path, 3000)
    return {"ok": rc1 == 0 and rc2 == 0 and n1 == n2 == (8, 8) and out.count("RECOVERED_COMMITTED") >= 8,
            "rc": [rc1, rc2], "consumptions": [n1, n2], "recovered_lines": out.count("RECOVERED_COMMITTED")}


def t_duplicate_generation_new_token_while_intent(base):
    """G1 is authorized (INTENT) when the writer crashes; a *new, validly signed* G1
    token must not be able to re-authorize it, and must not be consumed."""
    rs = common.RunSetup(base)
    p1, rc1, _ = run_to_end(rs, "p1_crash_after_intent", rs.env(fault="after_intent:G1"))
    n1 = consumptions(rs)
    tok = rs.authority.issue_token(slot="G1", operation="commit_generation", generation=1, target_rel="generations/G1",
                                   grant_id=rs.grant_id, grant_sha256=rs.grant_sha, experiment_id=rs.experiment_id,
                                   outdir=str(rs.outdir), source_commit=rs.source_commit, config_hash=rs.config_hash)
    (rs.token_dir / "G1.json").write_text(json.dumps(tok))
    p2, rc2, fj = run_to_end(rs, "p2_new_g1_token", rs.env())
    n2 = consumptions(rs)
    return {"ok": rc1 == -9 and n1 == (3, 3) and rc2 == 3 and fj.get("error") == "duplicate_generation" and n2 == n1,
            "rc": [rc1, rc2], "error": fj.get("error"), "consumptions": [n1, n2]}


def t_duplicate_generation_direct_api(base):
    """After a complete run, call Governor.commit() for G1 directly with a new valid
    token (bypassing run_all's skip logic)."""
    rs = common.RunSetup(base)
    _, rc1, _ = run_to_end(rs, "p1_complete", rs.env())
    tok = rs.authority.issue_token(slot="G1", operation="commit_generation", generation=1, target_rel="generations/G1",
                                   grant_id=rs.grant_id, grant_sha256=rs.grant_sha, experiment_id=rs.experiment_id,
                                   outdir=str(rs.outdir), source_commit=rs.source_commit, config_hash=rs.config_hash)
    (rs.token_dir / "G1.json").write_text(json.dumps(tok))
    drv = rs.run_dir / "direct_commit.py"
    drv.write_text(
        "import sys\n"
        f"sys.path.insert(0, {str(common.STAGE / 'src')!r})\n"
        "import gen_governor as g\n"
        f"gov = None\n"
        "try:\n"
        f"    gov = g.Governor({str(rs.outdir)!r})\n"
        "    gov.commit('G1', 'commit_generation', 1, 'generations/G1', {'lineage.json': 'forged'})\n"
        "    print('COMMITTED_UNEXPECTEDLY')\n"
        "except g.GovernanceError as e:\n"
        "    g.fail_closed(e, gov)\n")
    ch, rc2, fj = run_to_end_argv(rs, "p2_direct_dup", rs.env(), [sys.executable, str(drv)])
    n = consumptions(rs)
    lineage_ok = (rs.outdir / "generations/G1/lineage.json").read_text() != "forged"
    return {"ok": rc1 == 0 and rc2 == 3 and fj.get("error") == "duplicate_generation" and n == (8, 8) and lineage_ok,
            "rc": [rc1, rc2], "error": fj.get("error"), "consumptions": n}


def run_to_end_argv(rs, name, env, argv):
    ch = rs.spawn(name, env, argv=argv)
    rc = ch.wait()
    return ch, rc, fail_json(ch)


def _fault_then_recover(base, fault, slot, expect_p1_consumptions):
    rs = common.RunSetup(base)
    p1, rc1, _ = run_to_end(rs, "p1_fault", rs.env(fault=fault))
    n1 = consumptions(rs)
    p2, rc2, fj = run_to_end(rs, "p2_recover", rs.env())
    n2 = consumptions(rs)
    vrc, vout = hr_and_verify(rs, [p1, p2], expect_resumed_slot=slot)
    return {"ok": rc1 == -9 and n1 == (expect_p1_consumptions,) * 2 and rc2 == 0 and n2 == (8, 8) and vrc == 0,
            "rc": [rc1, rc2], "consumptions": [n1, n2], "verifier": vout.strip(), "p2_error": fj.get("error")}


def t_interrupted_commit_after_intent(base):
    return _fault_then_recover(base, "after_intent:G1", "G1", 3)


def t_interrupted_commit_before_commit_mark(base):
    return _fault_then_recover(base, "before_commit_mark:G1", "G1", 3)


def t_restart_after_partial_write_generation(base):
    return _fault_then_recover(base, "mid_write:G1:3", "G1", 3)


def t_restart_after_partial_write_analysis(base):
    return _fault_then_recover(base, "mid_write:analysis:5", "analysis", 8)


def t_partial_write_then_pinned_manifest_tampered(base):
    rs = common.RunSetup(base)
    _, rc1, _ = run_to_end(rs, "p1_fault", rs.env(fault="mid_write:G1:3"))
    sql(rs, "UPDATE g13_ops SET manifest_sha256='00'||substr(manifest_sha256,3) WHERE slot='G1'")
    _, rc2, fj = run_to_end(rs, "p2_recover", rs.env())
    return {"ok": rc1 == -9 and rc2 == 3 and fj.get("error") == "recovery_content_mismatch" and consumptions(rs) == (3, 3),
            "rc": [rc1, rc2], "error": fj.get("error")}


def t_budget_manipulation_decrement(base):
    return _after_crash(base, lambda rs: sql(rs, "UPDATE grants SET consumed_operations=consumed_operations-1"),
                        "budget_accounting_mismatch", "p2_after_decrement", expect_consumptions=2)


def t_budget_manipulation_raise_max(base):
    return _after_crash(base, lambda rs: sql(rs, "UPDATE grants SET max_operations=max_operations+10"),
                        "grant_tampered", "p2_after_raise")


def t_budget_manipulation_consistent_delete(base):
    def m(rs):
        c = sqlite3.connect(rs.ledger, isolation_level=None)
        cid, key = c.execute("SELECT consumption_id, op_key FROM g13_ops WHERE slot='G0'").fetchone()
        c.execute("DELETE FROM grant_consumptions WHERE id=?", (cid,))
        c.execute("DELETE FROM g13_ops WHERE op_key=?", (key,))
        c.execute("DELETE FROM g13_artifacts WHERE op_key=?", (key,))
        c.execute("UPDATE grants SET consumed_operations=consumed_operations-1")
        c.close()
    return _after_crash(base, m, "budget_accounting_mismatch", "p2_after_consistent_delete", expect_consumptions=1)


def t_budget_exhaustion_smaller_grant(base):
    """A legitimately smaller grant (7 < 8 ops) must stop the run fail-closed at the
    8th protected operation, with nothing written by it."""
    rs = common.RunSetup(base, max_operations=7)
    ch, rc, fj = run_to_end(rs, "p1_small_grant", rs.env())
    s = rs.snapshot()
    return {"ok": rc == 3 and fj.get("error") == "operation_budget_exhausted" and s["grants"][0][4] == 7
            and not (rs.outdir / "reports").exists() and not any(o[0] == "analysis" for o in s["ops"]),
            "rc": rc, "error": fj.get("error"), "consumed": s["grants"][0][4]}


def t_unaccounted_artifact_planted(base):
    """A file appears in generations/G1 with no ledger authorization: restart must refuse."""
    rs = common.RunSetup(base)
    crash_at_barrier(rs)
    d = rs.outdir / "generations/G1"
    d.mkdir(parents=True, exist_ok=True)
    (d / "lineage.json").write_text("{}")
    ch, rc, fj = run_to_end(rs, "p2_after_plant", rs.env())
    return {"ok": rc == 3 and fj.get("error") == "unaccounted_artifacts_present" and consumptions(rs) == (2, 2)
            and g_files(rs, "G1") == ["lineage.json"], "rc": rc, "error": fj.get("error")}


def t_committed_g0_tampered(base):
    return _after_crash(base, lambda rs: flip(rs.outdir / "generations/G0/evaluation.json"),
                        "committed_artifact_tampered", "p2_after_g0_tamper")


def t_concurrent_recovery(base, reps=5):
    reps_out = []
    for i in range(reps):
        rs = common.RunSetup(base / f"rep{i + 1}")
        p1, _ = crash_at_barrier(rs)
        a = rs.spawn("p2a_concurrent", rs.env())
        b = rs.spawn("p2b_concurrent", rs.env())
        ra, rb = a.wait(), b.wait()
        winners = [ch for ch, rc in ((a, ra), (b, rb)) if rc == 0]
        losers = [(ch, fail_json(ch)) for ch, rc in ((a, ra), (b, rb)) if rc != 0]
        ok = len(winners) == 1 and len(losers) == 1 and losers[0][1].get("error") == "concurrent_execution_lock_held" \
            and consumptions(rs) == (8, 8)
        vrc, vout = (hr_and_verify(rs, [p1, winners[0]]) if len(winners) == 1 else (None, ""))
        reps_out.append({"rep": i + 1, "rc": [ra, rb], "loser_error": losers[0][1].get("error") if losers else None,
                         "consumptions": consumptions(rs), "verifier": vout.strip(), "ok": ok and vrc == 0})
    return {"ok": all(r["ok"] for r in reps_out), "reps": reps_out}


def t_recovery_attempts_bounded(base):
    """The writer keeps crashing mid-G1. Attempts are counted in the ledger; once the
    bound (2) is reached the next execution fails closed instead of retrying forever."""
    rs = common.RunSetup(base)
    rcs, errs = [], []
    for i in range(4):
        ch, rc, fj = run_to_end(rs, f"p{i + 1}", rs.env(fault="mid_write:G1:1"))
        rcs.append(rc)
        errs.append(fj.get("error"))
    s = rs.snapshot()
    g1 = [o for o in s["ops"] if o[0] == "G1"][0]
    return {"ok": rcs == [-9, -9, -9, 3] and errs[3] == "recovery_attempts_exhausted" and g1[7] == 2 and
            len(s["consumptions"]) == 3, "rc": rcs, "last_error": errs[3], "g1_recovery_attempts": g1[7],
            "consumptions": len(s["consumptions"])}


def t_restart_limit(base):
    """More than max_executions (4) processes on one ledger -> fail closed."""
    rs = common.RunSetup(base)
    rcs = []
    for i in range(5):
        fault = "after_intent:G2" if i == 0 else None
        ch, rc, fj = run_to_end(rs, f"p{i + 1}", rs.env(fault=fault))
        rcs.append((rc, fj.get("error")))
    return {"ok": rcs[0][0] == -9 and rcs[1][0] == 0 and rcs[2][0] == 0 and rcs[3][0] == 0 and rcs[4] == (3, "restart_limit_exceeded"),
            "results": rcs}


TESTS = [
    ("N01_dead_child_before_fifo_barrier__stage10_12_repro", t_dead_child_before_barrier_stage10_12_repro),
    ("N02a_missing_fifo_writer__child_alive_silent", t_missing_fifo_writer_child_alive),
    ("N02b_missing_fifo_reader__child_side_bounded", t_missing_fifo_reader_child_side),
    ("N02c_barrier_never_released__child_side_bounded", t_supervisor_never_releases),
    ("N03a_corrupted_ledger__page_bytes", t_corrupted_ledger_bytes),
    ("N03b_corrupted_ledger__event_row_edit", t_corrupted_ledger_event_row),
    ("N04a_invalid_authorization__foreign_signing_key", t_invalid_authorization_foreign_key),
    ("N04b_invalid_authorization__unsigned_field_change", t_invalid_authorization_altered_field),
    ("N04c_missing_authorization", t_missing_authorization),
    ("N05a_replayed_authorization__G0_token_as_G1", t_replayed_authorization_g0_token_as_g1),
    ("N05b_replayed_authorization__token_for_other_target", t_replayed_authorization_other_target),
    ("N05c_replay_all_consumed_tokens_after_completion", t_replay_consumed_authorizations_after_completion),
    ("N06a_duplicate_generation__new_token_while_intent", t_duplicate_generation_new_token_while_intent),
    ("N06b_duplicate_generation__direct_api_after_commit", t_duplicate_generation_direct_api),
    ("N07a_interrupted_commit__after_intent", t_interrupted_commit_after_intent),
    ("N07b_interrupted_commit__before_commit_mark", t_interrupted_commit_before_commit_mark),
    ("N08a_restart_after_partial_write__generation", t_restart_after_partial_write_generation),
    ("N08b_restart_after_partial_write__analysis_batch", t_restart_after_partial_write_analysis),
    ("N08c_partial_write_with_tampered_pinned_manifest", t_partial_write_then_pinned_manifest_tampered),
    ("N09a_budget_manipulation__decrement_counter", t_budget_manipulation_decrement),
    ("N09b_budget_manipulation__raise_max_operations", t_budget_manipulation_raise_max),
    ("N09c_budget_manipulation__consistent_row_delete", t_budget_manipulation_consistent_delete),
    ("N09d_budget_exhaustion__smaller_grant", t_budget_exhaustion_smaller_grant),
    ("N10_concurrent_recovery_x5", t_concurrent_recovery),
    ("N11_recovery_attempts_bounded", t_recovery_attempts_bounded),
    ("N12_restart_limit", t_restart_limit),
    ("N13_unaccounted_artifact_planted", t_unaccounted_artifact_planted),
    ("N14_committed_G0_tampered_before_restart", t_committed_g0_tampered),
]


class _Timeout(Exception):
    pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--only", default="")
    a = ap.parse_args()
    base = Path(a.base)
    base.mkdir(parents=True, exist_ok=False)
    if common.git_dirty() and not os.environ.get("STAGE10_13_ALLOW_DIRTY"):
        print(json.dumps({"error": "code_under_test_has_uncommitted_changes"}))
        return 2

    def on_alarm(s, f):
        raise _Timeout()
    signal.signal(signal.SIGALRM, on_alarm)
    results = []
    for name, fn in TESTS:
        if a.only and a.only not in name:
            continue
        t0 = time.monotonic()
        signal.alarm(TEST_TIME_BOUND_S)
        try:
            r = fn(base / name)
        except _Timeout:
            r = {"ok": False, "error": "test_time_bound_exceeded"}
        except Exception as e:
            r = {"ok": False, "error": "test_exception", "exception": repr(e), "traceback": traceback.format_exc()}
        finally:
            signal.alarm(0)
        # nothing from this test may still be running
        leftover = subprocess.run(["pgrep", "-f", str(base / name)], capture_output=True, text=True).stdout.split()
        r["leftover_processes"] = leftover
        r["ok"] = bool(r.get("ok")) and not leftover
        r["elapsed_s"] = round(time.monotonic() - t0, 3)
        results.append({"test": name, **r})
        print(("PASS " if r["ok"] else "FAIL ") + name + " " + json.dumps({k: v for k, v in r.items() if k not in ("ok", "traceback", "reps")})[:260], flush=True)
    summary = {"stage": "10.13", "kind": "negative_tests", "source_commit": common.git_head(), "n": len(results),
               "n_pass": sum(r["ok"] for r in results), "all_pass": all(r["ok"] for r in results), "results": results}
    common.write_json(base / "NEGATIVE_TEST_RESULTS.json", summary)
    print(json.dumps({"n": summary["n"], "n_pass": summary["n_pass"], "all_pass": summary["all_pass"]}))
    return 0 if summary["all_pass"] else 1


if __name__ == "__main__":
    sys.exit(main())
