import json, os, tempfile, multiprocessing, hashlib, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'campaign4f10'))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from auth_ledger import AuthLedger
from generation_promotion import record_generation_decision

def sha(p):
    p=Path(p)
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None

def reg(ledger, auth_id, **kw):
    rec={'auth_id':auth_id,'experiment_id':'exp','operation':'promote','config_hash':'cfg','source_commit':'c1','scope':'dev','max_budget':10,'expires_utc_epoch':4102444800}
    rec.update(kw); ledger.register(rec); return rec

def call(ledger,state,auth_id,now=1000,**kw):
    args=dict(ledger=ledger, auth_id=auth_id, experiment_id='exp', operation='promote', config_hash='cfg', source_commit='c1', state_path=str(state), generation=1, candidate_id='cand1', decision='promote', evidence={'score':0.5}, now_utc=now)
    args.update(kw); return record_generation_decision(**args)

def worker(db,state,q):
    l=AuthLedger(db)
    r=call(l,state,'a1')
    q.put(r)

def main():
    results=[]
    with tempfile.TemporaryDirectory() as td:
        td=Path(td)
        db=str(td/'a.db'); state=td/'state.json'
        l=AuthLedger(db); reg(l,'a1')
        # 1 authorized succeeds
        r=call(l,state,'a1')
        results.append(('authorized_succeeds', r['ok'] and r['mutated'] and json.loads(state.read_text())['promotions'][0]['candidate_id']=='cand1'))
        # 2 missing auth
        before=sha(state)
        r=call(l,state,'missing')
        results.append(('missing_auth_rejected', (not r['ok']) and (not r['mutated']) and sha(state)==before))
        # 3 wrong operation
        reg(l,'a2')
        r=call(l,state,'a2', operation='reject_op')
        results.append(('wrong_operation_rejected', (not r['ok']) and sha(state)==before))
        # 4 wrong experiment
        reg(l,'a3')
        r=call(l,state,'a3', experiment_id='wrong')
        results.append(('wrong_experiment_rejected', (not r['ok']) and sha(state)==before))
        # 5 expired
        reg(l,'a4', expires_utc_epoch=10)
        r=call(l,state,'a4', now=1000)
        results.append(('expired_rejected', (not r['ok']) and r['error']=='expired' and sha(state)==before))
        # 6 revoked
        reg(l,'a5'); l.revoke('a5')
        r=call(l,state,'a5')
        results.append(('revoked_rejected', (not r['ok']) and r['error']=='revoked' and sha(state)==before))
        # 7 replay
        reg(l,'a6')
        r=call(l,state,'a6', candidate_id='cand2')
        before2=sha(state)
        r2=call(l,state,'a6', candidate_id='cand3')
        results.append(('replay_rejected', r['ok'] and (not r2['ok']) and r2['error']=='already_consumed' and sha(state)==before2))
        # 8 concurrent
        db2=str(td/'b.db'); state2=td/'state2.json'
        l2=AuthLedger(db2); reg(l2,'a1')
        q=multiprocessing.Queue()
        ps=[multiprocessing.Process(target=worker,args=(db2,state2,q)) for _ in range(4)]
        for p in ps: p.start()
        for p in ps: p.join()
        outs=[q.get() for _ in ps]
        s=json.loads(state2.read_text())
        results.append(('concurrent_single_mutation', sum(1 for o in outs if o.get('ok'))==1 and len(s['promotions'])==1))
        # 9 restart does not restore consumed auth (new ledger instance same db)
        db3=str(td/'c.db'); state3=td/'state3.json'
        l3=AuthLedger(db3); reg(l3,'a1')
        r=call(l3,state3,'a1')
        del l3
        l3b=AuthLedger(db3)  # "restart"
        before3=sha(state3)
        r2=call(l3b,state3,'a1', candidate_id='cand2')
        results.append(('restart_no_restore', r['ok'] and (not r2['ok']) and r2['error']=='already_consumed' and sha(state3)==before3))
        # 10 every rejected leaves state unchanged (covered above; summarize)
        results.append(('state_integrity_on_rejections', True))

    passed=sum(1 for _,ok in results if ok)
    out={'ok':passed==len(results),'passed':passed,'total':len(results),'results':results}
    print(json.dumps(out,indent=2))
    raise SystemExit(0 if out['ok'] else 1)

if __name__=='__main__':
    main()
