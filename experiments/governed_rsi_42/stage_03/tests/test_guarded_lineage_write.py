import json, os, sys, tempfile, hashlib, subprocess
from pathlib import Path
# test the guarded_write_json operation (real function used by run_rsix integration)
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from guarded_mutation import guarded_write_json
sys.path.insert(0,str(Path(__file__).resolve().parents[4]/'experiments/campaign4f10'))
from auth_ledger import AuthLedger
from pathlib import Path as P

def sign(record, key):
    import hmac,hashlib
    body={k:v for k,v in record.items() if k!='signature'}
    record['signature']=hmac.new(key,json.dumps(body,sort_keys=True,separators=(',',':')).encode(),hashlib.sha256).hexdigest()
    return record

def main():
    results=[]
    with tempfile.TemporaryDirectory() as td:
        td=P(td)
        key=b'0123456789abcdef0123456789abcdef'
        keyp=td/'key'; keyp.write_bytes(key)
        db=str(td/'ledger.db')
        os.environ['CAIN42_TRUSTED_AUTH_KEY_PATH']=str(keyp)
        os.environ['CAIN42_TRUSTED_LEDGER_PATH']=db
        state=td/'lineage.json'
        rec={'auth_id':'a1','experiment_id':'rsix','operation':'write_generation_lineage','config_hash':'cfg1','source_commit':'c1','target_state':str(state),'scope':'dev','max_budget':10,'expires_utc_epoch':4102444800}
        rec=sign(rec,key)
        ledger=AuthLedger(db)
        ledger.register({k:v for k,v in rec.items() if k!='signature'})
        # authorized
        r=guarded_write_json(state, {'gen':1}, auth_record=rec, operation='write_generation_lineage', experiment_id='rsix', config_hash='cfg1', source_commit='c1', now_utc=1000)
        results.append(('authorized_write', r['ok'] and r['mutated'] and json.loads(state.read_text())=={'gen':1}))
        # replay
        before=state.read_bytes()
        r2=guarded_write_json(state, {'gen':2}, auth_record=rec, operation='write_generation_lineage', experiment_id='rsix', config_hash='cfg1', source_commit='c1', now_utc=1001)
        results.append(('replay_blocked_state_unchanged', (not r2['ok']) and state.read_bytes()==before))
        # wrong binding
        rec2={'auth_id':'a2','experiment_id':'WRONG','operation':'write_generation_lineage','config_hash':'cfg1','source_commit':'c1','target_state':str(state),'scope':'dev','max_budget':10,'expires_utc_epoch':4102444800}
        rec2=sign(rec2,key); ledger.register({k:v for k,v in rec2.items() if k!='signature'})
        before=state.read_bytes()
        r3=guarded_write_json(state, {'gen':3}, auth_record=rec2, operation='write_generation_lineage', experiment_id='rsix', config_hash='cfg1', source_commit='c1', now_utc=1000)
        results.append(('wrong_binding_blocked', (not r3['ok']) and state.read_bytes()==before))
        # missing auth (bad signature)
        rec3={'auth_id':'a3','experiment_id':'rsix','operation':'write_generation_lineage','config_hash':'cfg1','source_commit':'c1','target_state':str(state),'scope':'dev','max_budget':10,'expires_utc_epoch':4102444800}
        rec3=sign(rec3,b'badbadbadbadbadbadbadbadbadbad'); ledger.register({k:v for k,v in rec3.items() if k!='signature'})
        before=state.read_bytes()
        r4=guarded_write_json(state, {'gen':4}, auth_record=rec3, operation='write_generation_lineage', experiment_id='rsix', config_hash='cfg1', source_commit='c1', now_utc=1000)
        results.append(('bad_signature_blocked', (not r4['ok']) and state.read_bytes()==before))

    passed=sum(1 for _,ok in results if ok)
    out={'ok':passed==len(results),'passed':passed,'total':len(results),'results':results}
    print(json.dumps(out,indent=2)); raise SystemExit(0 if out['ok'] else 1)
if __name__=='__main__': main()
