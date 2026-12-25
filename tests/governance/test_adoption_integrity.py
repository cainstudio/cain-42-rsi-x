import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from run_rsix import _assert_adoption_integrity, DEFAULT_POLICY


def test_rejects_adopted_mechanism_not_best():
    incumbent = {"id": "inc", "kind": "param"}
    best = {"id": "best", "kind": "param"}
    adopted = {"id": "other", "kind": "param"}
    policy = {**DEFAULT_POLICY, "id": "p0"}
    with pytest.raises(RuntimeError):
        _assert_adoption_integrity(
            adopted_mech=adopted, incumbent=incumbent, best=best, mechanism_adopted=True,
            policy_after=policy, parent_policy=policy, policy_adopted=False, best_policy=policy,
        )


def test_rejects_policy_budget_change_on_adoption():
    incumbent = {"id": "inc", "kind": "param"}
    best = {"id": "best", "kind": "param"}
    parent = {**DEFAULT_POLICY, "id": "p0", "discovery_budget": 24, "eval_budget": 16}
    mutated = {**parent, "id": "p1", "discovery_budget": 99}
    with pytest.raises(RuntimeError):
        _assert_adoption_integrity(
            adopted_mech=best, incumbent=incumbent, best=best, mechanism_adopted=True,
            policy_after=mutated, parent_policy=parent, policy_adopted=True, best_policy=mutated,
        )


def test_accepts_valid_no_adoption():
    incumbent = {"id": "inc", "kind": "param"}
    best = {"id": "best", "kind": "param"}
    parent = {**DEFAULT_POLICY, "id": "p0"}
    _assert_adoption_integrity(
        adopted_mech=incumbent, incumbent=incumbent, best=best, mechanism_adopted=False,
        policy_after=parent, parent_policy=parent, policy_adopted=False, best_policy=best,
    )
