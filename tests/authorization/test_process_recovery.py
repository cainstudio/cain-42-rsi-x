import subprocess, sys, textwrap, json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_restart_after_consumption_blocks_replay(tmp_path):
    db = tmp_path / "auth.db"
    auth_json = tmp_path / "auth.json"
    prep = textwrap.dedent(f"""
    import json, sys
    sys.path.insert(0,{str(ROOT)!r})
    from improver.governance.authorization import AuthorizationLedger, issue_authorization
    auth = issue_authorization(issued_by='local-dev', action='EXECUTE_PROGRAM_CANDIDATE',
        candidate_id='cand1', candidate_code_sha256={'0'*64!r}, task_spec_sha256={'1'*64!r}, policy_sha256={'2'*64!r},
        repo='cainstudio/cain-42-rsi-x', commit='deadbeef', generation=1, parent_generation=0, ttl_seconds=3600)
    ledger = AuthorizationLedger({str(db)!r}); ledger.register(auth)
    ledger.consume(auth, action='EXECUTE_PROGRAM_CANDIDATE', candidate_id='cand1', candidate_code_sha256={'0'*64!r},
        task_spec_sha256={'1'*64!r}, policy_sha256={'2'*64!r}, repo='cainstudio/cain-42-rsi-x', commit='deadbeef',
        generation=1, parent_generation=0, execution_id='exec-1', consumed_by='proc1')
    open({str(auth_json)!r},'w').write(json.dumps(auth))
    print('ok')
    """)
    r = subprocess.run([sys.executable,'-c',prep], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout+r.stderr
    # "restart" = new process reads same DB
    check = textwrap.dedent(f"""
    import json, sys
    sys.path.insert(0,{str(ROOT)!r})
    from improver.governance.authorization import AuthorizationLedger, AuthorizationError
    auth=json.load(open({str(auth_json)!r}))
    ledger=AuthorizationLedger({str(db)!r})
    try:
        ledger.consume(auth, action='EXECUTE_PROGRAM_CANDIDATE', candidate_id='cand1', candidate_code_sha256={'0'*64!r},
            task_spec_sha256={'1'*64!r}, policy_sha256={'2'*64!r}, repo='cainstudio/cain-42-rsi-x', commit='deadbeef',
            generation=1, parent_generation=0, execution_id='exec-2', consumed_by='proc2')
        print('CONSUMED')
    except AuthorizationError as e:
        print('REJECTED')
    """)
    r2 = subprocess.run([sys.executable,'-c',check], capture_output=True, text=True)
    assert r2.returncode == 0, r2.stdout+r2.stderr
    assert 'REJECTED' in r2.stdout


def test_corrupted_ledger_file_fails_closed(tmp_path):
    db = tmp_path / "auth.db"
    db.write_bytes(b"not a sqlite db")
    code = textwrap.dedent(f"""
    import sys
    sys.path.insert(0,{str(ROOT)!r})
    from improver.governance.authorization import AuthorizationLedger
    try:
        AuthorizationLedger({str(db)!r})
        print('OPENED')
    except Exception:
        print('ERROR')
    """)
    r = subprocess.run([sys.executable,'-c',code], capture_output=True, text=True)
    # Should error (fail closed), not silently open/ignore
    assert 'ERROR' in r.stdout or r.returncode != 0
