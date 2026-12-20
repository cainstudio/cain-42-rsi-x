#!/usr/bin/env python3
"""Universal execution boundary (fail-closed).
All protected execution paths must call enforce() before any compute/state mutation.
No permissive default. No self-authorization.
"""
from __future__ import annotations
import json, hashlib, hmac, os, time, sys
from pathlib import Path

TRUSTED_KEY_PATH = os.environ.get('CAIN42_TRUSTED_AUTH_KEY_PATH','/etc/cain42_auth.key')
REVOCATION_LIST = os.environ.get('CAIN42_AUTH_REVOCATION_LIST','/etc/cain42_auth_revocations.json')

def _canon(obj): return json.dumps(obj, sort_keys=True, separators=(',',':')).encode()

def _sha256_file(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def _load_key(path=TRUSTED_KEY_PATH):
    p=Path(path)
    if not p.exists(): raise PermissionError(f'trusted auth key not found: {path}')
    b=p.read_bytes().strip()
    if len(b) < 16: raise PermissionError('trusted auth key too short')
    return b

def _load_revocations(path=REVOCATION_LIST):
    p=Path(path)
    if not p.exists(): return set()
    return set(json.loads(p.read_text()).get('revoked_auth_ids',[]))

def verify_signature(record, key):
    body={k:v for k,v in record.items() if k!='signature'}
    expected=hmac.new(key,_canon(body),hashlib.sha256).hexdigest()
    return hmac.compare_digest(str(record.get('signature','')), expected)

def enforce(*, auth_record_path: str, experiment_id: str, prereg_path: str, config_path: str,
            requested_budget: float, operation: str, runner_id: str, now_utc: float|None=None):
    """Fail-closed. Raises PermissionError/ValueError on any failure."""
    p=Path(auth_record_path)
    if not p.exists(): raise PermissionError('missing_authorization_record')
    rec=json.loads(p.read_text())
    required=['auth_id','experiment_id','prereg_sha256','config_sha256','max_budget','expires_utc_epoch','external_approver','scope','signature','runner_id','operation']
    missing=[k for k in required if k not in rec]
    if missing: raise PermissionError(f'missing_fields:{missing}')
    if rec.get('external_approver') in ('','agent','self','research_agent'): raise PermissionError('self_or_invalid_approver')
    if rec.get('self_authorized') is True: raise PermissionError('self_authorization_forbidden')
    if rec['experiment_id'] != experiment_id: raise PermissionError('experiment_mismatch')
    if rec['runner_id'] != runner_id: raise PermissionError('runner_identity_mismatch')
    if rec['operation'] != operation: raise PermissionError('operation_scope_mismatch')
    if rec['scope'] not in ('DEVELOPMENT','CONFIRMATORY','VERIFICATION','PROMOTION','INHERITANCE'):
        raise PermissionError('invalid_scope')
    # bind hashes
    if rec['prereg_sha256'] != _sha256_file(prereg_path): raise PermissionError('prereg_hash_mismatch')
    if rec['config_sha256'] != _sha256_file(config_path): raise PermissionError('config_hash_mismatch')
    if float(requested_budget) > float(rec['max_budget']): raise PermissionError('budget_exceeds_authorized')
    now = time.time() if now_utc is None else now_utc
    if now > float(rec['expires_utc_epoch']): raise PermissionError('expired')
    if rec['auth_id'] in _load_revocations(): raise PermissionError('revoked')
    key=_load_key()  # fails closed if missing
    if not verify_signature(rec,key): raise PermissionError('invalid_signature')
    return {'ok':True,'auth_id':rec['auth_id'],'scope':rec['scope'],'operation':rec['operation']}

def enforce_cli():
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('--auth', required=True)
    ap.add_argument('--experiment', required=True)
    ap.add_argument('--prereg', required=True)
    ap.add_argument('--config', required=True)
    ap.add_argument('--budget', type=float, required=True)
    ap.add_argument('--operation', required=True)
    ap.add_argument('--runner-id', required=True)
    ap.add_argument('--now-utc', type=float, default=None)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--', dest='cmd', nargs='*')
    args, cmd = ap.parse_known_args()
    # handle -- separator
    if cmd and cmd[0]=='--': cmd=cmd[1:]
    try:
        res=enforce(auth_record_path=args.auth, experiment_id=args.experiment, prereg_path=args.prereg,
                    config_path=args.config, requested_budget=args.budget, operation=args.operation,
                    runner_id=args.runner_id, now_utc=args.now_utc)
    except Exception as e:
        print(json.dumps({'ok':False,'executed':False,'error':str(e)}))
        sys.exit(2)
    if args.dry_run or not cmd:
        print(json.dumps({**res,'executed':False,'dry_run':True}))
        return
    import subprocess
    r=subprocess.run(cmd)
    sys.exit(r.returncode)

if __name__=='__main__':
    enforce_cli()
