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

def _cli():
    import argparse, os, sys
    # add auth_ledger path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'campaign4f10'))
    from auth_ledger import AuthLedger
    ap=argparse.ArgumentParser()
    ap.add_argument('--ledger-db', required=True)
    ap.add_argument('--auth-id', required=True)
    ap.add_argument('--experiment-id', required=True)
    ap.add_argument('--operation', default='promote')
    ap.add_argument('--config-hash', required=True)
    ap.add_argument('--source-commit', required=True)
    ap.add_argument('--state-path', required=True)
    ap.add_argument('--generation', type=int, required=True)
    ap.add_argument('--candidate-id', required=True)
    ap.add_argument('--decision', choices=['promote','reject'], required=True)
    ap.add_argument('--evidence-json', default='{}')
    ap.add_argument('--now-utc', type=float, required=True)
    args=ap.parse_args()
    ledger=AuthLedger(args.ledger_db)
    r=record_generation_decision(ledger=ledger, auth_id=args.auth_id, experiment_id=args.experiment_id, operation=args.operation, config_hash=args.config_hash, source_commit=args.source_commit, state_path=args.state_path, generation=args.generation, candidate_id=args.candidate_id, decision=args.decision, evidence=json.loads(args.evidence_json), now_utc=args.now_utc)
    print(json.dumps(r))
    raise SystemExit(0 if r.get('ok') else 2)

if __name__=='__main__':
    _cli()
