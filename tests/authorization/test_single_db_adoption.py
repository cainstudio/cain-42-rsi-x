import sys
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from improver.evaluation_engine.security_profile import make_receipt
from improver.governance.authorization import AuthorizationLedger, issue_authorization, AdoptionError


def _mk(tmp_path, *, consume=True):
    ledger = AuthorizationLedger(tmp_path/'auth.db')
    candidate = {"id":"cand1","kind":"param","strategy":"x"}
    task_spec = {"n_tasks":1,"seeds":[1],"task_uids_sha256":"u"*64}
    policy = {"id":"p1"}
    receipt = make_receipt(candidate=candidate, task_spec=task_spec, generation=1, parent_generation=0,
        evaluator_commit='deadbeef', worker_commit='deadbeef', policy=policy,
        required_profile='VALIDATION_ONLY', actual_profile='VALIDATION_ONLY', controls={}, execution={"n_evals":1}, result={"mean_quality":0.1})
    cand_code_sha = receipt['candidate'].get('code_sha256') or ('0'*64)
    task_hash = receipt['task']['task_spec_sha256']
    pol_hash = receipt['policy']['sha256']
    auth = issue_authorization(issued_by='local-dev', action='ADOPT_CANDIDATE', candidate_id='cand1',
        candidate_code_sha256=cand_code_sha, task_spec_sha256=task_hash, policy_sha256=pol_hash,
        repo='cainstudio/cain-42-rsi-x', commit='deadbeef', generation=1, parent_generation=0)
    ledger.register(auth)
    if consume:
        ledger.consume(auth, action='ADOPT_CANDIDATE', candidate_id='cand1', candidate_code_sha256=cand_code_sha,
            task_spec_sha256=task_hash, policy_sha256=pol_hash, repo='cainstudio/cain-42-rsi-x', commit='deadbeef',
            generation=1, parent_generation=0, execution_id='exec-1', consumed_by='test')
    return ledger, auth, receipt, cand_code_sha, task_hash, pol_hash


def test_single_db_commit_ok(tmp_path):
    ledger, auth, receipt, cand_code_sha, task_hash, pol_hash = _mk(tmp_path)
    out = ledger.commit_verified_adoption(adoption_authorization=auth, receipt=receipt, candidate_id='cand1',
        candidate_code_sha256=cand_code_sha, task_spec_sha256=task_hash, policy_sha256=pol_hash,
        generation=1, parent_generation=0, repo='cainstudio/cain-42-rsi-x', commit='deadbeef', decision={'ok':True})
    assert out['status'] == 'ADOPTION_COMMITTED'


def test_single_db_rejects_unconsumed_auth(tmp_path):
    ledger, auth, receipt, cand_code_sha, task_hash, pol_hash = _mk(tmp_path, consume=False)
    with pytest.raises(AdoptionError):
        ledger.commit_verified_adoption(adoption_authorization=auth, receipt=receipt, candidate_id='cand1',
            candidate_code_sha256=cand_code_sha, task_spec_sha256=task_hash, policy_sha256=pol_hash,
            generation=1, parent_generation=0, repo='cainstudio/cain-42-rsi-x', commit='deadbeef', decision={'ok':True})


def test_single_db_rejects_duplicate(tmp_path):
    ledger, auth, receipt, cand_code_sha, task_hash, pol_hash = _mk(tmp_path)
    ledger.commit_verified_adoption(adoption_authorization=auth, receipt=receipt, candidate_id='cand1',
        candidate_code_sha256=cand_code_sha, task_spec_sha256=task_hash, policy_sha256=pol_hash,
        generation=1, parent_generation=0, repo='cainstudio/cain-42-rsi-x', commit='deadbeef', decision={'ok':True})
    with pytest.raises(AdoptionError):
        ledger.commit_verified_adoption(adoption_authorization=auth, receipt=receipt, candidate_id='cand1',
            candidate_code_sha256=cand_code_sha, task_spec_sha256=task_hash, policy_sha256=pol_hash,
            generation=1, parent_generation=0, repo='cainstudio/cain-42-rsi-x', commit='deadbeef', decision={'ok':True})
