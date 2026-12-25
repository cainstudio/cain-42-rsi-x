import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite


def test_program_rejected_when_bwrap_missing_and_hardened_required(monkeypatch):
    # Simulate missing bwrap while hardened profile is required.
    monkeypatch.setenv("RSIX_REQUIRED_ISOLATION", "OS_ISOLATED_UNPRIVILEGED_SECCOMP")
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
    res = evaluate_mechanism(mech, tasks, seeds=[1])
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
    monkeypatch.setattr(shutil, "which", lambda name: None)
    mech = {"id": "baseline", "kind": "param", "strategy": "epsilon_greedy", "epsilon": 0.3, "ucb_c": 1.0, "prior": 0.5, "warmup": 1}
    tasks = make_task_suite("gate-param", "dev", per_domain=1, budget=8)
    res = evaluate_mechanism(mech, tasks, seeds=[1])
    assert res["n_evals"] > 0
    assert res["n_failures"] == 0
    assert res["execution_receipt"]["isolation"]["actual_profile"] == "VALIDATION_ONLY"
