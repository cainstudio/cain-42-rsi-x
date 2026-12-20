import json, os
from pathlib import Path
from auth_ledger import AuthLedger

def promote_candidate(*, ledger:AuthLedger, auth_id:str, experiment_id:str, operation:str, config_hash:str, source_commit:str, state_path:str, candidate_id:str, now_utc:float, consumer:str='runner'):
    """Protected state mutation: only mutates state after successful ledger consumption."""
    res = ledger.consume(auth_id, experiment_id=experiment_id, operation=operation, config_hash=config_hash, source_commit=source_commit, now_utc=now_utc, consumer=consumer)
    if not res.get('ok'):
        return {'ok':False,'mutated':False,'error':res.get('error')}
    state = json.loads(Path(state_path).read_text()) if Path(state_path).exists() else {'promoted':[]}
    if candidate_id in state['promoted']:
        return {'ok':False,'mutated':False,'error':'already_promoted'}
    state['promoted'].append(candidate_id)
    Path(state_path).write_text(json.dumps(state,sort_keys=True))
    return {'ok':True,'mutated':True,'state':state}
