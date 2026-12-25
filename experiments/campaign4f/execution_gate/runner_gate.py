#!/usr/bin/env python3
"""Execution-boundary authorization gate (fail-closed).
Does NOT self-authorize. Requires an explicit authorization record.
This is a minimal enforcement boundary, not a full production IAM system.
"""
import json, hashlib, sys, os, subprocess, datetime
from pathlib import Path

def sha256_file(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def load_json(p): return json.loads(Path(p).read_text())

def fail(msg, code=2):
    print(json.dumps({'ok':False,'executed':False,'error':msg}, indent=2))
    sys.exit(code)

def main():
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('--auth', required=True, help='authorization record JSON')
    ap.add_argument('--experiment', required=True)
    ap.add_argument('--prereg', required=True)
    ap.add_argument('--config', required=True)
    ap.add_argument('--command', nargs='+', required=True, help='command to run after gate passes')
    ap.add_argument('--max-budget-units', type=int, required=True)
    ap.add_argument('--now-utc', default=None, help='override time for tests (ISO8601 Z)')
    ap.add_argument('--dry-run', action='store_true')
    args=ap.parse_args()

    auth_path=Path(args.auth)
    if not auth_path.exists(): fail('missing_authorization_record')
    auth=load_json(auth_path)

    # required fields
    for k in ['experiment_id','prereg_sha256','config_sha256','max_budget_units','authorized_scope','expires_utc','revoked','issued_by']:
        if k not in auth: fail(f'missing_field:{k}')
    if auth.get('self_authorized') is True: fail('self_authorization_forbidden')
    if auth.get('issued_by') in (None,'','agent','self'): fail('invalid_issuer')
    if auth['revoked'] is True: fail('authorization_revoked')
    if auth['experiment_id'] != args.experiment: fail('experiment_mismatch')
    if auth['authorized_scope'] != 'CONFIRMATORY': fail('scope_not_confirmatory')
    # bind prereg/config
    prereg_hash=sha256_file(args.prereg)
    config_hash=sha256_file(args.config)
    if auth['prereg_sha256'] != prereg_hash: fail('prereg_hash_mismatch')
    if auth['config_sha256'] != config_hash: fail('config_hash_mismatch')
    # budget
    if args.max_budget_units > int(auth['max_budget_units']): fail('budget_exceeds_authorization')
    # expiry
    now = datetime.datetime.fromisoformat(args.now_utc.replace('Z','+00:00')) if args.now_utc else datetime.datetime.now(datetime.timezone.utc)
    exp = datetime.datetime.fromisoformat(str(auth['expires_utc']).replace('Z','+00:00'))
    if now >= exp: fail('authorization_expired')

    # passed gate
    if args.dry_run:
        print(json.dumps({'ok':True,'executed':False,'gate':'PASSED_DRY_RUN','experiment':args.experiment,'prereg_sha256':prereg_hash,'config_sha256':config_hash}, indent=2))
        return
    # execute
    r=subprocess.run(args.command)
    print(json.dumps({'ok':r.returncode==0,'executed':True,'gate':'PASSED','returncode':r.returncode}, indent=2))
    sys.exit(r.returncode)

if __name__=='__main__':
    main()
