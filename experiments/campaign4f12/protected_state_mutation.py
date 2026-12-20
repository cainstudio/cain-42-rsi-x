"""Real state-mutation operation protected by operation-level ledger auth.
Target: write/replace a promotion record (persistent state change).
Fail-closed: no/invalid/replayed/mismatched => no state change.
"""
from __future__ import annotations
import hashlib, json, os, time
from pathlib import Path
from auth_ledger import AuthLedger

def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else "MISSING"

def promote_candidate(*, promotion_file: Path, candidate: dict, auth_id: str, ledger: AuthLedger,
                      experiment_id: str, config_hash: str, source_commit: str, now_utc: float|None=None) -> dict:
    before_hash = sha256_file(promotion_file)
    # operation-level check + durable single-use consume BEFORE mutation
    res = ledger.consume(auth_id, experiment_id=experiment_id, operation='promote_candidate',
                         config_hash=config_hash, source_commit=source_commit, now_utc=now_utc, consumer='promote_candidate')
    if not res.get('ok'):
        return {'ok':False,'error':res.get('error'),'state_changed':False,'before_hash':before_hash,'after_hash':sha256_file(promotion_file)}
    # mutate only after auth consumed
    promotion_file.parent.mkdir(parents=True, exist_ok=True)
    tmp = promotion_file.with_suffix('.tmp')
    payload = {'candidate':candidate,'authorized_auth_id':auth_id,'ts':time.time() if now_utc is None else now_utc}
    tmp.write_text(json.dumps(payload, indent=2)+'\n')
    os.replace(tmp, promotion_file)
    after_hash = sha256_file(promotion_file)
    return {'ok':True,'state_changed':before_hash!=after_hash,'before_hash':before_hash,'after_hash':after_hash}
