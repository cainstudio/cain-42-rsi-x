import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from improver.evaluation_engine.security_profile import make_receipt
from improver.governance.authorization import (
    AuthorizationLedger, AdoptionLedger, issue_authorization,
    commit_verified_adoption_atomically, AdoptionError
)


def _setup(tmp_path, *, generation=1, parent_generation=0):
    auth_ledger = AuthorizationLedger(tmp_path/'auth.db')
    adoption_ledger = AdoptionLedger(tmp_path/'adopt.db')
    candidate = {"id":"cand1","kind":"param","strategy":"x"}
    task_spec = {"n_tasks":1,"seeds":[1],"task_uids_sha256":"u"*64}
    policy = {"id":"p1"}
    receipt = make_receipt(
        candidate=candidate, task_spec=task_spec, generation=generation, parent_generation=parent_generation,
        evaluator_commit='deadbeef', worker_commit='deadbeef', policy=policy,
        required_profile='VALIDATION_ONLY', actual_profile='VALIDATION_ONLY',
        controls={}, execution={"n_evals":1,"n_failures":0}, result={"mean_quality":0.1})
    cand_code_sha = receipt['candidate'].get('code_sha256') or ('0'*64)
    task_hash = receipt['task']['task_spec_sha256']
    pol_hash = receipt['policy']['sha256']
    auth = issue_authorization(issued_by='local-dev', action='ADOPT_CANDIDATE', candidate_id='cand1',
        candidate_code_sha256=cand_code_sha, task_spec_sha256=task_hash, policy_sha256=pol_hash,
        repo='cainstudio/cain-42-rsi-x', commit='deadbeef', generation=generation, parent_generation=parent_generation)
    auth_ledger.register(auth)
    auth_ledger.consume(auth, action='ADOPT_CANDIDATE', candidate_id='cand1', candidate_code_sha256=cand_code_sha,
        task_spec_sha256=task_hash, policy_sha256=pol_hash, repo='cainstudio/cain-42-rsi-x', commit='deadbeef',
        generation=generation, parent_generation=parent_generation, execution_id='exec-1', consumed_by='test')
    return auth_ledger, adoption_ledger, auth, receipt, cand_code_sha, task_hash, pol_hash


def test_commit_verified_adoption_ok(tmp_path):
    auth_ledger, adoption_ledger, auth, receipt, cand_code_sha, task_hash, pol_hash = _setup(tmp_path)
    out = commit_verified_adoption_atomically(
        auth_ledger=auth_ledger, adoption_ledger=adoption_ledger, adoption_authorization=auth,
        receipt=receipt, candidate_id='cand1', candidate_code_sha256=cand_code_sha,
        task_spec_sha256=task_hash, policy_sha256=pol_hash, generation=1, parent_generation=0,
        repo='cainstudio/cain-42-rsi-x', commit='deadbeef', decision={'ok':True})
    assert out['status'] == 'ADOPTION_COMMITTED'


def test_rejects_receipt_candidate_mismatch(tmp_path):
    auth_ledger, adoption_ledger, auth, receipt, cand_code_sha, task_hash, pol_hash = _setup(tmp_path)
    with pytest.raises(AdoptionError):
        commit_verified_adoption_atomically(
            auth_ledger=auth_ledger, adoption_ledger=adoption_ledger, adoption_authorization=auth,
            receipt=receipt, candidate_id='OTHER', candidate_code_sha256=cand_code_sha,
            task_spec_sha256=task_hash, policy_sha256=pol_hash, generation=1, parent_generation=0,
            repo='cainstudio/cain-42-rsi-x', commit='deadbeef', decision={'ok':True})


def test_rejects_tampered_receipt_hash(tmp_path):
    auth_ledger, adoption_ledger, auth, receipt, cand_code_sha, task_hash, pol_hash = _setup(tmp_path)
    bad = dict(receipt)
    bad['result'] = {'mean_quality': 999}
    # receipt_hash no longer matches
    with pytest.raises(AdoptionError):
        commit_verified_adoption_atomically(
            auth_ledger=auth_ledger, adoption_ledger=adoption_ledger, adoption_authorization=auth,
            receipt=bad, candidate_id='cand1', candidate_code_sha256=cand_code_sha,
            task_spec_sha256=task_hash, policy_sha256=pol_hash, generation=1, parent_generation=0,
            repo='cainstudio/cain-42-rsi-x', commit='deadbeef', decision={'ok':True})
