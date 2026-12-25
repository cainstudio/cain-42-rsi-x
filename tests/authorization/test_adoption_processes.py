"""Separate operating-system processes on one ledger file: races, SIGKILL at named points, restart, recovery."""
import copy
import pytest
from tests import lifecycle as lc
from improver.governance import authorization as gov
from verification.ledger_verifier import verify


def commit(digest, auth):
    return {"digest": digest, "auth": auth}


def adopted(ledger):
    """(incumbent version, number of committed adoptions); the export must also pass the offline verifier."""
    report = verify(ledger.export())
    assert report["ok"], report["errors"]
    return ledger.incumbent("MECHANISM")["version"], report["adoptions"].get("COMMITTED", 0)


def oks(results):
    return sum("ok" in r for r in results)


@pytest.mark.parametrize("round_", range(5))
def test_same_approval_and_receipt_many_processes(tmp_path, matrix, round_):
    ledger, digest, auth = lc.pending(tmp_path / "l.db")
    out = lc.race(tmp_path / "b", *[("commit", ledger.path, commit(digest, auth))] * 4)
    assert oks(out) == 1 and adopted(ledger) == (1, 1)
    assert all(r.get("ok") or r["refused"] == "adoption_not_pending:COMMITTED" for r in out)
    if not round_:
        matrix("P1/P4", "4 processes commit the same verified receipt with the same approval", "1 commit, others refused", out)


def test_same_candidate_two_proposals(tmp_path, matrix):
    ledger = lc.ledger_at(tmp_path / "l.db")
    calls = []
    for _ in range(2):  # same candidate, own receipts, own approval
        prop = lc.proposal(ledger)
        digest = ledger.propose_adoption(prop, commit=lc.COMMIT)
        calls.append(("commit", ledger.path, commit(digest, lc.approve(ledger, digest, prop))))
    out = lc.race(tmp_path / "b", *calls)
    assert oks(out) == 1 and {"refused": "stale_parent"} in out and adopted(ledger) == (1, 1)
    matrix("P2", "2 processes adopt the same candidate through 2 approved proposals", "1 commit, other stale_parent", out)


def test_competing_proposals_first_commit_wins(tmp_path, matrix):
    ledger = lc.ledger_at(tmp_path / "l.db")
    old, calls, digests = None, [], []
    for name in "ab":
        prop = lc.proposal(ledger, {**lc.CANDIDATE, "id": name})
        digests.append(ledger.propose_adoption(prop, commit=lc.COMMIT))
        calls.append(("commit", ledger.path, commit(digests[-1], lc.approve(ledger, digests[-1], prop))))
    out = lc.race(tmp_path / "b", *calls)
    states = [ledger.adoption(d)["state"] for d in digests]
    assert oks(out) == 1 and sorted(states) == ["COMMITTED", "REJECTED"] and adopted(ledger) == (1, 1)
    winner = "ab"[states.index("COMMITTED")]
    assert ledger.incumbent("MECHANISM")["config"]["id"] == winner
    matrix("P3", "2 processes commit different proposals for the same generation", "first commit wins, other REJECTED:stale_parent",
           {"results": out, "states": states}, "which one is first depends on the operating system")


def test_commit_while_recovery_runs(tmp_path, matrix):
    ledger, digest, auth = lc.pending(tmp_path / "l.db")
    assert lc.result(lc.spawn("commit", ledger.path, kill_at="adoption_half_written", **commit(digest, auth))) == {"killed": True}
    assert ledger.adoption(digest)["state"] == "PENDING" and ledger.incumbent("MECHANISM")["version"] == 0
    out = lc.race(tmp_path / "b", *[("commit", ledger.path, commit(digest, auth))] * 2, *[("recover", ledger.path, {})] * 2)
    assert oks(out[:2]) == 1 and oks(out[2:]) == 2 and adopted(ledger) == (1, 1)
    matrix("P5/C10", "after a killed commit: 2 retries and 2 recoveries at the same time", "1 commit", out[:2])


def test_retries_after_commit(tmp_path, matrix):
    ledger, digest, auth = lc.pending(tmp_path / "l.db")
    ledger.commit_adoption(digest, auth, repo=lc.REPO, commit=lc.COMMIT)
    out = lc.race(tmp_path / "b", *[("commit", ledger.path, commit(digest, auth))] * 3)
    assert out == [{"refused": "adoption_not_pending:COMMITTED"}] * 3 and adopted(ledger) == (1, 1)
    matrix("P6", "3 processes retry a committed adoption", "all refused, state unchanged", out)


def test_receipt_replay_from_other_processes(tmp_path, matrix):
    ledger = lc.ledger_at(tmp_path / "l.db")
    r = lc.receipt(lc.CANDIDATE, 0.9)
    out = lc.race(tmp_path / "b", *[("record", ledger.path, {"receipt": r})] * 3)
    assert oks(out) == 1 and out.count({"refused": "duplicate_receipt"}) == 2
    matrix("P7", "3 processes record the same receipt", "stored once", out)


def test_substitution_during_competition(tmp_path, matrix):
    ledger, digest, auth = lc.pending(tmp_path / "l.db")
    other = lc.proposal(ledger, {**lc.CANDIDATE, "id": "evil"})
    other_digest = ledger.propose_adoption(other, commit=lc.COMMIT)
    changed = copy.deepcopy(auth); changed["scope"]["candidate_id"] = "evil"
    out = lc.race(tmp_path / "b", ("commit", ledger.path, commit(digest, auth)),
                  ("commit", ledger.path, commit(other_digest, auth)), ("commit", ledger.path, commit(digest, changed)))
    assert "ok" in out[0] and "refused" in out[1] and "refused" in out[2]
    assert ledger.incumbent("MECHANISM")["config"]["id"] == "candidate" and adopted(ledger) == (1, 1)
    matrix("P8", "honest commit against an approval used for another candidate and an edited approval", "only the honest one commits", out)


def test_two_processes_one_execution_approval(tmp_path, matrix):
    ledger = lc.ledger_at(tmp_path / "l.db")
    auth = ledger.register(gov.issue_authorization(issued_by="t", action=gov.EXECUTE, **lc.execution_scope()))
    work = tmp_path / "work"
    out = lc.race(tmp_path / "b", *[("execute", ledger.path, {"auth": auth, "execution_id": f"e{i}", "work": str(work)}) for i in range(4)])
    assert oks(out) == 1 and work.read_text() == "ran\n"
    matrix("P9", "4 processes start work on one execution approval", "work done once", out)


# --- crashes: point, does the work happen, state after restart, what a restarted caller may do ---
EXECUTION = [
    ("C1a", "before:start", False, "ISSUED", None, "not executed; the approval still works"),
    ("C1b", "after:start", False, "CONSUMED", "UNKNOWN", "approval used, outcome unknown"),
    ("C2/C3", "work_done", True, "CONSUMED", "UNKNOWN", "work done, no receipt, outcome unknown"),
    ("C3b", "before:finish", True, "CONSUMED", "UNKNOWN", "receipt not stored, outcome unknown"),
    ("C4", "after:finish", True, "CONSUMED", "COMPLETED", "receipt stored, not yet verified"),
]


@pytest.mark.parametrize("identifier,point,worked,approval,state,meaning", EXECUTION)
def test_killed_during_execution(tmp_path, matrix, identifier, point, worked, approval, state, meaning):
    ledger = lc.ledger_at(tmp_path / "l.db")
    auth = ledger.register(gov.issue_authorization(issued_by="t", action=gov.EXECUTE, **lc.execution_scope()))
    work, call = tmp_path / "work", {"auth": auth, "work": str(tmp_path / "work")}
    assert lc.result(lc.spawn("execute", ledger.path, kill_at=point, execution_id="e1", **call)) == {"killed": True}
    assert work.exists() == worked
    recovery = lc.result(lc.spawn("recover", ledger.path))["ok"]
    rows = {r["execution_id"]: r["state"] for r in ledger.export()["executions"]}
    assert ledger.get(auth["authorization_id"])["status"] == approval and rows.get("e1") == state
    assert recovery["unknown_executions"] == (["e1"] if state == "UNKNOWN" else [])
    assert len(recovery["unverified_receipts"]) == (state == "COMPLETED")
    again = lc.result(lc.spawn("execute", ledger.path, execution_id="e2", **call))
    assert ("ok" in again) == (approval == "ISSUED")  # never repeated on a used approval
    assert verify(ledger.export())["ok"]
    matrix(identifier, f"SIGKILL at {point}", meaning, {"approval": approval, "execution": state, "retry": again},
           "the ledger cannot tell whether unknown work had an effect" if state == "UNKNOWN" else "")


ADOPTION = [
    ("C4b", "verify", "before:verify", "RECORDED", None, 0),
    ("C5", "verify", "after:verify", "VERIFIED", None, 0),
    ("C5b", "propose", "after:propose", "VERIFIED", "PENDING", 0),
    ("C6a", "approve", "before:register", "VERIFIED", "PENDING", 0),
    ("C6", "approve", "after:register", "VERIFIED", "PENDING", 0),
    ("C7", "commit", "adoption_half_written", "VERIFIED", "PENDING", 0),
    ("C7b", "commit", "before:adopt", "VERIFIED", "PENDING", 0),
    ("C8", "commit", "after:adopt", "VERIFIED", "COMMITTED", 1),
]


@pytest.mark.parametrize("identifier,step,point,receipt_state,adoption_state,version", ADOPTION)
def test_killed_during_adoption(tmp_path, matrix, identifier, step, point, receipt_state, adoption_state, version):
    ledger = lc.ledger_at(tmp_path / "l.db")
    auth = ledger.register(gov.issue_authorization(issued_by="t", action=gov.EXECUTE, **lc.execution_scope()))
    lc.result(lc.spawn("execute", ledger.path, auth=auth, execution_id="e1", work=str(tmp_path / "w")))
    r = ledger.export()["receipts"][0]["receipt_hash"]
    prop = lc.proposal(ledger, lc.PROGRAM, new=ledger.receipt(r)["receipt"])
    digest = gov._sha256(prop)
    approval = lc.approve(ledger, digest, prop, register=False)
    steps = [("verify", {"receipt": r}), ("propose", {"proposal": prop}), ("approve", {"auth": approval}), ("commit", commit(digest, approval))]
    names = [s[0] for s in steps]
    for name, arguments in steps[:names.index(step)]:
        assert "ok" in lc.result(lc.spawn(name, ledger.path, **arguments))
    assert lc.result(lc.spawn(step, ledger.path, kill_at=point, **dict(steps)[step])) == {"killed": True}
    recovery = lc.result(lc.spawn("recover", ledger.path))["ok"]
    row = ledger.adoption(digest)
    assert ledger.receipt(r)["status"] == receipt_state and (row and row["state"]) == adoption_state
    assert adopted(ledger) == (version, version)
    if adoption_state == "PENDING":
        assert recovery["pending_adoptions"] == {digest: approval["authorization_id"] if step == "commit" or point == "after:register" else None}
    # a restarted caller finishes from the stored state; the adoption still happens exactly once
    resumed = [lc.result(lc.spawn(name, ledger.path, **arguments)) for name, arguments in steps]
    assert adopted(ledger) == (1, 1) and ("ok" in resumed[-1]) == (version == 0)
    matrix(identifier, f"SIGKILL at {point}", "restart sees the stored state and ends with one adoption",
           {"receipt": receipt_state, "adoption": adoption_state, "version": version, "resumed": resumed[-1]})


def test_killed_during_recovery(tmp_path, matrix):
    ledger = lc.ledger_at(tmp_path / "l.db")
    auth = ledger.register(gov.issue_authorization(issued_by="t", action=gov.EXECUTE, **lc.execution_scope()))
    lc.result(lc.spawn("execute", ledger.path, kill_at="work_done", auth=auth, execution_id="e1", work=str(tmp_path / "w")))
    assert lc.result(lc.spawn("recover", ledger.path, kill_at="recovery_half_written")) == {"killed": True}
    assert ledger.unfinished()["started_executions"] == ["e1"]
    out = lc.race(tmp_path / "b", *[("recover", ledger.path, {})] * 3)
    assert sorted(len(r["ok"]["unknown_executions"]) for r in out) == [0, 0, 1] and verify(ledger.export())["ok"]
    matrix("C9", "SIGKILL during recovery, then 3 recoveries at once", "marked UNKNOWN once", out)


def test_recovery_leaves_live_work_alone(tmp_path):
    ledger = lc.ledger_at(tmp_path / "l.db")
    auth = ledger.register(gov.issue_authorization(issued_by="t", action=gov.EXECUTE, **lc.execution_scope()))
    ledger.begin_execution(auth, execution_id="live", **lc.execution_scope())  # this process is alive
    assert lc.result(lc.spawn("recover", ledger.path))["ok"]["started_executions"] == ["live"]
