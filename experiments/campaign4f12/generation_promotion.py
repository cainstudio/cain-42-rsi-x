"""Real protected state-mutation operation: record a generation promotion/rejection decision.
Mutates persistent lineage state (JSON ledger file) only after durable auth consumption.
"""
from __future__ import annotations
import json, hashlib, os
from pathlib import Path
from typing import Dict, Any

def _sha256_bytes(b: bytes) -> str: return hashlib.sha256(b).hexdigest()

def load_state(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {"schema":"rsix.generation_promotion_ledger.v1","promotions":[],"rejections":[]}
    return json.loads(path.read_text())

def save_state_atomic(path: Path, state: Dict[str, Any]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = json.dumps(state, indent=2, ensure_ascii=False) + "\n"
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(data)
    os.replace(str(tmp), str(path))
    return _sha256_bytes(data.encode())

def record_generation_decision(*, ledger, auth_id: str, experiment_id: str, operation: str, config_hash: str, source_commit: str,
                               state_path: str, generation: int, candidate_id: str, decision: str, evidence: Dict[str, Any],
                               now_utc: float, consumer: str = 'promotion_gate') -> Dict[str, Any]:
    """Protected operation. Mutates persistent promotion ledger only after durable auth consumption."""
    if decision not in ('promote','reject'):
        return {'ok':False,'mutated':False,'error':'invalid_decision'}
    res = ledger.consume(auth_id, experiment_id=experiment_id, operation=operation, config_hash=config_hash, source_commit=source_commit, now_utc=now_utc, consumer=consumer)
    if not res.get('ok'):
        return {'ok':False,'mutated':False,'error':res.get('error')}
    sp = Path(state_path)
    before = sp.read_bytes() if sp.exists() else b''
    before_hash = _sha256_bytes(before)
    state = load_state(sp)
    key = {'generation':generation,'candidate_id':candidate_id,'decision':decision}
    existing = state['promotions'] + state['rejections']
    if any({'generation':r['generation'],'candidate_id':r['candidate_id'],'decision':r['decision']}==key for r in existing):
        return {'ok':False,'mutated':False,'error':'duplicate_decision_record','before_hash':before_hash}
    rec = {'generation':generation,'candidate_id':candidate_id,'decision':decision,'evidence':evidence,'auth_id':auth_id,'experiment_id':experiment_id,'source_commit':source_commit,'config_hash':config_hash}
    if decision == 'promote':
        state['promotions'].append(rec)
    else:
        state['rejections'].append(rec)
    after_hash = save_state_atomic(sp, state)
    return {'ok':True,'mutated':True,'before_hash':before_hash,'after_hash':after_hash,'state_path':str(sp)}
