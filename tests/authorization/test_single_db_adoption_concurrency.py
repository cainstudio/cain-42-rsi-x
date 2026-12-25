import subprocess, sys, textwrap, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_concurrent_single_db_adoption_commit(tmp_path):
    db = tmp_path/'auth.db'
    prep = textwrap.dedent(f"""
    import json, sys
    sys.path.insert(0,{str(ROOT)!r})
    from improver.evaluation_engine.security_profile import make_receipt
    from improver.governance.authorization import AuthorizationLedger, issue_authorization
    ledger = AuthorizationLedger({str(db)!r})
    candidate={{"id":"cand1","kind":"param","strategy":"x"}}
    task_spec={{"n_tasks":1,"seeds":[1],"task_uids_sha256":"u"*64}}
    policy={{"id":"p1"}}
    receipt=make_receipt(candidate=candidate,task_spec=task_spec,generation=1,parent_generation=0,
        evaluator_commit='deadbeef',worker_commit='deadbeef',policy=policy,
        required_profile='VALIDATION_ONLY',actual_profile='VALIDATION_ONLY',controls={{}},execution={{"n_evals":1}},result={{"mean_quality":0.1}})
    cand_code_sha=receipt['candidate'].get('code_sha256') or ('0'*64)
    task_hash=receipt['task']['task_spec_sha256']; pol_hash=receipt['policy']['sha256']
    auth = issue_authorization(issued_by='local-dev', action='ADOPT_CANDIDATE', candidate_id='cand1',
        candidate_code_sha256=cand_code_sha, task_spec_sha256=task_hash, policy_sha256=pol_hash,
        repo='cainstudio/cain-42-rsi-x', commit='deadbeef', generation=1, parent_generation=0)
    ledger.register(auth)
    ledger.consume(auth, action='ADOPT_CANDIDATE', candidate_id='cand1', candidate_code_sha256=cand_code_sha,
        task_spec_sha256=task_hash, policy_sha256=pol_hash, repo='cainstudio/cain-42-rsi-x', commit='deadbeef',
        generation=1, parent_generation=0, execution_id='exec-1', consumed_by='test')
    open({str(tmp_path/'ctx.json')!r},'w').write(json.dumps({{'receipt':receipt,'auth':auth,'cand_code_sha':cand_code_sha,'task_hash':task_hash,'pol_hash':pol_hash}}))
    print('ok')
    """)
    r=subprocess.run([sys.executable,'-c',prep], capture_output=True,text=True)
    assert r.returncode==0, r.stdout+r.stderr
    worker = textwrap.dedent(f"""
    import json,sys
    sys.path.insert(0,{str(ROOT)!r})
    from improver.governance.authorization import AuthorizationLedger, AdoptionError
    ctx=json.load(open({str(tmp_path/'ctx.json')!r}))
    ledger=AuthorizationLedger({str(db)!r})
    try:
        ledger.commit_verified_adoption(adoption_authorization=ctx['auth'], receipt=ctx['receipt'], candidate_id='cand1',
            candidate_code_sha256=ctx['cand_code_sha'], task_spec_sha256=ctx['task_hash'], policy_sha256=ctx['pol_hash'],
            generation=1, parent_generation=0, repo='cainstudio/cain-42-rsi-x', commit='deadbeef', decision={{'by':sys.argv[1]}})
        print('COMMITTED')
    except AdoptionError as e:
        print('REJECTED')
    """)
    p1=subprocess.Popen([sys.executable,'-c',worker,'p1'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    p2=subprocess.Popen([sys.executable,'-c',worker,'p2'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    o1,_=p1.communicate(timeout=30); o2,_=p2.communicate(timeout=30)
    outs=[o1.strip(),o2.strip()]
    assert outs.count('COMMITTED')==1
    assert outs.count('REJECTED')==1
