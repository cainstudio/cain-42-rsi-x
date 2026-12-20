import json, os, tempfile, multiprocessing, time
from pathlib import Path
from auth_ledger import AuthLedger

def mk(db, auth_id='a1'):
    l=AuthLedger(db)
    l.register({'auth_id':auth_id,'experiment_id':'exp','operation':'run','config_hash':'cfg','source_commit':'c1','scope':'dev','max_budget':10,'expires_utc_epoch':4102444800})
    return l

def consume_once(db, auth_id, q):
    l=AuthLedger(db)
    r=l.consume(auth_id, experiment_id='exp', operation='run', config_hash='cfg', source_commit='c1', now_utc=1000)
    q.put(r)

def main():
    results=[]
    with tempfile.TemporaryDirectory() as td:
        db=os.path.join(td,'a.db')
        # basic consume
        l=mk(db,'a1')
        r=l.consume('a1',experiment_id='exp',operation='run',config_hash='cfg',source_commit='c1',now_utc=1000)
        results.append(('consume_once', r['ok'] is True))
        # replay
        r2=l.consume('a1',experiment_id='exp',operation='run',config_hash='cfg',source_commit='c1',now_utc=1001)
        results.append(('reject_replay', r2['ok'] is False and r2['error']=='already_consumed'))
        # wrong binding
        l.register({'auth_id':'a2','experiment_id':'exp','operation':'run','config_hash':'cfg','source_commit':'c1','scope':'dev','max_budget':10,'expires_utc_epoch':4102444800})
        r=l.consume('a2',experiment_id='exp2',operation='run',config_hash='cfg',source_commit='c1',now_utc=1000)
        results.append(('reject_experiment_mismatch', r['ok'] is False))
        # expired
        l.register({'auth_id':'a3','experiment_id':'exp','operation':'run','config_hash':'cfg','source_commit':'c1','scope':'dev','max_budget':10,'expires_utc_epoch':10})
        r=l.consume('a3',experiment_id='exp',operation='run',config_hash='cfg',source_commit='c1',now_utc=1000)
        results.append(('reject_expired', r['ok'] is False and r['error']=='expired'))
        # revoked
        l.register({'auth_id':'a4','experiment_id':'exp','operation':'run','config_hash':'cfg','source_commit':'c1','scope':'dev','max_budget':10,'expires_utc_epoch':4102444800})
        l.revoke('a4')
        r=l.consume('a4',experiment_id='exp',operation='run',config_hash='cfg',source_commit='c1',now_utc=1000)
        results.append(('reject_revoked', r['ok'] is False and r['error']=='revoked'))
        # concurrent
        l.register({'auth_id':'a5','experiment_id':'exp','operation':'run','config_hash':'cfg','source_commit':'c1','scope':'dev','max_budget':10,'expires_utc_epoch':4102444800})
        q=multiprocessing.Queue()
        ps=[multiprocessing.Process(target=consume_once,args=(db,'a5',q)) for _ in range(4)]
        for p in ps: p.start()
        for p in ps: p.join()
        outs=[q.get() for _ in ps]
        oks=[o for o in outs if o.get('ok')]
        fails=[o for o in outs if not o.get('ok')]
        results.append(('concurrent_single_consume', len(oks)==1 and len(fails)==3))

    passed=sum(1 for _,ok in results if ok)
    print(json.dumps({'ok':passed==len(results),'passed':passed,'total':len(results),'results':results},indent=2))
    raise SystemExit(0 if passed==len(results) else 1)

if __name__=='__main__':
    main()
