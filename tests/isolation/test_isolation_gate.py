import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite, _task_spec_for_auth
from improver.evaluation_engine.security_profile import sha256_obj, sha256_bytes
from improver.governance.authorization import issue_authorization, AuthorizationLedger


def _auth_for(mech, tasks, seeds, *, generation=None, parent_generation=None, policy=None, ledger_path, commit="testcommit", repo="cainstudio/cain-42-rsi-x"):
    task_spec = _task_spec_for_auth(tasks, seeds)
    auth = issue_authorization(
        issued_by="test-issuer",
        action="EXECUTE_PROGRAM_CANDIDATE",
        candidate_id=mech["id"],
        candidate_code_sha256=sha256_bytes((mech.get("code") or "").encode()),
        task_spec_sha256=sha256_obj(task_spec),
        policy_sha256=sha256_obj(policy or {}),
        repo=repo,
        commit=commit,
        generation=generation,
        parent_generation=parent_generation,
        ttl_seconds=3600,
    )
    ledger = AuthorizationLedger(ledger_path)
    ledger.register(auth)
    return auth, ledger


def test_program_rejected_when_bwrap_missing_and_hardened_required(monkeypatch, tmp_path):
    monkeypatch.setenv("RSIX_AUTHORITY", "local-development")
    # Simulate missing bwrap while hardened profile is required.
    monkeypatch.setenv("RSIX_REQUIRED_ISOLATION", "OS_ISOLATED_UNPRIVILEGED_SECCOMP")
    monkeypatch.setenv("RSIX_REPO", "cainstudio/cain-42-rsi-x")
    monkeypatch.setenv("RSIX_COMMIT", "testcommit")
    import shutil
    real_which = shutil.which
    monkeypatch.setattr(shutil, "which", lambda name, path=None: None if name == "bwrap" else real_which(name, path))

    # A valid-looking program that passes sandbox probe (must make at least one pull);
    # it should never execute because isolation gate fails closed when bwrap is missing.
    code = """def choose_arm(n_arms, budget, pull, rng):
    pull(0)
    return 0
"""
    mech = {"id": "p1", "kind": "program", "code": code}
    tasks = make_task_suite("gate-test", "dev", per_domain=1, budget=8)
    seeds = [1]
    auth, ledger = _auth_for(mech, tasks, seeds, ledger_path=tmp_path/"auth.db")
    res = evaluate_mechanism(mech, tasks, seeds, authorization=auth, auth_ledger=ledger, evaluator_commit="testcommit")
    assert res["n_failures"] > 0
    assert any(str(e).startswith("isolation_gate:") for e in res.get("failure_reasons", []))
    receipt = res.get("execution_receipt")
    assert receipt is not None
    assert receipt["isolation"]["actual_profile"] == "RESTRICTED_SUBPROCESS"
    assert receipt["isolation"]["satisfies_required"] is False
    assert receipt["rejection_reason"]


def test_param_mechanism_not_blocked_by_bwrap_gate(monkeypatch):
    monkeypatch.setenv("RSIX_REQUIRED_ISOLATION", "OS_ISOLATED_UNPRIVILEGED_SECCOMP")
    import shutil
    monkeypatch.setattr(shutil, "which", lambda name, path=None: None)
    mech = {"id": "baseline", "kind": "param", "strategy": "epsilon_greedy", "epsilon": 0.3, "ucb_c": 1.0, "prior": 0.5, "warmup": 1}
    tasks = make_task_suite("gate-param", "dev", per_domain=1, budget=8)
    res = evaluate_mechanism(mech, tasks, seeds=[1])
    assert res["n_evals"] > 0
    assert res["n_failures"] == 0
    assert res["execution_receipt"]["isolation"]["actual_profile"] == "VALIDATION_ONLY"
