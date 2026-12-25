import copy
import multiprocessing
import os
import random
import subprocess
import sqlite3
import sys

import pytest

from improver.evaluation_engine import evaluator
from improver.evaluation_engine.security_profile import sha256_bytes, sha256_obj
from improver.governance.authorization import AuthorizationError, AuthorizationLedger, issue_authorization

REPO = "cainstudio/cain-42-rsi-x"
COMMIT = "a" * 40
POLICY = {"id": "test-policy", "version": 1}
CTX = multiprocessing.get_context("spawn")


@pytest.fixture(autouse=True)
def local_development(monkeypatch):
    monkeypatch.setenv("RSIX_AUTHORITY", "local-development")
    for key in ("RSIX_PRODUCTION_MODE", "RSIX_REQUIRED_ISOLATION", "RSIX_RECEIPT_SIGNING_KEY", "RSIX_REPO"):
        monkeypatch.delenv(key, raising=False)


def _issue(ledger, action, mechanism, digest, *, register=True):
    auth = issue_authorization(
        issued_by="fixture", action=action, candidate_id=mechanism["id"],
        candidate_code_sha256=sha256_bytes(mechanism["code"].encode()), task_spec_sha256=digest,
        policy_sha256=sha256_obj(POLICY), repo=REPO, commit=COMMIT, generation=1, parent_generation=0,
    )
    if register:
        ledger.register(auth)
    return auth


def _setup(path, candidate="candidate"):
    ledger = AuthorizationLedger(path)
    tasks = evaluator.make_task_suite("transaction-fixture", "hold", per_domain=1)
    seeds = [1]
    mechanism = {"kind": "program", "id": candidate, "code": "def choose_arm(n_arms,budget,pull,rng):\n return 0\n"}
    digest = sha256_obj(evaluator._task_spec_for_auth(tasks, seeds))
    auth = _issue(ledger, "EXECUTE_PROGRAM_CANDIDATE", mechanism, digest)
    return ledger, mechanism, tasks, seeds, auth


def _worker_fixture(mechanism, tasks, seed, timeout_s):
    rows = [evaluator._program_failure_row(t, mechanism, seed, "fixture") for t in tasks]
    for row in rows:
        row.pop("error")
    return {"rows": rows, "bwrap_used": True, "gate_failure": None,
            "security": {"uid": 65534, "gid": 65534, "seccomp": {"applied": True}}}


def _evaluate(ledger, mech, tasks, seeds, execution):
    return evaluator.evaluate_mechanism(
        mech, tasks, seeds, generation=1, parent_generation=0, policy=POLICY,
        evaluator_commit=COMMIT, authorization=execution, auth_ledger=ledger,
    )


def _proposal(path, monkeypatch, *, candidate="candidate", live=False):
    if not live:
        monkeypatch.setattr(evaluator, "_run_program_worker", _worker_fixture)
    ledger, mechanism, tasks, seeds, execution = _setup(path, candidate)
    result = _evaluate(ledger, mechanism, tasks, seeds, execution)
    assert not result["n_failures"], result["failure_reasons"]
    receipt = result["execution_receipt"]
    assert ledger.execution_state(execution["authorization_id"]) == "VERIFIED"
    proposal = {
        "schema": "rsix.adoption_proposal.v1", "run_id": "test-run", "generation": 1,
        "parent_generation": 0, "repo": REPO, "commit": COMMIT, "receipt_id": receipt["receipt_id"],
        "receipt_hash": receipt["receipt_hash"], "evaluation_scope_sha256": receipt["task"]["task_spec_sha256"],
        "mechanism": mechanism, "policy": POLICY,
        "configuration_sha256": sha256_obj({"mechanism": mechanism, "policy": POLICY}),
        "previous_configuration_sha256": "0" * 64,
    }
    return ledger, proposal, _approval(ledger, proposal)


def _approval(ledger, proposal, register=True):
    return _issue(ledger, "ADOPT_CANDIDATE", proposal["mechanism"], sha256_obj(proposal), register=register)


def _attempt(path, proposal, auth, barrier, result):
    ledger = AuthorizationLedger(path)
    barrier.wait(timeout=15)
    try:
        ledger.commit_adoption(auth, proposal)
    except AuthorizationError as exc:
        result.put(("rejected", str(exc)))
    else:
        result.put(("committed", proposal["receipt_id"]))


def _race(path, attempts):
    barrier = CTX.Barrier(len(attempts) + 1)
    result = CTX.Queue()
    processes = [CTX.Process(target=_attempt, args=(path, proposal, auth, barrier, result))
                 for proposal, auth in attempts]
    for process in processes:
        process.start()
    try:
        barrier.wait(timeout=15)
        outcomes = [result.get(timeout=15) for _ in processes]
        for process in processes:
            process.join(timeout=15)
            assert process.exitcode == 0
        return outcomes
    finally:
        for process in processes:
            if process.is_alive():
                process.kill()
                process.join()


@pytest.mark.parametrize("kind", ["same-approval", "new-approval", "new-receipt", "different-candidate"])
def test_adoption_race_and_retry(tmp_path, monkeypatch, kind):
    path = tmp_path / "ledger.db"
    ledger, first, auth = _proposal(path, monkeypatch)
    second, other_auth = first, auth
    if kind == "new-approval":
        other_auth = _approval(ledger, first)
    if kind in {"new-receipt", "different-candidate"}:
        _, second, other_auth = _proposal(path, monkeypatch, candidate="other" if kind == "different-candidate" else "candidate")
    attempts = [(first, auth), (second, other_auth)]
    outcomes = _race(path, attempts)
    assert sorted(status for status, _ in outcomes) == ["committed", "rejected"]
    committed = ledger.committed_adoption("test-run", 1)
    assert committed["receipt_id"] == next(detail for status, detail in outcomes if status == "committed")
    assert all(status == "rejected" for status, _ in _race(path, attempts))
    assert ledger.committed_adoption("test-run", 1) == committed


def _interrupt_adoption(path, proposal, auth, ready, after_commit):
    class PausingLedger(AuthorizationLedger):
        def _commit_verified_adoption(self, conn, authorization, value):
            super()._commit_verified_adoption(conn, authorization, value)
            if not after_commit:
                ready.wait(timeout=15)
                ready.wait(timeout=15)

    PausingLedger(path).commit_adoption(auth, proposal)
    ready.wait(timeout=15)
    ready.wait(timeout=15)


def _kill_at_barrier(target, args):
    ready = CTX.Barrier(2)
    process = CTX.Process(target=target, args=(*args, ready))
    process.start()
    try:
        ready.wait(timeout=15)
    finally:
        process.kill()
        process.join(timeout=15)
    assert process.exitcode < 0


@pytest.mark.parametrize("after_commit", [False, True])
def test_killed_adoption_recovers_without_double_commit(tmp_path, monkeypatch, after_commit):
    path = tmp_path / "ledger.db"
    _, proposal, auth = _proposal(path, monkeypatch)
    _kill_at_barrier(_pause_adoption, (path, proposal, auth, after_commit))
    restarted = AuthorizationLedger(path)
    if after_commit:
        assert restarted.committed_adoption("test-run", 1) == proposal
        assert restarted.get(auth["authorization_id"])["status"] == "CONSUMED"
        assert all(status == "rejected" for status, _ in _race(path, [(proposal, auth)] * 2))
    else:
        assert restarted.committed_adoption("test-run", 1) is None
        assert restarted.get(auth["authorization_id"])["status"] == "ISSUED"
        assert sorted(status for status, _ in _race(path, [(proposal, auth)] * 2)) == ["committed", "rejected"]


def _pause_adoption(path, proposal, auth, after_commit, ready):
    _interrupt_adoption(path, proposal, auth, ready, after_commit)


def _interrupt_execution(path, mech, tasks, seeds, auth, boundary, ready):
    def pause():
        ready.wait(timeout=15)
        ready.wait(timeout=15)

    def worker(*args, **kwargs):
        if boundary == "worker-entered":
            pause()
        return _worker_fixture(*args, **kwargs)

    class PausingLedger(AuthorizationLedger):
        def consume(self, *args, **kwargs):
            consumed = super().consume(*args, **kwargs)
            if boundary == "after-consume":
                pause()
            return consumed

        def _persist_execution_receipt(self, receipt):
            if boundary == "before-persist":
                pause()
            return super()._persist_execution_receipt(receipt)

        def verify_persisted_execution(self, receipt_id):
            if boundary == "before-verify":
                pause()
            super().verify_persisted_execution(receipt_id)
            if boundary == "after-verify":
                pause()

    evaluator._run_program_worker = worker
    _evaluate(PausingLedger(path), mech, tasks, seeds, auth)


@pytest.mark.parametrize("boundary", ["after-consume", "worker-entered", "before-persist", "before-verify", "after-verify"])
def test_interrupted_execution_is_not_replayed(tmp_path, monkeypatch, boundary):
    path = tmp_path / "ledger.db"
    _, mech, tasks, seeds, auth = _setup(path)
    _kill_at_barrier(_interrupt_execution, (path, mech, tasks, seeds, auth, boundary))
    restarted = AuthorizationLedger(path)
    expected = {"before-verify": "RECEIPT_PERSISTED", "after-verify": "VERIFIED"}.get(boundary, "OUTCOME_UNKNOWN")
    assert restarted.execution_state(auth["authorization_id"]) == expected
    assert restarted.committed_adoption("test-run", 1) is None
    monkeypatch.setattr(evaluator, "_run_program_worker", lambda *args, **kwargs: pytest.fail("worker replayed"))
    assert "not_issued:CONSUMED" in _evaluate(restarted, mech, tasks, seeds, auth)["failure_reasons"][0]
    if boundary == "before-verify":
        with sqlite3.connect(path) as conn:
            receipt_id = conn.execute("SELECT receipt_id FROM verified_executions").fetchone()[0]
        restarted.verify_persisted_execution(receipt_id)
        assert restarted.execution_state(auth["authorization_id"]) == "VERIFIED"


@pytest.mark.parametrize("field,value", [
    ("receipt_hash", "f" * 64), ("evaluation_scope_sha256", "f" * 64), ("parent_generation", 9),
    ("configuration_sha256", "f" * 64), ("mechanism", {"kind": "program", "id": "substituted", "code": "fixture"}),
])
def test_adoption_substitution_rolls_back(tmp_path, monkeypatch, field, value):
    ledger, proposal, _ = _proposal(tmp_path / "ledger.db", monkeypatch)
    modified = {**proposal, field: value}
    auth = _approval(ledger, modified)
    with pytest.raises(AuthorizationError, match="adoption_receipt_mismatch|scope_mismatch"):
        ledger.commit_adoption(auth, modified)
    assert ledger.get(auth["authorization_id"])["status"] == "ISSUED"
    assert ledger.committed_adoption("test-run", 1) is None


def test_adoption_requires_registered_approval_verified_receipt_and_local_mode(tmp_path, monkeypatch):
    path = tmp_path / "ledger.db"
    ledger, proposal, auth = _proposal(path, monkeypatch)
    with pytest.raises(AuthorizationError, match="authorization_not_registered"):
        ledger.commit_adoption(_approval(ledger, proposal, register=False), proposal)
    monkeypatch.setenv("RSIX_PRODUCTION_MODE", "1")
    with pytest.raises(AuthorizationError, match="no_trusted_production_authority"):
        ledger.commit_adoption(auth, proposal)
    monkeypatch.delenv("RSIX_PRODUCTION_MODE")
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE verified_executions SET verified_at=NULL, verifier_sha256=NULL")
    with pytest.raises(AuthorizationError, match="verified_execution_record_mismatch"):
        ledger.commit_adoption(auth, proposal)
    ledger.verify_persisted_execution(proposal["receipt_id"])
    ledger.commit_adoption(auth, proposal)
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE committed_adoptions SET proposal_sha256=?", ("f" * 64,))
    with pytest.raises(AuthorizationError, match="adoption_record_mismatch"):
        ledger.committed_adoption("test-run", 1)


def test_corrupt_persisted_receipt_rolls_back_adoption(tmp_path, monkeypatch):
    import json

    path = tmp_path / "ledger.db"
    ledger, proposal, auth = _proposal(path, monkeypatch)
    with sqlite3.connect(path) as conn:
        conn.execute("UPDATE verified_executions SET receipt_json='{ truncated'")
    with pytest.raises(json.JSONDecodeError):
        ledger.commit_adoption(auth, proposal)
    assert ledger.get(auth["authorization_id"])["status"] == "ISSUED"
    assert ledger.committed_adoption("test-run", 1) is None


def test_replayed_receipt_is_rejected_in_another_run(tmp_path, monkeypatch):
    path = tmp_path / "ledger.db"
    ledger, proposal, auth = _proposal(path, monkeypatch)
    ledger.commit_adoption(auth, proposal)
    replay = {**proposal, "run_id": "other-run"}
    new_auth = _approval(ledger, replay)
    assert _race(path, [(replay, new_auth)])[0][0] == "rejected"
    assert ledger.get(new_auth["authorization_id"])["status"] == "ISSUED"
    assert ledger.committed_adoption("other-run", 1) is None


def test_expired_or_revoked_approval_never_reaches_committed_state(tmp_path, monkeypatch):
    ledger, proposal, auth = _proposal(tmp_path / "ledger.db", monkeypatch)
    ledger.mark_revoked(auth["authorization_id"], reason="fixture", actor="fixture")
    with pytest.raises(AuthorizationError, match="not_issued:REVOKED"):
        ledger.commit_adoption(auth, proposal)
    expired = issue_authorization(issued_by="fixture", action="ADOPT_CANDIDATE", **auth["scope"], now=1, ttl_seconds=1)
    ledger.register(expired)
    with pytest.raises(AuthorizationError, match="expired"):
        ledger.commit_adoption(expired, proposal)
    assert ledger.committed_adoption("test-run", 1) is None


def test_denied_program_does_not_influence_selection(tmp_path, monkeypatch):
    import run_rsix
    from improver.invention_engine import invent, sandbox

    monkeypatch.delenv("RSIX_AUTHORITY")
    monkeypatch.setenv("RSIX_ENFORCE_AUTHORIZATION", "0")
    monkeypatch.setattr(sandbox, "compile_program", lambda *args: pytest.fail("discovery ran a program"))
    monkeypatch.setattr(evaluator, "_run_program_worker", lambda *args: pytest.fail("unauthorized worker"))
    proposals = invent.invent_mechanisms(random.Random(42), 1)
    assert len(proposals) == 1
    policy = {**run_rsix.DEFAULT_POLICY, "discovery_budget": 1, "invention_quota": 1}
    result = run_rsix.run_generation(1, copy.deepcopy(run_rsix.BASELINE_MECHANISM), policy, "fixture", tmp_path, [1], [1])
    assert result["history"][0]["dev_score"] is None
    assert not result["history"][0]["accepted"]
    task = evaluator.make_task_suite("fixture", "dev", per_domain=1)[0]
    with pytest.raises(PermissionError, match="program_requires_governed_evaluation"):
        evaluator.solve_task(task, proposals[0], 1)


def test_standalone_worker_default_invocation_is_rejected_before_payload():
    from improver.invention_engine import worker

    process = subprocess.run([sys.executable, "-I", worker.__file__], input="unused",
                             capture_output=True, text=True, timeout=5)
    assert process.returncode == 1
    assert "worker_requires_isolated_launch" in process.stdout


def test_generation_emits_proposal_and_requires_distinct_approval(tmp_path, monkeypatch):
    import json
    import run_rsix
    from improver.invention_engine import sandbox

    def winning_worker(*args, **kwargs):
        result = _worker_fixture(*args, **kwargs)
        for row in result["rows"]:
            row["quality"] = 1.0
        return result

    monkeypatch.setenv("RSIX_COMMIT", COMMIT)
    monkeypatch.setattr(evaluator, "_run_program_worker", winning_worker)
    monkeypatch.setattr(sandbox, "compile_program", lambda *args: pytest.fail("validation ran candidate code"))
    policy = {**run_rsix.DEFAULT_POLICY, "discovery_budget": 1, "invention_quota": 1}
    path = tmp_path / "ledger.db"
    ledger = AuthorizationLedger(path)
    with pytest.raises(RuntimeError, match="missing_proposal_authorization"):
        run_rsix.run_generation(1, run_rsix.BASELINE_MECHANISM, policy, "fixture", tmp_path, [1], [1], auth_ledger=ledger)
    gdir = tmp_path / "generations/G1"
    proposal = json.loads((gdir / "adoption_proposal.json").read_text())
    assert not (gdir / "config.json").exists()
    assert ledger.committed_adoption(proposal["run_id"], 1) is None
    approval = issue_authorization(
        issued_by="fixture-approver", action="ADOPT_CANDIDATE", candidate_id=proposal["mechanism"]["id"],
        candidate_code_sha256=sha256_bytes(proposal["mechanism"]["code"].encode()),
        task_spec_sha256=sha256_obj(proposal), policy_sha256=sha256_obj(policy),
        repo=REPO, commit=COMMIT, generation=1, parent_generation=0,
    )
    ledger.register(approval)
    ledger.commit_adoption(approval, proposal)
    assert AuthorizationLedger(path).committed_adoption(proposal["run_id"], 1) == proposal


@pytest.mark.skipif(os.environ.get("RSIX_TEST_LIVE_WORKER") != "1", reason="requires Bubblewrap and seccomp support")
def test_live_benign_program_receipt_and_adoption(tmp_path, monkeypatch):
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    monkeypatch.setattr(sys.modules[__name__], "COMMIT", head)
    path = tmp_path / "ledger.db"
    ledger, proposal, auth = _proposal(path, monkeypatch, live=True)
    ledger.commit_adoption(auth, proposal)
    assert AuthorizationLedger.open_readonly(path).committed_adoption("test-run", 1) == proposal
