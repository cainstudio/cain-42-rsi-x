import json, hashlib, os
from pathlib import Path
from auth_trust import load_trusted_key, verify_record, TrustedLedger

def _sha256_bytes(b: bytes) -> str: return hashlib.sha256(b).hexdigest()

def record_generation_decision_hardened(*, auth_record: dict, experiment_id: str, operation: str, config_hash: str, source_commit: str,
                                        state_path: str, generation: int, candidate_id: str, decision: str, evidence: dict, now_utc: float, consumer: str='promotion_gate'):
    # 1) verify signature against trusted key (not caller-supplied ledger)
    key, key_path = load_trusted_key()
    if not verify_record(auth_record, key):
        return {'ok':False,'mutated':False,'error':'invalid_signature'}
    # 2) consume in trusted ledger (trusted path, not caller object)
    ledger = TrustedLedger()  # path from trusted env/default
    res = ledger.consume_verified(auth_record, expected_operation=operation, expected_experiment_id=experiment_id,
                                  expected_config_hash=config_hash, expected_source_commit=source_commit,
                                  expected_target_state=state_path, now_utc=now_utc, consumer=consumer)
    if not res.get('ok'):
        return {'ok':False,'mutated':False,'error':res.get('error')}
    # 3) mutate only after successful consume
    if decision not in ('promote','reject'): return {'ok':False,'mutated':False,'error':'invalid_decision'}
    sp=Path(state_path)
    before = sp.read_bytes() if sp.exists() else b''
    before_hash=_sha256_bytes(before)
    state = json.loads(sp.read_text()) if sp.exists() else {"schema":"rsix.generation_promotion_ledger.v1","promotions":[],"rejections":[]}
    keyrec={'generation':generation,'candidate_id':candidate_id,'decision':decision}
    existing=state['promotions']+state['rejections']
    if any({'generation':r['generation'],'candidate_id':r['candidate_id'],'decision':r['decision']}==keyrec for r in existing):
        return {'ok':False,'mutated':False,'error':'duplicate_decision_record','before_hash':before_hash}
    rec={'generation':generation,'candidate_id':candidate_id,'decision':decision,'evidence':evidence,'auth_id':auth_record.get('auth_id'),'experiment_id':experiment_id,'source_commit':source_commit,'config_hash':config_hash}
    state['promotions' if decision=='promote' else 'rejections'].append(rec)
    data=json.dumps(state,indent=2,ensure_ascii=False)+"\n"
    tmp=sp.with_suffix('.tmp'); sp.parent.mkdir(parents=True,exist_ok=True); tmp.write_text(data); os.replace(str(tmp),str(sp))
    return {'ok':True,'mutated':True,'before_hash':before_hash,'after_hash':_sha256_bytes(data.encode())}
