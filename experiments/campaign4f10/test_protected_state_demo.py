import json, os, tempfile, multiprocessing
from pathlib import Path
from auth_ledger import AuthLedger
from protected_state_demo import promote_candidate

def consume(db, state_path, q):
    l=AuthLedger(db)
    r=promote_candidate(ledger=l, auth_id='a1', experiment_id='exp', operation='promote', config_hash='cfg', source_commit='c1', state_path=state_path, candidate_id='cand1', now_utc=1000)
    q.put(r)

def main():
    results=[]
    with tempfile.TemporaryDirectory() as td:
        db=os.path.join(td,'a.db'); state=os.path.join(td,'state.json')
        l=AuthLedger(db)
        l.register({'auth_id':'a1','experiment_id':'exp','operation':'promote','config_hash':'cfg','source_commit':'c1','scope':'dev','max_budget':10,'expires_utc_epoch':4102444800})
        # authorized
        r=promote_candidate(ledger=l, auth_id='a1', experiment_id='exp', operation='promote', config_hash='cfg', source_commit='c1', state_path=state, candidate_id='cand1', now_utc=1000)
        results.append(('authorized_mutation', r['ok'] and r['mutated']))
        # replay
        r2=promote_candidate(ledger=l, auth_id='a1', experiment_id='exp', operation='promote', config_hash='cfg', source_commit='c1', state_path=state, candidate_id='cand2', now_utc=1001)
        s=json.loads(Path(state).read_text())
        results.append(('replay_blocked_state_unchanged', (not r2['ok']) and (not r2['mutated']) and s=={'promoted':['cand1']}))
        # wrong binding
        l.register({'auth_id':'a2','experiment_id':'exp','operation':'promote','config_hash':'cfg','source_commit':'c1','scope':'dev','max_budget':10,'expires_utc_epoch':4102444800})
        r3=promote_candidate(ledger=l, auth_id='a2', experiment_id='WRONG', operation='promote', config_hash='cfg', source_commit='c1', state_path=state, candidate_id='cand2', now_utc=1000)
        s2=json.loads(Path(state).read_text())
        results.append(('wrong_binding_blocked', (not r3['ok']) and s2==s))
        # concurrent
        db2=os.path.join(td,'b.db'); state2=os.path.join(td,'state2.json')
        l2=AuthLedger(db2)
        l2.register({'auth_id':'a1','experiment_id':'exp','operation':'promote','config_hash':'cfg','source_commit':'c1','scope':'dev','max_budget':10,'expires_utc_epoch':4102444800})
        q=multiprocessing.Queue()
        ps=[multiprocessing.Process(target=consume,args=(db2,state2,q)) for _ in range(4)]
        for p in ps: p.start()
        for p in ps: p.join()
        outs=[q.get() for _ in ps]
        s3=json.loads(Path(state2).read_text())
        results.append(('concurrent_single_mutation', sum(1 for o in outs if o.get('ok'))==1 and s3=={'promoted':['cand1']}))

    passed=sum(1 for _,ok in results if ok)
    print(json.dumps({'ok':passed==len(results),'passed':passed,'total':len(results),'results':results},indent=2))
    raise SystemExit(0 if passed==len(results) else 1)
if __name__=='__main__': main()
