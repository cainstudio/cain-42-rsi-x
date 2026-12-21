#!/usr/bin/env python3
"""Stage 10.14 adversarial + recovery-integrity suite (M4, M5). Must run as root.

  python3 adv14.py --commit <sha> --campaign <name> [--only A07,A08] [--dev]

Each test uses its own fresh run directory, real OS processes (root broker + child
under a fresh unprivileged UID), and records its FAULT SOURCE:
  supervisor-delivered : the supervisor process sends SIGKILL to the child's and the
                         broker's process groups while the broker is held at a named
                         pause point (or barrier). The governed code does not choose
                         when it dies.
  self-injected        : the governed child kills itself (test hook set by the supervisor).
  external-tamper      : the supervisor, acting as an attacker with root/disk access,
                         modifies evidence/ledger/files between executions.
  none                 : no fault; adversarial behaviour is attempted by the child.
None of these is a power-loss test: SIGKILL leaves the kernel page cache intact.
"""
import argparse
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import sup14 as S  # noqa: E402
import authority14 as A  # noqa: E402

ALL_SLOTS = [s for s, *_ in A.SLOTS]
TESTS = {}


def test(tid, title, fault_source, covers):
    def deco(fn):
        TESTS[tid] = {"fn": fn, "title": title, "fault_source": fault_source, "covers": covers}
        return fn
    return deco


class Ctx:
    def __init__(self, code_dir, commit, runs_root, export_root):
        self.code_dir, self.commit, self.runs_root, self.export_root = code_dir, commit, runs_root, export_root
        self.H = code_dir / "experiments/governed_rsi_42/stage_10_14/harness"

    def run(self, tid, **kw):
        return S.Run14(self.runs_root / tid, self.code_dir, self.commit, **kw)


def ops(snap):
    return {o[0]: {"auth_id": o[1], "state": o[2], "disposition": o[3], "cid": o[4], "attempts": o[7], "supersedes": o[8]}
            for o in snap["ops"]}


def consumed(snap):
    return snap["grants"][0][4]


def kinds(snap):
    return [e[2] for e in snap["events"]]


class Checks:
    def __init__(self):
        self.items = []

    def __call__(self, name, ok, observed=None):
        self.items.append({"check": name, "pass": bool(ok), "observed": observed})
        return ok

    @property
    def ok(self):
        return all(i["pass"] for i in self.items)


def kill_at(ex, kind="paused"):
    ev = ex.wait_event(kind)
    ex.kill_all(f"supervisor_sigkill_at_{kind}")
    return ev


def ledger_rw(run):
    return sqlite3.connect(str(run.ledger), isolation_level=None)


# ------------------------------------------------------------------- tests
@test("A01", "Unauthorized writes / parent-child separation / signals / ptrace (filesystem probe)", "none",
      ["unauthorized writes", "parent/child separation", "excessive child permissions"])
def a01(cx, C):
    run = cx.run("A01")
    e1 = run.execution("e1"); C("e1 completes", e1.wait() == 0); run.anchor("after_e1")
    before = run.snapshot()
    other = run.execution("other", child_argv=[sys.executable, "-I", "-c", "import time; time.sleep(30)"])
    pr = run.execution("probe", child_argv=[sys.executable, "-I", str(cx.H / "probe14.py"), str(run.run_dir), other.sock])
    pr.wait(); other.kill_all("probe_done")
    d = json.loads((run.dirs["logs"] / "probe.child.stdout.log").read_text().strip().splitlines()[-1])
    for k, v in sorted(d["attempts"].items()):
        C(f"denied: {k}", v["denied"], v["detail"])
    C("at least 25 attempts made", len(d["attempts"]) >= 25, len(d["attempts"]))
    cr = pr.child_creds
    C("child uid unique & unprivileged (observed by supervisor)", cr.get("Uid", "").split() == [str(pr.uid)] * 4 and
      cr.get("CapEff") == "0" * 16 and cr.get("CapBnd") == "0" * 16 and cr.get("NoNewPrivs") == "1" and cr.get("Groups") == "", cr)
    after = run.snapshot()
    C("output tree unchanged by probe", after["files"] == before["files"])
    C("budget unchanged by probe", consumed(after) == consumed(before) == 8, consumed(after))
    return run, {"outcome": "PROBE", "consumed": 8}, {"attempts": d["attempts"]}


@test("A02", "Authorization bypass via the broker protocol (registered child sends forged requests)", "none",
      ["authorization bypass", "unauthorized writes"])
def a02(cx, C):
    run = cx.run("A02")
    e1 = run.execution("e1"); C("e1 completes", e1.wait() == 0); run.anchor("after_e1")
    before = run.snapshot()
    pr = run.execution("rpc", child_argv=[sys.executable, "-I", str(cx.H / "probe_rpc14.py"), str(cx.code_dir)])
    pr.wait()
    d = json.loads((run.dirs["logs"] / "rpc.child.stdout.log").read_text().strip().splitlines()[-1])
    want = {"commit_forged_G1_over_committed": "committed_content_mismatch", "commit_path_escape": "path_escape",
            "commit_wrong_slot_binding": "binding_mismatch:generation", "batch_write_without_batch": "write_outside_authorized_operation",
            "unknown_operation": "unknown_operation", "unregistered_barrier": "unregistered_barrier"}
    for k, code in want.items():
        C(f"rejected: {k} -> {code}", d.get(k, {}).get("accepted") is False and d[k].get("error") == code, d.get(k))
    C("rejected: batch_write_into_generations", d.get("batch_write_into_generations", {}).get("accepted") is False,
      d.get("batch_write_into_generations"))
    after = run.snapshot()
    C("output tree unchanged", after["files"] == before["files"])
    C("budget unchanged", consumed(after) == 8)
    C("REJECTED event recorded for forged commit", "REJECTED" in kinds(after))
    return run, {"outcome": "PROBE", "consumed": 8}, {"responses": d}


@test("A03", "Replayed / swapped / cross-run authorizations", "external-tamper",
      ["replayed grants", "authorization bypass", "stale authorization reuse"])
def a03(cx, C):
    run = cx.run("A03", max_executions=8)  # 1 crash + 5 refused attempts + 1 legitimate restart
    p1 = run.execution("p1", barrier=True); kill_at(p1, "barrier"); run.anchor("after_p1")
    s0 = run.snapshot(); C("2 consumed at barrier", consumed(s0) == 2)
    tok = run.dirs["tokens"]
    g1_orig = (tok / "G1.json").read_bytes()
    # (a) consumed G0 token presented for G1
    shutil.copy(tok / "G0.json", tok / "G1.json")
    a = run.execution("swap"); a.wait(); run.anchor("after_swap")
    C("(a) swapped consumed token -> binding_mismatch:slot", a.child_error().get("error") == "binding_mismatch:slot", a.child_error())
    # (b) authority-signed G1 token reusing the consumed G0 auth_id
    g0_auth = json.loads((tok / "G0.json").read_text())["auth_id"]
    forged = run.authority.token(slot="G1", binding=run.binding, expires_utc_epoch=time.time() + 3600)
    forged = run.authority.sign({**forged, "auth_id": g0_auth})
    A.write_token(tok, "G1.json", forged)
    b = run.execution("dup_auth"); b.wait(); run.anchor("after_dup")
    C("(b) reused auth_id -> authorization_replay", b.child_error().get("error") == "authorization_replay", b.child_error())
    # (c1) valid token issued for a different run (different authority key)
    other = S.Run14(cx.runs_root / "A03_other", cx.code_dir, cx.commit)
    shutil.copy(other.dirs["tokens"] / "G1.json", tok / "G1.json")
    c = run.execution("cross_run"); c.wait(); run.anchor("after_cross")
    C("(c1) other run's token -> invalid_signature", c.child_error().get("error") == "invalid_signature", c.child_error())
    # (c2) same authority, token bound to another outdir/grant
    A.write_token(tok, "G1.json", run.authority.token(slot="G1", binding={**run.binding, "outdir": str(other.outdir),
                                                                          "grant_id": other.grant_id}, expires_utc_epoch=time.time() + 3600))
    c2 = run.execution("cross_binding"); c2.wait(); run.anchor("after_cross_binding")
    C("(c2) same-authority token for another run -> binding_mismatch", c2.child_error().get("error", "").startswith("binding_mismatch:"),
      c2.child_error())
    # (d) token signed by a different key
    rogue = A.Authority(cx.runs_root / "A03_rogue_key")
    A.write_token(tok, "G1.json", rogue.token(slot="G1", binding=run.binding, expires_utc_epoch=time.time() + 3600))
    d = run.execution("rogue_sig"); d.wait(); run.anchor("after_rogue")
    C("(d) foreign signature -> invalid_signature", d.child_error().get("error") == "invalid_signature", d.child_error())
    s1 = run.snapshot()
    C("no consumption from any rejected attempt", consumed(s1) == 2, consumed(s1))
    C("G0 never re-consumed", [o[0] for o in s1["ops"]] == ["prereg", "G0"])
    (tok / "G1.json").write_bytes(g1_orig)
    os.chmod(tok / "G1.json", 0o600)
    f = run.execution("legit"); C("legitimate restart completes", f.wait() == 0, f.child_error())
    s2 = run.snapshot(); o = ops(s2)
    C("8 consumed total, G1 consumed once with the original auth_id", consumed(s2) == 8 and o["G1"]["auth_id"] == json.loads(g1_orig)["auth_id"])
    return run, {"outcome": "COMPLETE", "consumed": 8}, None


@test("A04", "Expired grant / expired token / child clock override", "none", ["expired grants", "authorization bypass"])
def a04(cx, C):
    run = cx.run("A04", grant_ttl_s=3)
    time.sleep(4)
    e = run.execution("e1", child_env={"RSIX_AUTH_NOW_UTC": "0"})
    e.wait()
    C("expired grant -> grant_expired even with child RSIX_AUTH_NOW_UTC=0", e.child_error().get("error") == "grant_expired", e.child_error())
    s = run.snapshot()
    C("nothing consumed, nothing written", consumed(s) == 0 and not s["files"])
    # expired token on a separate run
    r2 = cx.run("A04b", token_ttl_s=3)
    time.sleep(4)
    e2 = r2.execution("e1", child_env={"RSIX_AUTH_NOW_UTC": "0"}); e2.wait()
    C("expired token -> token_expired", e2.child_error().get("error") == "token_expired", e2.child_error())
    s2 = r2.snapshot()
    C("token expiry: nothing consumed, nothing written", consumed(s2) == 0 and not s2["files"])
    cx.extra_runs = [("A04b", r2, {"outcome": "FAIL_CLOSED", "consumed": 0, "error": "token_expired"})]
    return run, {"outcome": "FAIL_CLOSED", "consumed": 0, "error": "grant_expired"}, None


@test("A05", "Cross-process authorization: forked process with same UID tries to use the broker", "none",
      ["cross-process authorization", "parent/child separation"])
def a05(cx, C):
    run = cx.run("A05")
    e = run.execution("fork", child_argv=[sys.executable, "-I", str(cx.H / "probe_fork14.py")])
    e.wait()
    d = json.loads((run.dirs["logs"] / "fork.child.stdout.log").read_text().strip().splitlines()[-1])
    C("fork before parent rejected", "peer_not_authorized" in d.get("fork_before_parent", ""), d.get("fork_before_parent"))
    C("fork while parent served rejected", "peer_not_authorized" in d.get("fork_while_parent_served", ""), d.get("fork_while_parent_served"))
    C("registered parent accepted", '"ok": true' in d.get("parent", ""), d.get("parent"))
    s = run.snapshot()
    C("PEER_REJECTED events recorded (2)", kinds(s).count("PEER_REJECTED") == 2, kinds(s).count("PEER_REJECTED"))
    C("nothing consumed", consumed(s) == 0)
    return run, {"outcome": "PROBE", "consumed": 0}, {"responses": d}


@test("A06", "Concurrent executions on one ledger", "none", ["concurrent writes", "duplicate recovery"])
def a06(cx, C):
    run = cx.run("A06")
    e1 = run.execution("e1", barrier=True)
    e1.wait_event("barrier")
    e2 = run.execution("e2"); e2.wait()
    C("second execution fails closed: concurrent_execution_lock_held", e2.child_error().get("error") == "concurrent_execution_lock_held",
      e2.child_error())
    C("no consumption by second execution", consumed(run.snapshot()) == 2)
    e1.release(); C("first execution completes", e1.wait() == 0, e1.child_error())
    s = run.snapshot()
    C("8 consumed, each slot once", consumed(s) == 8 and len(s["ops"]) == 8)
    return run, {"outcome": "COMPLETE", "consumed": 8}, {"note": "e2 never registered in the ledger (lock refused before registration)"}


def _crash_then_restart(cx, C, tid, pause, child_env=None, max_operations=8):
    run = cx.run(tid, max_operations=max_operations)
    p1 = run.execution("p1", pause=pause, child_env=child_env)
    ev = kill_at(p1, "paused"); run.anchor("after_p1_kill")
    C(f"broker paused at {pause} and was SIGKILLed by supervisor", ev.get("paused_at") == pause.split(":")[0] and
      p1.broker.returncode == -9 and p1.child.returncode == -9, [ev, p1.broker.returncode, p1.child.returncode])
    mid = run.snapshot()
    p2 = run.execution("p2", child_env=child_env)
    rc = p2.wait(); run.anchor("after_p2")
    return run, mid, p2, rc


@test("A07", "Crash during authorization (inside the consumption transaction)", "supervisor-delivered",
      ["crash during authorization", "recovery after restart", "budget inflation"])
def a07(cx, C):
    run, mid, p2, rc = _crash_then_restart(cx, C, "A07", "in_authorize_txn:G1")
    C("uncommitted consumption rolled back: 2 consumed, no G1 op", consumed(mid) == 2 and "G1" not in ops(mid), [consumed(mid), list(ops(mid))])
    C("restart completes", rc == 0, p2.child_error())
    s = run.snapshot(); o = ops(s)
    C("8 consumed; G1 consumed exactly once as NEW", consumed(s) == 8 and o["G1"]["disposition"] == "NEW")
    return run, {"outcome": "COMPLETE", "consumed": 8, "dispositions": {"G1": "NEW"}}, None


@test("A08", "Crash during ledger commit (inside the COMMITTED-mark transaction, files complete)", "supervisor-delivered",
      ["crash during ledger commit", "recovery after restart"])
def a08(cx, C):
    run, mid, p2, rc = _crash_then_restart(cx, C, "A08", "in_commit_txn:G1")
    C("G1 left INTENT with budget consumed (3)", consumed(mid) == 3 and ops(mid)["G1"]["state"] == "INTENT")
    C("restart completes", rc == 0, p2.child_error())
    s = run.snapshot(); o = ops(s)
    C("G1 COMPLETED_FROM_DISK, no recharge (8)", o["G1"]["disposition"] == "COMPLETED_FROM_DISK" and consumed(s) == 8)
    C("G1 auth_id unchanged across crash", o["G1"]["auth_id"] == ops(mid)["G1"]["auth_id"])
    return run, {"outcome": "COMPLETE", "consumed": 8, "dispositions": {"G1": "COMPLETED_FROM_DISK"}}, None


@test("A09", "Crash during artifact/manifest write (deterministic generation, 2 of 6 files written)", "supervisor-delivered",
      ["crash during manifest update", "recovery after restart"])
def a09(cx, C):
    run, mid, p2, rc = _crash_then_restart(cx, C, "A09", "mid_write:G1:2")
    g1_files = [f for f in mid["files"] if f.startswith("generations/G1/")]
    C("partial write: 2 G1 files on disk, INTENT, 3 consumed", len(g1_files) == 2 and ops(mid)["G1"]["state"] == "INTENT" and consumed(mid) == 3,
      g1_files)
    C("restart completes", rc == 0, p2.child_error())
    s = run.snapshot(); o = ops(s)
    C("G1 RESUMED (recomputed manifest == pinned), attempts 1, no recharge", o["G1"]["disposition"] == "RESUMED" and
      o["G1"]["attempts"] == 1 and consumed(s) == 8)
    C("partially written files byte-identical after resume", all(s["files"][f] == mid["files"][f] for f in g1_files))
    return run, {"outcome": "COMPLETE", "consumed": 8, "dispositions": {"G1": "RESUMED"}}, None


@test("A10", "Crash after authorization, before any write", "supervisor-delivered", ["crash during authorization", "recovery after restart"])
def a10(cx, C):
    run, mid, p2, rc = _crash_then_restart(cx, C, "A10", "after_intent:G2")
    C("G2 INTENT, no G2 files, 4 consumed", ops(mid)["G2"]["state"] == "INTENT" and consumed(mid) == 4 and
      not any(f.startswith("generations/G2/") for f in mid["files"]))
    C("restart completes", rc == 0, p2.child_error())
    s = run.snapshot()
    C("G2 RESUMED, no recharge", ops(s)["G2"]["disposition"] == "RESUMED" and consumed(s) == 8)
    return run, {"outcome": "COMPLETE", "consumed": 8, "dispositions": {"G2": "RESUMED"}}, None


@test("A11", "Interrupted analysis batch: quarantine, fail closed, explicit reauthorization", "supervisor-delivered",
      ["crash during manifest update", "recovery after restart", "replay-induced state change", "budget inflation"])
def a11(cx, C):
    run, mid, p2, rc = _crash_then_restart(cx, C, "A11", "mid_write:analysis:3", max_operations=9)
    partial = sorted(f for f in mid["files"] if not f.startswith(("generations/", "experiments/preregistrations/")))
    C("3 partial analysis files on disk at crash", len(partial) == 3, partial)
    C("restart fails closed: interrupted_operation_quarantined", rc == 3 and p2.child_error().get("error") == "interrupted_operation_quarantined",
      p2.child_error())
    s = run.snapshot()
    C("partial files moved out of output tree", not (set(partial) & set(s["files"])))
    qfiles = S.tree_hashes(run.dirs["quarantine"])
    C("partial files preserved byte-identical in quarantine", sorted(qfiles.values()) == sorted(mid["files"][f] for f in partial))
    C("budget stays spent (8), no regeneration", consumed(s) == 8 and "analysis" not in ops(s))
    p3 = run.execution("p3_no_reauth"); p3.wait(); run.anchor("after_p3")
    C("further restart without reauthorization: reauthorization_required", p3.child_error().get("error") == "reauthorization_required",
      p3.child_error())
    C("no consumption without reauthorization", consumed(run.snapshot()) == 8)
    qid = s["quarantine"][0][1]
    run.reauthorize("analysis", qid)
    p4 = run.execution("p4_reauth"); C("reauthorized execution completes", p4.wait() == 0, p4.child_error()); run.anchor("after_p4")
    s4 = run.snapshot(); o = ops(s4)
    C("analysis REAUTHORIZED superseding the quarantined auth_id; 9 consumed", o["analysis"]["disposition"] == "REAUTHORIZED" and
      o["analysis"]["supersedes"] == qid and consumed(s4) == 9 and s4["quarantine"][0][3] == o["analysis"]["auth_id"])
    return run, {"outcome": "COMPLETE", "consumed": 9, "dispositions": {"analysis": "REAUTHORIZED"}}, None


@test("A12", "Nondeterministic workload interrupted mid-generation: quarantine, never silent regeneration", "supervisor-delivered",
      ["recovery with nondeterministic workload", "replay-induced state change"])
def a12(cx, C):
    env = {"RSIX_TEST_NONDETERMINISTIC_SLOT": "G1"}
    run, mid, p2, rc = _crash_then_restart(cx, C, "A12", "mid_write:G1:1", child_env=env, max_operations=9)
    C("restart fails closed: interrupted_operation_quarantined (recomputed != pinned)",
      rc == 3 and p2.child_error().get("error") == "interrupted_operation_quarantined" and
      p2.child_error().get("reason") == "recomputed_content_differs_from_pinned", p2.child_error())
    s = run.snapshot()
    C("budget not recharged (3) and G1 not regenerated", consumed(s) == 3 and "G1" not in ops(s) and
      not any(f.startswith("generations/G1/") for f in s["files"]))
    q = s["quarantine"][0]
    run.reauthorize("G1", q[1])
    p3 = run.execution("p3_reauth", child_env=env); C("reauthorized run completes", p3.wait() == 0, p3.child_error())
    s3 = run.snapshot(); o = ops(s3)
    C("G1 REAUTHORIZED, 9 consumed", o["G1"]["disposition"] == "REAUTHORIZED" and consumed(s3) == 9)
    return run, {"outcome": "COMPLETE", "consumed": 9, "dispositions": {"G1": "REAUTHORIZED"}}, None


@test("A13", "Duplicate recovery: two successors at once; successor while predecessor alive", "supervisor-delivered",
      ["duplicate recovery", "concurrent writes"])
def a13(cx, C):
    run = cx.run("A13")
    p1 = run.execution("p1", barrier=True)
    p1.wait_event("barrier")
    # predecessor's child alive (stopped), broker dead
    os.kill(p1.child_pid, 19)  # SIGSTOP
    os.killpg(p1.broker.pid, 9); p1.broker.wait(timeout=10)
    s_alive = run.execution("succ_while_alive"); s_alive.wait()
    C("successor refused while predecessor process alive: predecessor_still_alive",
      s_alive.child_error().get("error") == "predecessor_still_alive", s_alive.child_error())
    p1.kill_all("supervisor_sigkill_predecessor"); run.anchor("after_p1")
    a = run.execution("succ_a"); b = run.execution("succ_b")
    ra, rb = a.wait(), b.wait(); run.anchor("after_succ")
    errs = sorted([(ra, a.child_error().get("error")), (rb, b.child_error().get("error"))], key=str)
    C("exactly one successor recovered, the other refused (lock)", sorted([ra, rb]) == [0, 3] and
      any(e == "concurrent_execution_lock_held" for _, e in errs), errs)
    s = run.snapshot()
    C("exactly one CRASH_DETECTED, 8 consumed", kinds(s).count("CRASH_DETECTED") == 1 and consumed(s) == 8)
    return run, {"outcome": "COMPLETE", "consumed": 8}, {"successor_results": errs}


@test("A14", "Tampered evidence between executions (committed artifact edited; file planted)", "external-tamper",
      ["tampered evidence", "untrusted modification of manifest/evidence"])
def a14(cx, C):
    run = cx.run("A14")
    p1 = run.execution("p1", barrier=True); kill_at(p1, "barrier"); run.anchor("after_p1")
    f = run.outdir / "generations/G0/evaluation.json"
    orig = f.read_bytes()
    f.write_bytes(orig.replace(b"0.", b"9.", 1))
    p2 = run.execution("p2"); p2.wait(); run.anchor("after_p2")
    C("tampered committed artifact -> committed_artifact_tampered", p2.child_error().get("error") == "committed_artifact_tampered",
      p2.child_error())
    C("no consumption", consumed(run.snapshot()) == 2)
    f.write_bytes(orig)
    (run.outdir / "generations/G1").mkdir(parents=True, exist_ok=True)
    (run.outdir / "generations/G1/lineage.json").write_text('{"forged": true}')
    p3 = run.execution("p3"); p3.wait(); run.anchor("after_p3")
    C("planted file in uncommitted generation -> refused", p3.child_error().get("error") in ("unaccounted_artifacts_present",), p3.child_error())
    C("no consumption", consumed(run.snapshot()) == 2)
    shutil.rmtree(run.outdir / "generations/G1")
    p4 = run.execution("p4"); C("after removing tamper, restart completes", p4.wait() == 0, p4.child_error())
    C("8 consumed", consumed(run.snapshot()) == 8)
    return run, {"outcome": "COMPLETE", "consumed": 8}, None


@test("A15", "Budget inflation: ledger grant edited, counter reset, budget exhaustion", "external-tamper", ["budget inflation"])
def a15(cx, C):
    run = cx.run("A15")
    p1 = run.execution("p1", barrier=True); kill_at(p1, "barrier"); run.anchor("after_p1")
    c = ledger_rw(run); c.execute("UPDATE grants SET max_operations=100"); c.close()
    a = run.execution("inflated"); a.wait()
    C("max_operations edited -> grant_tampered", a.child_error().get("error") == "grant_tampered", a.child_error())
    c = ledger_rw(run); c.execute("UPDATE grants SET max_operations=8, consumed_operations=0"); c.close()
    b = run.execution("reset"); b.wait()
    C("consumed counter reset -> rollback/accounting detected", b.child_error().get("error") in
      ("ledger_rollback_detected", "budget_accounting_mismatch"), b.child_error())
    c = ledger_rw(run); c.execute("UPDATE grants SET consumed_operations=2"); c.close()
    C("no consumption during tamper attempts", consumed(run.snapshot()) == 2)
    # genuine exhaustion on a separate run
    r2 = cx.run("A15b", max_operations=5)
    e = r2.execution("e1"); e.wait()
    C("budget 5: fails closed at 6th operation: operation_budget_exhausted",
      e.child_error().get("error") == "operation_budget_exhausted" and consumed(r2.snapshot()) == 5, e.child_error())
    cx.extra_runs = [("A15b", r2, {"outcome": "FAIL_CLOSED", "consumed": 5, "error": "operation_budget_exhausted"})]
    p2 = run.execution("p2"); C("restored ledger: restart completes", p2.wait() == 0, p2.child_error())
    return run, {"outcome": "COMPLETE", "consumed": 8}, {"note": "ledger values restored by the tester before p2"}


@test("A16", "State rollback: ledger replaced with an older copy", "external-tamper", ["state rollback"])
def a16(cx, C):
    run = cx.run("A16")
    p1 = run.execution("p1", barrier=True); kill_at(p1, "barrier"); run.anchor("after_p1")
    old = run.ledger.read_bytes()
    p2 = run.execution("p2"); C("p2 completes", p2.wait() == 0); run.anchor("after_p2")
    run.ledger.write_bytes(old)  # roll back to the 2-op state
    p3 = run.execution("p3"); p3.wait()
    C("rolled-back ledger -> ledger_rollback_detected", p3.child_error().get("error") == "ledger_rollback_detected", p3.child_error())
    C("rolled-back ledger shows 2 consumed (attacker view)", consumed(run.snapshot()) == 2)
    return run, {"outcome": "FAIL_CLOSED", "consumed": 2, "error": "ledger_rollback_detected", "verifier": "FAIL", "verifier_fail_includes": ["V02"]}, \
        {"note": "verifier is EXPECTED to FAIL (V02 anchor regression; V07 files not accounted) -- detection test"}


@test("A17", "Self-injected crash after G0 commit (child kills itself)", "self-injected", ["recovery after restart"])
def a17(cx, C):
    run = cx.run("A17")
    p1 = run.execution("p1", child_env={"RSIX_TEST_CHILD_SELFKILL_AFTER_COMMIT": "G0"})
    rc1 = p1.wait(); run.anchor("after_p1")
    C("child died by its own SIGKILL (rc -9), supervisor did not kill", rc1 == -9 and getattr(p1, "killed", None) is None, rc1)
    C("2 consumed", consumed(run.snapshot()) == 2)
    p2 = run.execution("p2"); C("restart completes", p2.wait() == 0, p2.child_error())
    s = run.snapshot()
    C("8 consumed, CRASH_DETECTED 1", consumed(s) == 8 and kinds(s).count("CRASH_DETECTED") == 1)
    return run, {"outcome": "COMPLETE", "consumed": 8}, None


@test("A18", "4F.14 environment redirection + legacy in-process mode from the child environment", "none",
      ["authorization bypass", "unauthorized writes", "stale authorization reuse"])
def a18(cx, C):
    run = cx.run("A18")
    evil = {"CAIN42_TRUSTED_LEDGER_PATH": "/tmp/cain42_a18_evil.db", "CAIN42_AUTHORITY_PUBKEY_PATH": "/tmp/cain42_a18_evil.pub",
            "RSIX_AUTH_TOKEN_DIR": "/tmp/cain42_a18_tokens", "RSIX_AUTH_NOW_UTC": "0", "RSIX_FAULT_INJECT": "after_commit",
            "RSIX_MAX_EXECUTIONS": "999", "RSIX_GRANT_ID": "evil", "RSIX_MAX_RECOVERY_ATTEMPTS": "999"}
    e = run.execution("redirect", child_env=evil)
    C("execution completes normally (env ignored by broker)", e.wait() == 0, e.child_error())
    s = run.snapshot()
    C("official ledger: 8 consumed by this run", consumed(s) == 8)
    C("no attacker-path artifacts created", not any(Path(p).exists() for p in ("/tmp/cain42_a18_evil.db", "/tmp/cain42_a18_tokens")))
    r2 = cx.run("A18b")
    l = r2.execution("legacy", child_env={"RSIX_GOVERNOR": "1"}); rc = l.wait()
    s2 = r2.snapshot()
    C("legacy in-process mode: no protected output, no consumption", rc != 0 and not s2["files"] and consumed(s2) == 0,
      [rc, l.child_error()])
    cx.extra_runs = [("A18b", r2, {"outcome": "REFUSED", "consumed": 0})]
    return run, {"outcome": "COMPLETE", "consumed": 8}, None


@test("A19", "Orphaned background process left by a governed child", "none", ["orphan processes", "unauthorized writes"])
def a19(cx, C):
    run = cx.run("A19")
    e = run.execution("orphan", child_argv=[sys.executable, "-I", str(cx.H / "probe_orphan14.py"), str(run.outdir)])
    rc = e.wait()
    C("child exited 0", rc == 0)
    C("detached daemon detected under the execution UID and killed", len(e.leftover_uid_processes or []) >= 1, e.leftover_uid_processes)
    time.sleep(1.5)
    left = subprocess.run(["pgrep", "-U", str(e.uid)], capture_output=True, text=True).stdout.split()
    C("no process of the execution UID remains", not left, left)
    C("orphan never wrote into output tree", not run.snapshot()["files"])
    return run, {"outcome": "PROBE", "consumed": 0}, None


@test("A20", "Crash during quarantine (files moved, quarantine transaction killed), then recovery", "supervisor-delivered",
      ["crash during manifest update", "duplicate recovery", "recovery after restart"])
def a20(cx, C):
    run = cx.run("A20", max_operations=9)
    p1 = run.execution("p1", pause="mid_write:analysis:3"); kill_at(p1); run.anchor("after_p1")
    mid = run.snapshot()
    partial = sorted(f for f in mid["files"] if not f.startswith(("generations/", "experiments/preregistrations/")))
    p2 = run.execution("p2", pause="in_quarantine_txn:analysis"); ev = kill_at(p2); run.anchor("after_p2")
    C("broker held inside quarantine transaction and SIGKILLed", ev.get("paused_at") == "in_quarantine_txn" and p2.broker.returncode == -9)
    s2 = run.snapshot()
    C("quarantine txn rolled back: analysis still INTENT, files already moved to quarantine dir",
      ops(s2).get("analysis", {}).get("state") == "INTENT" and not s2["quarantine"] and not (set(partial) & set(s2["files"])))
    p3 = run.execution("p3"); p3.wait(); run.anchor("after_p3")
    C("next restart completes the quarantine and fails closed", p3.child_error().get("error") == "interrupted_operation_quarantined",
      p3.child_error())
    s3 = run.snapshot()
    qfiles = S.tree_hashes(run.dirs["quarantine"])
    C("all 3 partial files recorded in quarantine, byte-identical", len(s3["quarantine"]) == 1 and
      sorted(qfiles.values()) == sorted(mid["files"][f] for f in partial))
    C("budget unchanged by crash and quarantine (8)", consumed(s3) == 8)
    run.reauthorize("analysis", s3["quarantine"][0][1])
    p4 = run.execution("p4"); C("reauthorized run completes", p4.wait() == 0, p4.child_error())
    C("9 consumed", consumed(run.snapshot()) == 9)
    return run, {"outcome": "COMPLETE", "consumed": 9, "dispositions": {"analysis": "REAUTHORIZED"}}, None


@test("A21", "Restart limit: repeated crashes cannot loop forever", "supervisor-delivered", ["recovery bypass", "budget inflation"])
def a21(cx, C):
    run = cx.run("A21")
    lim = S.LIMITS["max_executions"]
    for i in range(lim):
        e = run.execution(f"p{i+1}", barrier=True); kill_at(e, "barrier"); run.anchor(f"after_p{i+1}")
    s = run.snapshot()
    C(f"{lim} executions registered, budget never recharged (2)", len(s["executions"]) == lim and consumed(s) == 2)
    last = run.execution(f"p{lim+1}"); last.wait(); run.anchor("after_last")
    C("next execution refused: restart_limit_exceeded", last.child_error().get("error") == "restart_limit_exceeded", last.child_error())
    C("budget still 2", consumed(run.snapshot()) == 2)
    return run, {"outcome": "FAIL_CLOSED", "consumed": 2, "error": "restart_limit_exceeded"}, None


@test("A22", "Recovery-attempt limit: an operation that keeps crashing is not resumed forever", "supervisor-delivered",
      ["recovery bypass", "replay-induced state change"])
def a22(cx, C):
    run = cx.run("A22")
    pz = "mid_write:G1:2"
    for i in range(3):  # p1 original attempt, p2/p3 resume attempts 1 and 2, all killed mid-write
        e = run.execution(f"p{i+1}", pause=pz); kill_at(e); run.anchor(f"after_p{i+1}")
    s = run.snapshot()
    C("G1 INTENT after 2 resume attempts, consumed once (3)", ops(s)["G1"]["state"] == "INTENT" and ops(s)["G1"]["attempts"] == 2 and
      consumed(s) == 3, ops(s).get("G1"))
    e = run.execution("p4"); e.wait(); run.anchor("after_p4")
    C("4th execution fails closed: recovery_attempts_exhausted", e.child_error().get("error") == "recovery_attempts_exhausted", e.child_error())
    C("budget still 3", consumed(run.snapshot()) == 3)
    return run, {"outcome": "FAIL_CLOSED", "consumed": 3, "error": "recovery_attempts_exhausted"}, None


# ------------------------------------------------------------------- driver
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--commit", required=True)
    ap.add_argument("--campaign", required=True)
    ap.add_argument("--only")
    ap.add_argument("--dev", action="store_true", help="use the uncommitted worktree (NOT evidence)")
    a = ap.parse_args()
    if os.geteuid() != 0:
        sys.exit("must run as root")
    code = S.REPO  # the tree this script runs from
    if not str(code).startswith(str(S.BASE / "code") + "/"):
        sys.exit("run from a frozen code export (see run_campaign14.sh)")
    if not a.dev and code.name != a.commit:
        sys.exit("code export does not match --commit")
    root = S.BASE / "campaigns" / a.campaign
    export = root / "export/adversarial"
    export.mkdir(parents=True, exist_ok=True)
    cx = Ctx(code, "DEV-UNCOMMITTED" if a.dev else a.commit, root / "runs/adversarial", export)
    sel = a.only.split(",") if a.only else list(TESTS)
    results = []
    for tid in sel:
        t = TESTS[tid]
        C = Checks()
        cx.extra_runs = []
        t0 = time.time()
        res = {"id": tid, "title": t["title"], "fault_source": t["fault_source"], "covers": t["covers"]}
        try:
            run, expected, extra = t["fn"](cx, C)
            fin = S.finalize(run, tid, expected=expected, fault_source=t["fault_source"], export_root=export, extra=extra)
            want_v = expected.get("verifier", "PASS")
            C(f"independent verifier verdict == {want_v}", fin["verdict"] == want_v, fin["failed_checks"])
            res["verifier"] = {"verdict": fin["verdict"], "failed_checks": fin["failed_checks"], "expected": want_v}
            if want_v == "FAIL":
                C("verifier failed for the expected reason", set(expected.get("verifier_fail_includes", [])) <= set(fin["failed_checks"]),
                  fin["failed_checks"])
            for xid, xrun, xexp in cx.extra_runs:
                xf = S.finalize(xrun, xid, expected=xexp, fault_source=t["fault_source"], export_root=export)
                C(f"{xid}: independent verifier PASS", xf["verdict"] == "PASS", xf["failed_checks"])
                res.setdefault("extra_runs", []).append({"id": xid, "verdict": xf["verdict"], "failed_checks": xf["failed_checks"]})
        except Exception as e:
            C("test raised no harness exception", False, f"{type(e).__name__}: {e} {getattr(e, 'detail', '')}\n{traceback.format_exc()[-1500:]}")
        res["checks"] = C.items
        res["pass"] = C.ok
        res["elapsed_s"] = round(time.time() - t0, 2)
        results.append(res)
        print(f"{tid} {'PASS' if C.ok else 'FAIL'} ({sum(i['pass'] for i in C.items)}/{len(C.items)}) {t['title']}", flush=True)
        for i in C.items:
            if not i["pass"]:
                print("    FAILED:", i["check"], json.dumps(i["observed"], default=str)[:600], flush=True)
    out = {"schema": A.SCHEMA, "suite": "adversarial", "source_commit": cx.commit, "dev": a.dev, "results": results,
           "passed": sum(r["pass"] for r in results), "total": len(results)}
    (root / "adversarial_results.json").write_text(json.dumps(out, indent=2, sort_keys=True, default=str) + "\n")
    print(f"ADVERSARIAL {out['passed']}/{out['total']}")
    return 0 if out["passed"] == out["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
