import json, os, tempfile, multiprocessing, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from grant_ledger import GrantLedger

def worker(db,q):
    l=GrantLedger(db)
    q.put(l.consume('g1',operation='commit_generation',target_state='/tmp/x',experiment_id='exp',generation=1,now_utc=1000))

def main():
    results=[]
    with tempfile.TemporaryDirectory() as td:
        db=os.path.join(td,'g.db')
        l=GrantLedger(db)
        l.register_grant({'grant_id':'g1','campaign_id':'camp','scope':'dev','max_operations':2,'max_generations':2,'expires_utc_epoch':4102444800})
        r1=l.consume('g1',operation='commit_generation',target_state='/tmp/a',experiment_id='exp',generation=0,now_utc=1000)
        r2=l.consume('g1',operation='commit_generation',target_state='/tmp/b',experiment_id='exp',generation=1,now_utc=1001)
        r3=l.consume('g1',operation='commit_generation',target_state='/tmp/c',experiment_id='exp',generation=2,now_utc=1002)
        results.append(('two_ops_ok', r1['ok'] and r2['ok']))
        results.append(('third_exhausted', (not r3['ok']) and r3['error']=='operation_budget_exhausted'))
        # generation limit
        l2=GrantLedger(os.path.join(td,'g2.db'))
        l2.register_grant({'grant_id':'g2','campaign_id':'camp','scope':'dev','max_operations':10,'max_generations':1,'expires_utc_epoch':4102444800})
        r=l2.consume('g2',operation='commit_generation',target_state='/tmp/a',experiment_id='exp',generation=2,now_utc=1000)
        results.append(('generation_limit', (not r['ok']) and r['error']=='generation_limit_exceeded'))
        # expired
        l3=GrantLedger(os.path.join(td,'g3.db'))
        l3.register_grant({'grant_id':'g3','campaign_id':'camp','scope':'dev','max_operations':10,'max_generations':10,'expires_utc_epoch':10})
        r=l3.consume('g3',operation='commit_generation',target_state='/tmp/a',experiment_id='exp',generation=0,now_utc=1000)
        results.append(('expired', (not r['ok']) and r['error']=='expired'))
        # revoked
        l4=GrantLedger(os.path.join(td,'g4.db'))
        l4.register_grant({'grant_id':'g4','campaign_id':'camp','scope':'dev','max_operations':10,'max_generations':10,'expires_utc_epoch':4102444800})
        l4.revoke('g4')
        r=l4.consume('g4',operation='commit_generation',target_state='/tmp/a',experiment_id='exp',generation=0,now_utc=1000)
        results.append(('revoked', (not r['ok']) and r['error']=='revoked'))
        # concurrent
        db=os.path.join(td,'g5.db'); l5=GrantLedger(db)
        l5.register_grant({'grant_id':'g1','campaign_id':'camp','scope':'dev','max_operations':1,'max_generations':5,'expires_utc_epoch':4102444800})
        q=multiprocessing.Queue()
        ps=[multiprocessing.Process(target=worker,args=(db,q)) for _ in range(4)]
        for p in ps: p.start()
        for p in ps: p.join()
        outs=[q.get() for _ in ps]
        results.append(('concurrent_budget', sum(1 for o in outs if o.get('ok'))==1))

    passed=sum(1 for _,ok in results if ok)
    print(json.dumps({'ok':passed==len(results),'passed':passed,'total':len(results),'results':results},indent=2))
    raise SystemExit(0 if passed==len(results) else 1)
if __name__=='__main__': main()
