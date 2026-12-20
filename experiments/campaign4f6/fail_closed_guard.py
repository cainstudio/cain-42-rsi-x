#!/usr/bin/env python3
"""Fail-closed execution guard for CAIN-42 runners.
NO permissive development default. Missing/invalid/unverifiable auth => DENY before compute.
"""
from __future__ import annotations
import json, hashlib, hmac, os, sys, time
from pathlib import Path

TRUSTED_KEY_PATH = os.environ.get('CAIN42_TRUSTED_AUTH_KEY_PATH','/etc/cain42_auth.key')
REVOCATION_LIST = os.environ.get('CAIN42_AUTH_REVOCATION_LIST','/etc/cain42_auth_revocations.json')

class AuthorizationDenied(SystemExit):
    pass

def _deny(reason, **kw):
    payload={'ok':False,'error':reason,'executed':False, **kw}
    print(json.dumps(payload), file=sys.stderr)
    raise AuthorizationDenied(2)

def _canon(obj): return json.dumps(obj, sort_keys=True, separators=(',',':')).encode()
def _sha256_file(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def _load_key():
    p=Path(TRUSTED_KEY_PATH)
    if not p.exists(): _deny('trusted_auth_key_not_found_fail_closed', path=str(p))
    b=p.read_bytes().strip()
    if len(b)<16: _deny('trusted_auth_key_too_short')
    return b
def _load_revocations():
    p=Path(REVOCATION_LIST)
    if not p.exists(): return set()
    try:
        return set(json.loads(p.read_text()).get('revoked_auth_ids',[]))
    except Exception:
        _deny('revocation_list_unreadable_fail_closed')
def _verify_sig(rec,key):
    body={k:v for k,v in rec.items() if k!='signature'}
    expected=hmac.new(key,_canon(body),hashlib.sha256).hexdigest()
    return hmac.compare_digest(str(rec.get('signature','')), expected)

def enforce(*, runner_id:str, experiment_id:str, mode:str, auth_record_path:str, prereg_path:str='', config_path:str='', requested_budget:float=0.0, now_utc:float|None=None):
    mode=(mode or '').lower()
    allowed_modes={'development','dry_run','confirmatory','promotion','inheritance','state_mutation','baseline_modification'}
    if mode not in allowed_modes: _deny('unknown_mode_fail_closed', mode=mode)
    # NO permissive default: all modes require auth
    if not auth_record_path: _deny('AUTHORIZATION_REQUIRED_NO_PERMISSIVE_DEFAULT', mode=mode, runner_id=runner_id)
    p=Path(auth_record_path)
    if not p.exists(): _deny('missing_authorization_record', path=str(p))
    try:
        rec=json.loads(p.read_text())
    except Exception:
        _deny('malformed_authorization_record')
    required=['auth_id','experiment_id','prereg_sha256','config_sha256','max_budget','expires_utc_epoch','external_approver','scope','signature','runner_id','operation']
    missing=[k for k in required if k not in rec]
    if missing: _deny('missing_fields', missing=missing)
    if rec.get('self_authorized') is True: _deny('self_authorization_forbidden')
    if rec.get('external_approver') in ('','agent','self','research_agent'): _deny('invalid_approver')
    if rec.get('experiment_id') != experiment_id: _deny('experiment_mismatch')
    if rec.get('runner_id') != runner_id: _deny('runner_identity_mismatch')
    if rec.get('operation') != mode and rec.get('scope') != mode: _deny('operation_or_scope_mismatch', mode=mode, scope=rec.get('scope'), operation=rec.get('operation'))
    # scope/mode binding
    scopes=rec.get('scope')
    scopes=scopes if isinstance(scopes,list) else [scopes]
    if mode not in scopes and rec.get('operation')!=mode: _deny('scope_mismatch', mode=mode, scopes=scopes)
    # bind hashes when provided
    if prereg_path:
        if not Path(prereg_path).exists(): _deny('prereg_not_found')
        if rec.get('prereg_sha256') != _sha256_file(prereg_path): _deny('prereg_hash_mismatch')
    if config_path:
        if not Path(config_path).exists(): _deny('config_not_found')
        if rec.get('config_sha256') != _sha256_file(config_path): _deny('config_hash_mismatch')
    if float(requested_budget) > float(rec.get('max_budget',0)): _deny('budget_exceeds_authorized')
    now = time.time() if now_utc is None else float(now_utc)
    if now > float(rec.get('expires_utc_epoch',0)): _deny('expired')
    if rec.get('auth_id') in _load_revocations(): _deny('revoked')
    key=_load_key()
    if not _verify_sig(rec,key): _deny('invalid_signature')
    return {'ok':True,'auth_id':rec.get('auth_id'),'mode':mode,'runner_id':runner_id}

def guard_cli_runner(runner_id:str, experiment_id_default:str=''):
    """Call at runner entrypoint before any compute."""
    import argparse
    ap=argparse.ArgumentParser(add_help=False)
    ap.add_argument('--execution-mode', default='development')
    ap.add_argument('--experiment-id', default=experiment_id_default or runner_id)
    ap.add_argument('--auth-record', default=os.environ.get('CAIN42_AUTH_RECORD',''))
    ap.add_argument('--prereg', default='')
    ap.add_argument('--config-hash-file', default='')
    ap.add_argument('--requested-budget', type=float, default=0.0)
    ap.add_argument('--auth-now-utc', type=float, default=None)
    known,_ = ap.parse_known_args()
    return enforce(runner_id=runner_id, experiment_id=known.experiment_id, mode=known.execution_mode,
                   auth_record_path=known.auth_record, prereg_path=known.prereg, config_path=known.config_hash_file,
                   requested_budget=known.requested_budget, now_utc=known.auth_now_utc)
