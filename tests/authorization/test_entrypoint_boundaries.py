import json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite


def test_direct_evaluate_mechanism_program_requires_auth(monkeypatch, tmp_path):
    monkeypatch.setenv('RSIX_ENFORCE_AUTHORIZATION','1')
    monkeypatch.delenv('RSIX_LOCAL_DEV_AUTOAUTH', raising=False)
    mech={'id':'p1','kind':'program','code':'def choose_arm(n_arms,budget,pull,rng):\n    pull(0)\n    return 0\n'}
    tasks=make_task_suite('ep','dev',per_domain=1,budget=8)
    res=evaluate_mechanism(mech,tasks,[1], evaluator_commit='deadbeef')
    assert any('authorization_denied' in str(e) for e in res.get('failure_reasons',[]))


def test_worker_cli_is_execution_only_no_adoption_side_effect(tmp_path):
    # worker takes JSON on stdin and writes JSON on stdout; it does not create adoption/auth ledgers.
    worker = ROOT/'improver/invention_engine/worker.py'
    payload = {"code":"def choose_arm(n_arms,budget,pull,rng):\n    pull(0)\n    return 0\n","mechanism_id":"p1","seed":1,"timeout_s":1.0,
               "tasks":[{"uid":"t1","domain":"REPAIR","n":3,"qualities":[0.1,0.9,0.2],"noise":0.1,"budget":3}]}
    p=subprocess.run([sys.executable, str(worker)], input=json.dumps(payload), text=True, capture_output=True)
    assert p.returncode in (0,1)
    # no ledger files created in cwd
    assert not list(Path('.').glob('*.sqlite3'))
    # output is JSON
    if p.stdout.strip():
        json.loads(p.stdout)
