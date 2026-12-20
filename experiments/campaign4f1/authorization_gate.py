#!/usr/bin/env python3
"""Execution-boundary authorization gate (fail-closed).
NOT a JSON "authorized:true" check. Requires:
- auth record matching experiment_id, prereg_sha256, config_sha256, max_budget
- not expired, not revoked
- HMAC-SHA256 signature verified against key from TRUSTED_AUTH_KEY_PATH (outside repo)
- external_approver != 'agent' and non-empty
The agent must not have access to the trusted key; without it execution is blocked.
Threat model/limits documented in AUTHORIZATION_SECURITY_REPORT.md.
"""
from __future__ import annotations
import hashlib, hmac, json, os, time
from pathlib import Path

TRUSTED_KEY_PATH = os.environ.get('CAIN42_TRUSTED_AUTH_KEY_PATH','/etc/cain42_auth.key')
REVOCATION_LIST = os.environ.get('CAIN42_AUTH_REVOCATION_LIST','/etc/cain42_auth_revocations.json')

def _canon(obj): return json.dumps(obj, sort_keys=True, separators=(',',':')).encode()

def sign_record(record: dict, key: bytes) -> str:
    body = {k:v for k,v in record.items() if k!='signature'}
    return hmac.new(key, _canon(body), hashlib.sha256).hexdigest()

def verify_record(record: dict, key: bytes) -> bool:
    sig = record.get('signature','')
    expected = sign_record(record, key)
    return hmac.compare_digest(sig, expected)

def load_key(path: str = TRUSTED_KEY_PATH) -> bytes:
    p=Path(path)
    if not p.exists():
        raise PermissionError(f"trusted auth key not found: {path} (execution blocked)")
    b=p.read_bytes().strip()
    if len(b) < 16:
        raise PermissionError("trusted auth key too short")
    return b

def load_revocations(path: str = REVOCATION_LIST) -> set:
    p=Path(path)
    if not p.exists(): return set()
    data=json.loads(p.read_text())
    return set(data.get('revoked_auth_ids',[]))

def authorize(record: dict, *, experiment_id: str, prereg_sha256: str, config_sha256: str,
              requested_budget: float, now: float | None = None) -> dict:
    now = time.time() if now is None else now
    errs=[]
    # required fields
    for f in ['auth_id','experiment_id','prereg_sha256','config_sha256','max_budget','expires_utc_epoch','external_approver','scope','signature']:
        if f not in record: errs.append(f'missing:{f}')
    if errs: return {'ok':False,'errors':errs}
    if record['external_approver'] in ('', 'agent', 'self', 'research_agent'):
        errs.append('self_or_invalid_approver')
    if record['experiment_id'] != experiment_id: errs.append('experiment_mismatch')
    if record['prereg_sha256'] != prereg_sha256: errs.append('prereg_hash_mismatch')
    if record['config_sha256'] != config_sha256: errs.append('config_hash_mismatch')
    if float(requested_budget) > float(record['max_budget']): errs.append('budget_exceeds_authorized')
    if now > float(record['expires_utc_epoch']): errs.append('expired')
    if record['auth_id'] in load_revocations(): errs.append('revoked')
    # signature verification requires trusted key (outside repo) - execution boundary
    try:
        key = load_key()
    except PermissionError as e:
        errs.append(str(e))
        return {'ok':False,'errors':errs}
    if not verify_record(record, key): errs.append('invalid_signature')
    return {'ok':len(errs)==0,'errors':errs,'auth_id':record.get('auth_id')}
