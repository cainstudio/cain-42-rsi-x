import subprocess, sys, textwrap, json
from pathlib import Path
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from improver.governance.authorization import AdoptionLedger, AdoptionError


def _args(**kw):
    base = dict(adoption_id='adopt-1', receipt_hash='r'*64, authorization_id='auth-1',
                candidate_id='cand-1', candidate_code_sha256='c'*64, task_spec_sha256='t'*64,
                policy_sha256='p'*64, generation=1, parent_generation=0, decision={'ok':True})
    base.update(kw); return base


def test_commit_adoption_ok(tmp_path):
    l = AdoptionLedger(tmp_path/'a.db')
    out = l.commit_adoption(**_args())
    assert out['status'] == 'ADOPTION_COMMITTED'
    assert l.get_by_receipt('r'*64)['authorization_id'] == 'auth-1'


def test_duplicate_receipt_rejected(tmp_path):
    l = AdoptionLedger(tmp_path/'a.db')
    l.commit_adoption(**_args())
    with pytest.raises(AdoptionError):
        l.commit_adoption(**_args(adoption_id='adopt-2', authorization_id='auth-2'))


def test_duplicate_authorization_rejected(tmp_path):
    l = AdoptionLedger(tmp_path/'a.db')
    l.commit_adoption(**_args())
    with pytest.raises(AdoptionError):
        l.commit_adoption(**_args(adoption_id='adopt-2', receipt_hash='x'*64))


def test_concurrent_adoption_same_receipt_process_level(tmp_path):
    db = tmp_path/'a.db'
    worker = textwrap.dedent(f"""
    import sys
    sys.path.insert(0,{str(ROOT)!r})
    from improver.governance.authorization import AdoptionLedger, AdoptionError
    l=AdoptionLedger({str(db)!r})
    try:
        l.commit_adoption(adoption_id=sys.argv[1], receipt_hash={'r'*64!r}, authorization_id=sys.argv[2],
            candidate_id='cand-1', candidate_code_sha256={'c'*64!r}, task_spec_sha256={'t'*64!r},
            policy_sha256={'p'*64!r}, generation=1, parent_generation=0, decision={{'by':sys.argv[1]}})
        print('COMMITTED')
    except AdoptionError:
        print('REJECTED')
    """)
    p1=subprocess.Popen([sys.executable,'-c',worker,'a1','auth-1'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    p2=subprocess.Popen([sys.executable,'-c',worker,'a2','auth-2'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    o1,_=p1.communicate(timeout=30); o2,_=p2.communicate(timeout=30)
    outs=[o1.strip(),o2.strip()]
    assert outs.count('COMMITTED')==1
    assert outs.count('REJECTED')==1
