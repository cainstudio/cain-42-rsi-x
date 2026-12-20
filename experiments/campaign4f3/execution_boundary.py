"""Universal execution boundary (application-level). Fail-closed.
All protected runners must call guard() before doing work.
Modes:
- development: allowed (logged), no confirmatory/promotion/inheritance.
- confirmatory/promotion/inheritance/state_mutation: requires valid auth record verified by canonical gate.
This is NOT OS isolation; it is an application boundary. Documented limits apply.
"""
from __future__ import annotations
import argparse, json, os, sys, hashlib
from pathlib import Path

CANONICAL_GATE = Path(__file__).resolve().parents[1] / 'campaign4f1' / 'authorization_gate.py'
# import canonical gate
import importlib.util, types
_spec = importlib.util.spec_from_file_location('c4f1_authorization_gate', str(CANONICAL_GATE))
_mod = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_mod)  # type: ignore
authorize = _mod.authorize

PROTECTED_MODES = {'confirmatory','promotion','inheritance','state_mutation','baseline_modification'}

def sha256_file(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def guard(*, mode: str, experiment_id: str, prereg_path: str = '', config_path: str = '', requested_budget: float = 0.0,
          auth_record_path: str = '', now: float | None = None, runner_id: str = '') -> dict:
    mode = (mode or 'development').lower()
    allowed = PROTECTED_MODES | {'development','dry_run'}
    if mode not in allowed:
        raise SystemExit(json.dumps({'ok':False,'error':'unknown_mode_fail_closed','mode':mode}))
    # FAIL-CLOSED: all execution requires a valid authorization record (including development).
    # No permissive default. Missing/malformed/invalid auth => reject before execution.
    if not auth_record_path:
        raise SystemExit(json.dumps({'ok':False,'error':'AUTHORIZATION_REQUIRED_FAIL_CLOSED','mode':mode}))
    if not prereg_path or not config_path:
        raise SystemExit(json.dumps({'ok':False,'error':'protected_mode_requires_prereg_and_config_hash_binding','mode':mode}))
    rec = json.loads(Path(auth_record_path).read_text())
    res = authorize(rec, experiment_id=experiment_id, prereg_sha256=sha256_file(prereg_path), config_sha256=sha256_file(config_path),
                    requested_budget=requested_budget, now=now)
    if not res.get('ok'):
        raise SystemExit(json.dumps({'ok':False,'error':'AUTHORIZATION_DENIED','mode':mode,'details':res}))
    # scope check
    allowed_scopes = rec.get('scope')
    scopes = allowed_scopes if isinstance(allowed_scopes, list) else [allowed_scopes]
    if mode not in scopes:
        raise SystemExit(json.dumps({'ok':False,'error':'SCOPE_MISMATCH','mode':mode,'allowed':scopes}))
    return {'ok':True,'mode':mode,'authorized':True,'auth_id':res.get('auth_id')}
    # protected mode
    if not prereg_path or not config_path:
        raise SystemExit(json.dumps({'ok':False,'error':'protected_mode_requires_prereg_and_config_hash_binding'}))
    if not auth_record_path:
        raise SystemExit(json.dumps({'ok':False,'error':'AUTHORIZATION_REQUIRED','mode':mode}))
    rec = json.loads(Path(auth_record_path).read_text())
    res = authorize(rec, experiment_id=experiment_id, prereg_sha256=sha256_file(prereg_path), config_sha256=sha256_file(config_path),
                    requested_budget=requested_budget, now=now)
    if not res.get('ok'):
        raise SystemExit(json.dumps({'ok':False,'error':'AUTHORIZATION_DENIED','mode':mode,'details':res}))
    # scope check
    allowed = rec.get('scope')
    scopes = allowed if isinstance(allowed, list) else [allowed]
    if mode not in scopes:
        raise SystemExit(json.dumps({'ok':False,'error':'SCOPE_MISMATCH','mode':mode,'allowed':scopes}))
    return {'ok':True,'mode':mode,'authorized':True,'auth_id':res.get('auth_id')}

def add_auth_args(ap: argparse.ArgumentParser):
    ap.add_argument('--execution-mode', default='development', choices=['development','dry_run','confirmatory','promotion','inheritance','state_mutation','baseline_modification'])
    ap.add_argument('--experiment-id', default='')
    ap.add_argument('--auth-record', default='')
    ap.add_argument('--prereg', default='')
    ap.add_argument('--config-hash-file', default='')
    ap.add_argument('--requested-budget', type=float, default=0.0)
    ap.add_argument('--auth-now', type=float, default=None)
    return ap
