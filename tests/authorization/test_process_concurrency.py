import os, subprocess, sys, textwrap, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_concurrent_consume_same_authorization(tmp_path):
    # Real process-level concurrency: two processes race to consume same auth.
    db = tmp_path / "auth.db"
    auth_json = tmp_path / "auth.json"
    # prepare auth
    code = textwrap.dedent(f"""
    import json, sys
    sys.path.insert(0,{str(ROOT)!r})
    from improver.governance.authorization import AuthorizationLedger, issue_authorization
    auth = issue_authorization(
        issued_by='local-dev', action='EXECUTE_PROGRAM_CANDIDATE',
        candidate_id='cand1', candidate_code_sha256={'0'*64!r},
        task_spec_sha256={'1'*64!r}, policy_sha256={'2'*64!r},
        repo='cainstudio/cain-42-rsi-x', commit='deadbeef',
        generation=1, parent_generation=0, ttl_seconds=3600)
    ledger = AuthorizationLedger({str(db)!r})
    ledger.register(auth)
    open({str(auth_json)!r},'w').write(json.dumps(auth))
    print('ok')
    """)
    r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr

    worker = textwrap.dedent(f"""
    import json, sys, time
    sys.path.insert(0,{str(ROOT)!r})
    from improver.governance.authorization import AuthorizationLedger, AuthorizationError
    auth=json.load(open({str(auth_json)!r}))
    ledger=AuthorizationLedger({str(db)!r})
    try:
        ledger.consume(auth, action='EXECUTE_PROGRAM_CANDIDATE', candidate_id='cand1',
            candidate_code_sha256={'0'*64!r}, task_spec_sha256={'1'*64!r}, policy_sha256={'2'*64!r},
            repo='cainstudio/cain-42-rsi-x', commit='deadbeef', generation=1, parent_generation=0,
            execution_id=sys.argv[1], consumed_by='proc')
        print('CONSUMED')
    except AuthorizationError as e:
        print('REJECTED:'+str(e))
    """)
    p1 = subprocess.Popen([sys.executable, '-c', worker, 'exec-a'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    p2 = subprocess.Popen([sys.executable, '-c', worker, 'exec-b'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    o1, e1 = p1.communicate(timeout=30)
    o2, e2 = p2.communicate(timeout=30)
    outs = [o1.strip(), o2.strip()]
    assert outs.count('CONSUMED') == 1, outs
    assert any(s.startswith('REJECTED:') for s in outs), outs
