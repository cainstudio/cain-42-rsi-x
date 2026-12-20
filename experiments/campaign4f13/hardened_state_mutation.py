"""Hardened boundary: does NOT accept caller-controlled ledger object or unsigned auth.
Requires: ledger_path + trusted HMAC key (env CAIN42_TRUSTED_AUTH_KEY_PATH) + signed auth record.
Fail-closed on missing key/signature/mismatch.
"""
from __future__ import annotations
import hashlib, hmac, json, os, time
from pathlib import Path
from importlib.machinery import SourceFileLoader
# load ledger prototype by path
_ledger_mod = SourceFileLoader('auth_ledger_4f12', str(Path(__file__).resolve().parents[1]/'campaign4f12'/'auth_ledger.py')).load_module()
AuthLedger = _ledger_mod.AuthLedger

def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "MISSING"
def _canon(obj): return json.dumps(obj, sort_keys=True, separators=(',',':')).encode()
def sign_record(rec: dict, key: bytes) -> str:
    body={k:v for k,v in rec.items() if k!='signature'}
    return hmac.new(key,_canon(body),hashlib.sha256).hexdigest()
def verify_record(rec: dict, key: bytes) -> bool:
    sig=rec.get('signature',''); return hmac.compare_digest(sig, sign_record(rec,key))

def promote_candidate_hardened(*, promotion_file: Path, candidate: dict, auth_record: dict, ledger_path: str,
                                experiment_id: str, config_hash: str, source_commit: str, now_utc: float|None=None,
                                key_path: str|None=None) -> dict:
    before_hash = sha256_file(promotion_file)
    key_path = key_path or os.environ.get('CAIN42_TRUSTED_AUTH_KEY_PATH','/etc/cain42_auth.key')
    kp=Path(key_path)
    if not kp.exists():
        return {'ok':False,'error':'trusted_key_missing_fail_closed','state_changed':False,'before_hash':before_hash,'after_hash':sha256_file(promotion_file)}
    key=kp.read_bytes().strip()
    if not verify_record(auth_record, key):
        return {'ok':False,'error':'invalid_signature_fail_closed','state_changed':False,'before_hash':before_hash,'after_hash':sha256_file(promotion_file)}
    # bind fields
    for field,val in [('experiment_id',experiment_id),('operation','promote_candidate'),('config_hash',config_hash),('source_commit',source_commit)]:
        if auth_record.get(field) != val:
            return {'ok':False,'error':f'binding_mismatch:{field}','state_changed':False,'before_hash':before_hash,'after_hash':sha256_file(promotion_file)}
    ledger = AuthLedger(ledger_path)  # boundary opens ledger; caller does not supply object
    res = ledger.consume(auth_record['auth_id'], experiment_id=experiment_id, operation='promote_candidate',
                         config_hash=config_hash, source_commit=source_commit, now_utc=now_utc, consumer='promote_candidate_hardened')
    if not res.get('ok'):
        return {'ok':False,'error':res.get('error'),'state_changed':False,'before_hash':before_hash,'after_hash':sha256_file(promotion_file)}
    promotion_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = promotion_file.with_suffix('.tmp')
    payload = {'candidate':candidate,'authorized_auth_id':auth_record.get('auth_id'),'ts':time.time() if now_utc is None else now_utc}
    tmp.write_text(json.dumps(payload, indent=2)+'\n')
    os.replace(tmp, promotion_file)
    return {'ok':True,'state_changed':True,'before_hash':before_hash,'after_hash':sha256_file(promotion_file)}
