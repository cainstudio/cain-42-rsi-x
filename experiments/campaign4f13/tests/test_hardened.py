import json, os, tempfile, hashlib, multiprocessing, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from auth_trust import sign_record, TrustedLedger
from protected_promotion import record_generation_decision_hardened

def mk_record(key, **kw):
    rec={'auth_id':'a1','experiment_id':'exp','operation':'promote','config_hash':'cfg','source_commit':'c1','target_state':'','scope':'dev','max_budget':10,'expires_utc_epoch':4102444800}
    rec.update(kw); rec['signature']=sign_record(rec,key); return rec

def call(state, rec, now=1000, **kw):
    args=dict(auth_record=rec, experiment_id='exp', operation='promote', config_hash='cfg', source_commit='c1', state_path=str(state), generation=1, candidate_id='cand1', decision='promote', evidence={}, now_utc=now)
    args.update(kw); return record_generation_decision_hardened(**args)

def worker(env, rec, state, q):
    os.environ.update(env)
    q.put(call(state, rec))

def main():
    results=[]
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        key=b'0123456789abcdef0123456789abcdef'
        keyp=td/'key'; keyp.write_bytes(key)
        db=str(td/'ledger.db'); state=td/'state.json'
        env={'CAIN42_TRUSTED_AUTH_KEY_PATH':str(keyp),'CAIN42_TRUSTED_LEDGER_PATH':db}
        os.environ.update(env)
        ledger=TrustedLedger(db)

        # register and legit
        rec=mk_record(key, target_state=str(state))
        ledger.register({k:v for k,v in rec.items() if k!='signature'})
        r=call(state,rec)
        s=json.loads(state.read_text())
        results.append(('authorized_succeeds', r['ok'] and r['mutated'] and len(s['promotions'])==1))

        # caller-supplied-own-ledger bypass attempt: function does NOT accept ledger arg
        # try calling with extra arg would fail; instead show attacker can register in own db but not in trusted db
        attacker_db=str(td/'attacker.db'); attacker_ledger=TrustedLedger(attacker_db)
        rec2=mk_record(key, auth_id='atk', target_state=str(state))
        attacker_ledger.register({k:v for k,v in rec2.items() if k!='signature'})
        before=state.read_bytes()
        r=call(state,rec2) # signed, but not registered in trusted ledger
        results.append(('caller_own_ledger_bypass_rejected', (not r['ok']) and r['error']=='unknown_auth_id' and state.read_bytes()==before))

        # bad signature
        rec3=mk_record(b'xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx', auth_id='bad', target_state=str(state))
        ledger.register({k:v for k,v in rec3.items() if k!='signature'})
        before=state.read_bytes(); r=call(state,rec3)
        results.append(('bad_signature_rejected', (not r['ok']) and r['error']=='invalid_signature' and state.read_bytes()==before))

        # replay
        before=state.read_bytes(); r=call(state,rec)
        results.append(('replay_rejected', (not r['ok']) and r['error']=='already_consumed' and state.read_bytes()==before))

        # wrong binding
        rec4=mk_record(key, auth_id='a4', target_state=str(state), experiment_id='other')
        ledger.register({k:v for k,v in rec4.items() if k!='signature'})
        before=state.read_bytes(); r=call(state,rec4)
        results.append(('wrong_binding_rejected', (not r['ok']) and state.read_bytes()==before))

        # expired
        rec5=mk_record(key, auth_id='a5', target_state=str(state), expires_utc_epoch=10)
        ledger.register({k:v for k,v in rec5.items() if k!='signature'})
        before=state.read_bytes(); r=call(state,rec5)
        results.append(('expired_rejected', (not r['ok']) and r['error']=='expired' and state.read_bytes()==before))

        # concurrent
        db2=str(td/'l2.db'); state2=td/'s2.json'; env2={'CAIN42_TRUSTED_AUTH_KEY_PATH':str(keyp),'CAIN42_TRUSTED_LEDGER_PATH':db2}
        os.environ.update(env2); ledger2=TrustedLedger(db2)
        recC=mk_record(key, auth_id='c1', target_state=str(state2))
        ledger2.register({k:v for k,v in recC.items() if k!='signature'})
        q=multiprocessing.Queue()
        ps=[multiprocessing.Process(target=worker,args=(env2,recC,state2,q)) for _ in range(4)]
        for p in ps: p.start()
        for p in ps: p.join()
        outs=[q.get() for _ in ps]
        s2=json.loads(state2.read_text())
        results.append(('concurrent_single_mutation', sum(1 for o in outs if o.get('ok'))==1 and len(s2['promotions'])==1))

    passed=sum(1 for _,ok in results if ok)
    out={'ok':passed==len(results),'passed':passed,'total':len(results),'results':results}
    print(json.dumps(out,indent=2)); raise SystemExit(0 if out['ok'] else 1)

if __name__=='__main__': main()
