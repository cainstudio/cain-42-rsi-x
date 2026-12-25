import copy
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from improver.evaluation_engine.security_profile import make_receipt, sha256_obj
from verification.receipt_verifier import verify_receipt


def _sample_receipt(**overrides):
    base = dict(
        candidate={"id": "cand1", "kind": "param", "strategy": "epsilon_greedy", "epsilon": 0.2},
        task_spec={"n_tasks": 2, "seeds": [1, 2], "task_uids_sha256": sha256_obj(["a", "b"])},
        generation=3,
        parent_generation=2,
        evaluator_commit="abc123",
        worker_commit="abc123",
        policy={"id": "p1", "discovery_budget": 24},
        required_profile="OS_ISOLATED_UNPRIVILEGED_SECCOMP",
        actual_profile="OS_ISOLATED_UNPRIVILEGED_SECCOMP",
        controls={"bwrap_used": True, "seccomp": {"applied": True}, "uid_gid_expected": [65534, 65534]},
        execution={"n_evals": 4, "n_failures": 0},
        result={"mean_quality": 0.5, "oracle_calls": 100, "rows": [{"uid": u, "domain": "MATH", "quality": 0.5} for u in ("a", "b") for _ in (1, 2)]},
        rejection_reason=None,
    )
    base.update(overrides)
    return make_receipt(**base)


def test_receipt_verifies_and_hash_binds():
    r = _sample_receipt()
    res = verify_receipt(r)
    assert res["ok"], res
    assert r["receipt_hash"] == sha256_obj({k: v for k, v in r.items() if k not in ("receipt_hash", "signature")})


def test_tamper_result_detected():
    r = _sample_receipt()
    r["result"]["mean_quality"] = 999.0
    res = verify_receipt(r)
    assert not res["ok"]
    assert "receipt_hash_mismatch" in res["errors"] or "result_hash_mismatch" in res["errors"]


def test_tamper_profile_satisfaction_detected():
    r = _sample_receipt()
    r["isolation"]["satisfies_required"] = False
    res = verify_receipt(r)
    assert not res["ok"]
    assert "satisfies_required_mismatch" in res["errors"] or "receipt_hash_mismatch" in res["errors"]


def test_tamper_replay_like_candidate_substitution_detected():
    r = _sample_receipt()
    r["candidate"]["id"] = "other"
    res = verify_receipt(r)
    assert not res["ok"]
    assert "receipt_hash_mismatch" in res["errors"]


def test_missing_signature_rejected():
    r = _sample_receipt()
    r.pop("signature")
    # remove hash/signature consistency irrelevant; signature missing should fail
    res = verify_receipt(r)
    assert not res["ok"]
    assert "missing_signature" in res["errors"]


def test_unsatisfied_profile_requires_rejection_reason():
    r = _sample_receipt(actual_profile="RESTRICTED_SUBPROCESS", rejection_reason=None)
    # recompute hash not needed; make_receipt produced consistent object but logically invalid
    res = verify_receipt(r)
    assert not res["ok"]
    assert "unsatisfied_profile_missing_rejection" in res["errors"]


def test_program_candidate_requires_code_hash():
    r = _sample_receipt(candidate={"id": "p", "kind": "program", "code": "def choose_arm(**k):\n    return 0\n"})
    assert r["candidate"]["code_sha256"]
    r2 = copy.deepcopy(r)
    r2["candidate"]["code_sha256"] = None
    # keep hash consistent? no - this should fail on missing code hash (and/or hash mismatch)
    res = verify_receipt(r2)
    assert not res["ok"]


def test_signed_receipt_verifies_with_key():
    key = "test-key-only-local"
    old = os.environ.get("RSIX_RECEIPT_SIGNING_KEY")
    os.environ["RSIX_RECEIPT_SIGNING_KEY"] = key
    try:
        r = _sample_receipt()
    finally:
        if old is None:
            del os.environ["RSIX_RECEIPT_SIGNING_KEY"]
        else:
            os.environ["RSIX_RECEIPT_SIGNING_KEY"] = old
    assert r["signature"]["status"] == "SIGNED_LOCAL_DEV"
    ok = verify_receipt(r, signing_key=key)
    assert ok["ok"], ok
    bad = verify_receipt(r, signing_key="wrong")
    assert not bad["ok"]
    assert "invalid_signature" in bad["errors"]


def _resealed(r):
    body = {k: v for k, v in r.items() if k not in ("receipt_hash", "signature")}
    body["result_sha256"] = sha256_obj(body["result"])
    return {**body, "receipt_hash": sha256_obj(body), "signature": r["signature"]}


def test_resealed_receipts_with_unsupported_scores_are_refused():
    for change, error in ((lambda r: r["result"].pop("rows"), "missing:rows_behind_the_score"),
                          (lambda r: (r["result"]["rows"][0].update(quality=float("inf")), r["result"].update(mean_quality=float("inf"))), "nonfinite_score"),
                          (lambda r: r.update(policy_object={"id": "another"}), "policy_hash_mismatch")):
        r = _sample_receipt(); change(r); res = verify_receipt(_resealed(r))
        assert not res["ok"] and error in res["errors"], res
    r = _sample_receipt(); r["policy_object"] = {"id": "p1", "discovery_budget": 24}
    assert verify_receipt(_resealed(r))["ok"]
