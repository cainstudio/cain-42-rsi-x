import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite, _task_spec_for_auth
from improver.evaluation_engine.security_profile import sha256_obj, sha256_bytes
from improver.governance.authorization import (
    AuthorizationLedger, AuthorizationError, issue_authorization, validate_authorization,
    consume_adoption_authorization,
)


def _mk_auth(*, mech, tasks, seeds, action="EXECUTE_PROGRAM_CANDIDATE", generation=None, parent_generation=None,
             policy=None, repo="cainstudio/cain-42-rsi-x", commit="deadbeef", ttl_seconds=3600, now=None, nonce=None, auth_id=None):
    task_spec = _task_spec_for_auth(tasks, seeds)
    code = mech.get("code") or ""
    cand_hash = sha256_bytes(code.encode()) if mech.get("kind") == "program" else sha256_obj({k:v for k,v in mech.items() if k!='code'})
    return issue_authorization(
        issued_by="local-dev-issuer",
        action=action,
        candidate_id=str(mech.get("id")),
        candidate_code_sha256=cand_hash,
        task_spec_sha256=sha256_obj(task_spec),
        policy_sha256=sha256_obj(policy or {}),
        repo=repo,
        commit=commit,
        generation=generation,
        parent_generation=parent_generation,
        ttl_seconds=ttl_seconds,
        now=now,
        nonce=nonce,
        authorization_id=auth_id,
    )


def _program_mech():
    return {"id": "cand-prog-1", "kind": "program", "code": "def choose_arm(n_arms, budget, pull, rng):\n    pull(0)\n    return 0\n"}


def test_missing_authorization_fails_closed(monkeypatch, tmp_path):
    monkeypatch.setenv("RSIX_ENFORCE_AUTHORIZATION", "1")
    monkeypatch.setenv("RSIX_REPO", "cainstudio/cain-42-rsi-x")
    monkeypatch.setenv("RSIX_COMMIT", "deadbeef")
    mech = _program_mech()
    tasks = make_task_suite("auth-missing", "dev", per_domain=1, budget=8)
    res = evaluate_mechanism(mech, tasks, seeds=[1], evaluator_commit="deadbeef")
    assert res["n_failures"] > 0
    assert any("authorization_denied" in str(e) for e in res.get("failure_reasons", []))


def test_valid_authorization_allows_execution_and_is_consumed(monkeypatch, tmp_path):
    monkeypatch.setenv("RSIX_AUTHORITY", "local-development")
    monkeypatch.setattr("shutil.which", lambda name: None)
    monkeypatch.setenv("RSIX_ENFORCE_AUTHORIZATION", "1")
    monkeypatch.setenv("RSIX_REPO", "cainstudio/cain-42-rsi-x")
    monkeypatch.setenv("RSIX_COMMIT", "deadbeef")
    mech = _program_mech()
    tasks = make_task_suite("auth-ok", "dev", per_domain=1, budget=8)
    seeds = [1]
    auth = _mk_auth(mech=mech, tasks=tasks, seeds=seeds)
    ledger = AuthorizationLedger(tmp_path/"auth.db")
    ledger.register(auth)
    # Should not fail at auth gate (may fail at isolation gate depending on env, but not auth)
    res = evaluate_mechanism(mech, tasks, seeds, authorization=auth, auth_ledger=ledger, evaluator_commit="deadbeef")
    reasons = " ".join(res.get("failure_reasons", []))
    assert "authorization_denied" not in reasons
    # consumed in ledger
    stored = ledger.get(auth["authorization_id"])
    assert stored["status"] == "CONSUMED"


def test_reused_authorization_rejected(monkeypatch, tmp_path):
    monkeypatch.setenv("RSIX_AUTHORITY", "local-development")
    monkeypatch.setattr("shutil.which", lambda name: None)
    monkeypatch.setenv("RSIX_ENFORCE_AUTHORIZATION", "1")
    monkeypatch.setenv("RSIX_REPO", "cainstudio/cain-42-rsi-x")
    monkeypatch.setenv("RSIX_COMMIT", "deadbeef")
    mech = _program_mech()
    tasks = make_task_suite("auth-reuse", "dev", per_domain=1, budget=8)
    seeds = [1]
    auth = _mk_auth(mech=mech, tasks=tasks, seeds=seeds)
    ledger = AuthorizationLedger(tmp_path/"auth.db")
    ledger.register(auth)
    res1 = evaluate_mechanism(mech, tasks, seeds, authorization=auth, auth_ledger=ledger, evaluator_commit="deadbeef")
    assert not any("authorization_denied" in str(e) for e in res1.get("failure_reasons", []))
    # second use must fail
    res2 = evaluate_mechanism(mech, tasks, seeds, authorization=auth, auth_ledger=ledger, evaluator_commit="deadbeef")
    assert any("authorization_denied" in str(e) for e in res2.get("failure_reasons", []))


def test_expired_authorization_rejected(monkeypatch, tmp_path):
    monkeypatch.setenv("RSIX_ENFORCE_AUTHORIZATION", "1")
    monkeypatch.setenv("RSIX_REPO", "cainstudio/cain-42-rsi-x")
    monkeypatch.setenv("RSIX_COMMIT", "deadbeef")
    mech = _program_mech()
    tasks = make_task_suite("auth-exp", "dev", per_domain=1, budget=8)
    seeds = [1]
    auth = _mk_auth(mech=mech, tasks=tasks, seeds=seeds, now=1000, ttl_seconds=10)
    ledger = AuthorizationLedger(tmp_path/"auth.db")
    ledger.register(auth)
    # validate should fail when "now" is after expiry; evaluator uses current time so set ttl in past via direct consume
    with pytest.raises(AuthorizationError):
        ledger.consume(auth, action="EXECUTE_PROGRAM_CANDIDATE", candidate_id=mech['id'],
                       candidate_code_sha256=sha256_bytes(mech['code'].encode()),
                       task_spec_sha256=sha256_obj(_task_spec_for_auth(tasks,seeds)),
                       policy_sha256=sha256_obj({}), repo="cainstudio/cain-42-rsi-x", commit="deadbeef",
                       generation=None, parent_generation=None, execution_id="x", consumed_by="test", now=2000)


def test_candidate_substitution_rejected(tmp_path):
    mech = _program_mech()
    tasks = make_task_suite("auth-sub", "dev", per_domain=1, budget=8)
    seeds = [1]
    auth = _mk_auth(mech=mech, tasks=tasks, seeds=seeds)
    ledger = AuthorizationLedger(tmp_path/"auth.db")
    ledger.register(auth)
    bad = _program_mech(); bad["id"] = "other"
    with pytest.raises(AuthorizationError):
        ledger.consume(auth, action="EXECUTE_PROGRAM_CANDIDATE", candidate_id=bad['id'],
                       candidate_code_sha256=sha256_bytes(bad['code'].encode()),
                       task_spec_sha256=sha256_obj(_task_spec_for_auth(tasks,seeds)),
                       policy_sha256=sha256_obj({}), repo="cainstudio/cain-42-rsi-x", commit="deadbeef",
                       generation=None, parent_generation=None, execution_id="x", consumed_by="test")


def test_task_substitution_rejected(tmp_path):
    mech = _program_mech()
    tasks = make_task_suite("auth-task", "dev", per_domain=1, budget=8)
    other_tasks = make_task_suite("auth-task-OTHER", "dev", per_domain=1, budget=8)
    seeds = [1]
    auth = _mk_auth(mech=mech, tasks=tasks, seeds=seeds)
    ledger = AuthorizationLedger(tmp_path/"auth.db")
    ledger.register(auth)
    with pytest.raises(AuthorizationError):
        ledger.consume(auth, action="EXECUTE_PROGRAM_CANDIDATE", candidate_id=mech['id'],
                       candidate_code_sha256=sha256_bytes(mech['code'].encode()),
                       task_spec_sha256=sha256_obj(_task_spec_for_auth(other_tasks,seeds)),
                       policy_sha256=sha256_obj({}), repo="cainstudio/cain-42-rsi-x", commit="deadbeef",
                       generation=None, parent_generation=None, execution_id="x", consumed_by="test")


def test_nonce_uniqueness_enforced(tmp_path):
    mech = _program_mech()
    tasks = make_task_suite("auth-nonce", "dev", per_domain=1, budget=8)
    seeds = [1]
    auth1 = _mk_auth(mech=mech, tasks=tasks, seeds=seeds, nonce="SAME-NONCE")
    auth2 = _mk_auth(mech=mech, tasks=tasks, seeds=seeds, nonce="SAME-NONCE", auth_id="different-id")
    ledger = AuthorizationLedger(tmp_path/"auth.db")
    ledger.register(auth1)
    with pytest.raises(AuthorizationError):
        ledger.register(auth2)


def test_ledger_persists_across_restart(tmp_path):
    mech = _program_mech()
    tasks = make_task_suite("auth-persist", "dev", per_domain=1, budget=8)
    seeds = [1]
    auth = _mk_auth(mech=mech, tasks=tasks, seeds=seeds)
    db = tmp_path/"auth.db"
    ledger = AuthorizationLedger(db)
    ledger.register(auth)
    ledger.consume(auth, action="EXECUTE_PROGRAM_CANDIDATE", candidate_id=mech['id'],
                   candidate_code_sha256=sha256_bytes(mech['code'].encode()),
                   task_spec_sha256=sha256_obj(_task_spec_for_auth(tasks,seeds)),
                   policy_sha256=sha256_obj({}), repo="cainstudio/cain-42-rsi-x", commit="deadbeef",
                   generation=None, parent_generation=None, execution_id="exec1", consumed_by="test")
    # new ledger instance simulates restart
    ledger2 = AuthorizationLedger(db)
    stored = ledger2.get(auth["authorization_id"])
    assert stored["status"] == "CONSUMED"
    with pytest.raises(AuthorizationError):
        ledger2.consume(auth, action="EXECUTE_PROGRAM_CANDIDATE", candidate_id=mech['id'],
                        candidate_code_sha256=sha256_bytes(mech['code'].encode()),
                        task_spec_sha256=sha256_obj(_task_spec_for_auth(tasks,seeds)),
                        policy_sha256=sha256_obj({}), repo="cainstudio/cain-42-rsi-x", commit="deadbeef",
                        generation=None, parent_generation=None, execution_id="exec2", consumed_by="test")


def test_execution_auth_cannot_be_used_for_adoption(tmp_path):
    mech = _program_mech()
    tasks = make_task_suite("auth-action", "dev", per_domain=1, budget=8)
    seeds = [1]
    auth = _mk_auth(mech=mech, tasks=tasks, seeds=seeds, action="EXECUTE_PROGRAM_CANDIDATE")
    ledger = AuthorizationLedger(tmp_path/"auth.db")
    ledger.register(auth)
    with pytest.raises(AuthorizationError):
        consume_adoption_authorization(
            ledger=ledger, authorization=auth,
            candidate_id=mech['id'], candidate_code_sha256=sha256_bytes(mech['code'].encode()),
            task_spec_sha256=sha256_obj(_task_spec_for_auth(tasks,seeds)), policy_sha256=sha256_obj({}),
            repo="cainstudio/cain-42-rsi-x", commit="deadbeef", generation=1, parent_generation=0,
            execution_id="adopt-1",
        )


def test_revoked_authorization_rejected(tmp_path):
    mech = _program_mech()
    tasks = make_task_suite("auth-revoke", "dev", per_domain=1, budget=8)
    seeds = [1]
    auth = _mk_auth(mech=mech, tasks=tasks, seeds=seeds)
    ledger = AuthorizationLedger(tmp_path/"auth.db")
    ledger.register(auth)
    ledger.mark_revoked(auth["authorization_id"], reason="test", actor="tester")
    with pytest.raises(AuthorizationError):
        ledger.consume(auth, action="EXECUTE_PROGRAM_CANDIDATE", candidate_id=mech['id'],
                       candidate_code_sha256=sha256_bytes(mech['code'].encode()),
                       task_spec_sha256=sha256_obj(_task_spec_for_auth(tasks,seeds)),
                       policy_sha256=sha256_obj({}), repo="cainstudio/cain-42-rsi-x", commit="deadbeef",
                       generation=None, parent_generation=None, execution_id="x", consumed_by="test")


def test_production_mode_rejects_local_dev_autoauth(monkeypatch, tmp_path):
    monkeypatch.setenv("RSIX_ENFORCE_AUTHORIZATION", "1")
    monkeypatch.setenv("RSIX_PRODUCTION_MODE", "1")
    monkeypatch.setenv("RSIX_LOCAL_DEV_AUTOAUTH", "1")
    mech = _program_mech()
    tasks = make_task_suite("auth-prod", "dev", per_domain=1, budget=8)
    res = evaluate_mechanism(mech, tasks, seeds=[1], evaluator_commit="deadbeef")
    assert any("production_mode_rejects_local_dev_autoauth" in str(e) for e in res.get("failure_reasons", []))
