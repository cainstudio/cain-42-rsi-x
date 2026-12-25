import subprocess, sys, textwrap, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def test_post_commit_retry_is_rejected(tmp_path):
    db=tmp_path/'auth.db'; ctx=tmp_path/'ctx.json'
    prep=textwrap.dedent(f"""
    import json,sys
    sys.path.insert(0,{str(ROOT)!r})
    from improver.evaluation_engine.security_profile import make_receipt
    from improver.governance.authorization import AuthorizationLedger, issue_authorization
    ledger=AuthorizationLedger({str(db)!r})
    candidate={{"id":"cand1","kind":"param","strategy":"x"}}
    task_spec={{"n_tasks":1,"seeds":[1],"task_uids_sha256":"u"*64}}; policy={{"id":"p1"}}
    receipt=make_receipt(candidate=candidate,task_spec=task_spec,generation=1,parent_generation=0,
        evaluator_commit='deadbeef',worker_commit='deadbeef',policy=policy,
        required_profile='VALIDATION_ONLY',actual_profile='VALIDATION_ONLY',controls={{}},execution={{"n_evals":1}},result={{"mean_quality":0.1}})
    cand_code_sha=receipt['candidate'].get('code_sha256') or ('0'*64)
    task_hash=receipt['task']['task_spec_sha256']; pol_hash=receipt['policy']['sha256']
    auth=issue_authorization(issued_by='local-dev',action='ADOPT_CANDIDATE',candidate_id='cand1',candidate_code_sha256=cand_code_sha,task_spec_sha256=task_hash,policy_sha256=pol_hash,repo='cainstudio/cain-42-rsi-x',commit='deadbeef',generation=1,parent_generation=0)
    ledger.register(auth)
    ledger.consume(auth, action='ADOPT_CANDIDATE', candidate_id='cand1', candidate_code_sha256=cand_code_sha,
        task_spec_sha256=task_hash, policy_sha256=pol_hash, repo='cainstudio/cain-42-rsi-x', commit='deadbeef',
        generation=1, parent_generation=0, execution_id='exec-1', consumed_by='test')
    out=ledger.commit_verified_adoption(adoption_authorization=auth, receipt=receipt, candidate_id='cand1',
        candidate_code_sha256=cand_code_sha, task_spec_sha256=task_hash, policy_sha256=pol_hash,
        generation=1, parent_generation=0, repo='cainstudio/cain-42-rsi-x', commit='deadbeef', decision={{'ok':True}})
    open({str(ctx)!r},'w').write(json.dumps({{'receipt':receipt,'auth':auth,'cand_code_sha':cand_code_sha,'task_hash':task_hash,'pol_hash':pol_hash}}))
    print(out['status'])
    """)
    r=subprocess.run([sys.executable,'-c',prep],capture_output=True,text=True)
    assert 'ADOPTION_COMMITTED' in r.stdout
    # simulate caller lost ack then retries
    retry=textwrap.dedent(f"""
    import json,sys
    sys.path.insert(0,{str(ROOT)!r})
    from improver.governance.authorization import AuthorizationLedger, AdoptionError
    ctx=json.load(open({str(ctx)!r})); ledger=AuthorizationLedger({str(db)!r})
    try:
        ledger.commit_verified_adoption(adoption_authorization=ctx['auth'], receipt=ctx['receipt'], candidate_id='cand1',
            candidate_code_sha256=ctx['cand_code_sha'], task_spec_sha256=ctx['task_hash'], policy_sha256=ctx['pol_hash'],
            generation=1, parent_generation=0, repo='cainstudio/cain-42-rsi-x', commit='deadbeef', decision={{'ok':True}})
        print('COMMITTED')
    except Exception as e:
        print('REJECTED')
    """)
    r2=subprocess.run([sys.executable,'-c',retry],capture_output=True,text=True)
    assert 'REJECTED' in r2.stdout
