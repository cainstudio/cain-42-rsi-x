"""Ends that are not clean: every one must leave a state that says so, and never a second run."""
import json, signal, subprocess, sys, time
from pathlib import Path
import pytest
from .conftest import ENV, ok, sh

KILL = '''import os, sys; sys.path.insert(0, ".")
from improver.governance import campaign_gate as G
die = lambda: os.kill(os.getpid(), 9)
point, ledger, token, head = sys.argv[1:]; old_event, old_start, old_finish, old_snapshot = G.Ledger._event, G.Ledger.start, G.Ledger.finish, G.snapshot
def event(conn, name, **b):
    if point == "in the transaction, after the token is used" and name == "START": die()
    old_event(conn, name, **b)
    if point == "in the transaction, before it is committed" and name == "START": die()
    if point == "while the end is written" and name == "FINISH": die()
G.Ledger._event = staticmethod(event)
def start(self, *a):
    if point == "before the token is used": die()
    out = old_start(self, *a)
    if point == "after the token is used, before the program": die()
    return out
G.Ledger.start = start
def finish(self, *a):
    if point == "after the program, before the end is written": die()
    out = old_finish(self, *a)
    if point == "after the end, before the receipt file": die()
    return out
G.Ledger.finish = finish
G.run(ledger, G.read(open(token, "rb").read()), head)
'''
POINTS = {"before the token is used": [], "in the transaction, after the token is used": [], "in the transaction, before it is committed": [], "after the token is used, before the program": ["UNKNOWN"], "after the program, before the end is written": ["UNKNOWN"], "while the end is written": ["UNKNOWN"], "after the end, before the receipt file": ["COMPLETED"]}


@pytest.mark.parametrize("point", POINTS)
def test_killed_at(w, attack, point):
    token = w.token(); r = sh(sys.executable, "-B", "-c", KILL, point, w.ledger, w.path(token), w.head()[1], cwd=w.repo); assert r.returncode == -signal.SIGKILL, r.stderr; before = [s for _, s in w.rows()]
    ok(w.cli(*w.head(), "recover")); states = [s for _, s in w.rows()]; assert states == POINTS[point], (before, states); ok(w.cli(*w.head(), "recover")); assert [s for _, s in w.rows()] == states                 # recovering twice changes nothing
    again = w.run(token); ran = len(list(w.ledger.glob("runs/*/repo/probe_result.txt")))
    if states: assert again.returncode == 3 and w.verify()[0] == (0 if states == ["COMPLETED"] else 2) and w.receipt()["execution_accounting"]["terminal_state"] == states[0]
    else: assert again.returncode == 0 and [s for _, s in w.rows()] == ["COMPLETED"]                                      # nothing had been used up
    assert ran <= 1; attack("persistence", f"launcher killed {point}", "token unused" if not states else f"token used, end {states[0]}, no second run", states or "unused, then ran once")


def test_twelve_kills_at_arbitrary_moments(w, attack):
    seen = []
    for i in range(12):
        token = w.token(name=f"probe-{i}x"); f = w.path(token); h = w.head(); p = subprocess.Popen(w.command(*h, "run", f), cwd=w.repo, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); time.sleep(.1 + i * .12); p.kill(); p.wait(); time.sleep(.2); ok(w.cli(*w.head(), "recover"))
        mine = [s for e, s in w.rows() if f"probe-{i}x" in e]; assert mine in ([], ["UNKNOWN"], ["COMPLETED"], ["INTERRUPTED"]), mine; again = w.run(token); assert again.returncode == (3 if mine else 0), again.stderr; seen.append(mine[0] if mine else "unused")
    attack("persistence", "launcher killed at 12 different moments", "unused, or used with a recorded end; never twice", seen)


@pytest.mark.parametrize("how,n,state,stopped", [("fail", 1, "FAILED", None), ("run", 11, "FAILED", None), ("swallow", 14, "FAILED", None), ("workers", 14, "FAILED", None), ("die", 1, "INTERRUPTED", None), ("hang", 1, "INTERRUPTED", "wall_time_reached")])
def test_how_a_program_can_end(w, attack, how, n, state, stopped):
    token = w.token(how, n, '{"verdict": "PASS", "rename_delta": 0.0}', compute_ceiling={"max_task_runs": 10, "max_wall_seconds": 6 if how == "hang" else 60}); r = w.run(token); assert r.returncode == 1, r.stderr; x = w.receipt(); e = x["execution_accounting"]
    assert (e["terminal_state"], e["stopped"], e["within_compute_ceiling"]) == (state, stopped, n <= 10) and e["task_runs"] == {"die": 0}.get(how, min(n, 10)) and x["outputs"]["verdict"] is None; assert w.verify()[0] == 0; assert w.run(token).returncode == 3; attack("persistence", f"program end: {how} {n} (limit 10)", state, e["terminal_state"])


def test_launcher_killed_while_workers_run(w, attack):
    token = w.token("hang", 1); p = subprocess.Popen(w.command(*w.head(), "run", w.path(token)), cwd=w.repo, env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(600):
        if (m := list(w.ledger.glob("runs/*/meter"))) and m[0].stat().st_size: break
        time.sleep(.05)
    children = [int(c) for c in Path(f"/proc/{p.pid}/task/{p.pid}/children").read_text().split()]; assert children; p.kill(); p.wait(); gone = lambda c: not Path(f"/proc/{c}").exists() or Path(f"/proc/{c}/stat").read_text().rpartition(")")[2].split()[0] in "ZX"
    for _ in range(100):
        if all(map(gone, children)): break
        time.sleep(.05)
    else: pytest.fail("the program outlived its launcher")
    ps = [subprocess.Popen(w.command(*w.head(), "recover"), cwd=w.repo, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for _ in range(6)]; [q.communicate() for q in ps]; assert [s for _, s in w.rows()] == ["UNKNOWN"] and w.sql("SELECT COUNT(*) FROM events WHERE body_json LIKE '%FINISH%'") == [(1,)]
    attack("persistence", "duplicate recovery: 6 at the same time", "one end recorded", "one end recorded"); code, out = w.verify(); assert code == 2 and out["result"] == "INDETERMINATE"; assert w.run(token).returncode == 3; attack("persistence", "interrupted execution", "end UNKNOWN, verifier INDETERMINATE, no second run", out["result"])


def test_witness_lost_after_the_token_was_used(w, attack):
    """The witness signs the state before the start and then disappears: the token is used, the program does not run."""
    s = w.tmp / "once.sh"; s.write_text(f"#!/bin/sh\nn=$(cat {w.tmp}/n 2>/dev/null || echo 0); echo $((n+1)) > {w.tmp}/n\n[ $n -lt 2 ] || exit 1\nexec {w.wit['RSIX_CAMPAIGN_WITNESS_COMMAND']}\n"); s.chmod(0o755)
    r = w.run(w.token(kind="exploratory", name="dev-9"), env={"RSIX_CAMPAIGN_WITNESS_COMMAND": str(s)}); assert r.returncode == 1, r.stderr; x = w.receipt(); assert x["execution_accounting"]["terminal_state"] == "INTERRUPTED" and x["execution_accounting"]["task_runs"] == 0 and not (w.place() / "repo/probe_result.txt").exists(); code, out = w.verify(); assert code == 2; attack("evidence", "witness disappears after the token was used", "nothing runs, INTERRUPTED, verifier INDETERMINATE", f"{x['execution_accounting']['stopped']}; {out['result']}")
