#!/usr/bin/env python3
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

WORKER_CONSUME=r'''
import json,sys,os,time
from pathlib import Path
ROOT=Path(sys.argv[1]); tmp=Path(sys.argv[2]); rid=sys.argv[3]
sys.path.insert(0,str(ROOT))
from governance import AuditLedger,ExecutionGateway,default_policy,sha256_file,load_receipt
rec=load_receipt(tmp/'r.json')
gw=ExecutionGateway(policy=default_policy(),ledger=AuditLedger(tmp/'l.db'),key_path=str(tmp/'k.bin'))
try:
    gw.authorize(rec,operation='RUN_EXPERIMENT',target='run_rsix.py',payload_hash=sha256_file(tmp/'p.json'),actor='improver-G1',generation='G1',consume=True)
    print(json.dumps({'ok':True,'pid':os.getpid()}))
except Exception as e:
    print(json.dumps({'ok':False,'pid':os.getpid(),'reason':getattr(e,'reason',str(e))}))
'''

def setup(tmp, expires=None):
    sys.path.insert(0,str(ROOT))
    from governance import build_proposal,default_policy,build_receipt,sha256_file,AuditLedger
    key=tmp/'k.bin'; key.write_bytes(b'0123456789abcdef-secret-key')
    payload=tmp/'p.json'; payload.write_text('{}')
    policy=default_policy()
    prop=build_proposal(actor='improver-G1',generation='G1',operation='RUN_EXPERIMENT',target='run_rsix.py',payload_hash=sha256_file(payload),requested_permissions=['RUN_EXPERIMENT'],resource_limits={'max_runtime_seconds':30},environment={})
    rec=build_receipt(proposal=prop,policy=policy,approved=True,external_approver='human-operator',key=key.read_bytes(),expires_at_utc=expires)
    ledger=AuditLedger(tmp/'l.db',tmp/'l.jsonl')
    ledger.record_issuance(rec)
    (tmp/'r.json').write_text(json.dumps(rec))
    return rec['receipt_id']

def main():
    results=[]
    # revoke vs consume race
    tmp=Path(tempfile.mkdtemp(prefix='s25_5_'))
    rid=setup(tmp)
    # revoke in main process, consume in subprocess concurrently
    procs=[subprocess.Popen([sys.executable,'-c',WORKER_CONSUME,str(ROOT),str(tmp),rid],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(5)]
    # also revoke in parent
    sys.path.insert(0,str(ROOT))
    from governance.ledger import AuditLedger
    revoke_ok=False; revoke_err=None
    try:
        AuditLedger(tmp/'l.db',tmp/'l.jsonl').revoke(rid,_authorized=True); revoke_ok=True
    except Exception as e:
        revoke_err=getattr(e,'reason',str(e))
    outs=[]
    for p in procs:
        out,err=p.communicate(timeout=30)
        try: outs.append(json.loads(out.strip().splitlines()[-1]))
        except Exception: outs.append({'ok':False,'err':err[-100:]})
    status=AuditLedger(tmp/'l.db',tmp/'l.jsonl').status(rid)
    ok_count=sum(1 for o in outs if o.get('ok'))
    results.append({'name':'revoke_vs_consume_race','ok_count':ok_count,'revoke_ok':revoke_ok,'revoke_err':revoke_err,'final_status':status,'all_ok': ok_count<=1 and status in ('CONSUMED','REVOKED')})

    # expiry: receipt expired before consume
    tmp2=Path(tempfile.mkdtemp(prefix='s25_5_'))
    rid2=setup(tmp2, expires=time.time()+3600)
    # consume with now_utc after expiry
    p=subprocess.run([sys.executable,'-c',r'''
import json,sys,os,time
from pathlib import Path
ROOT=Path(sys.argv[1]); tmp=Path(sys.argv[2])
sys.path.insert(0,str(ROOT))
from governance import AuditLedger,ExecutionGateway,default_policy,sha256_file,load_receipt
rec=load_receipt(tmp/'r.json')
gw=ExecutionGateway(policy=default_policy(),ledger=AuditLedger(tmp/'l.db'),key_path=str(tmp/'k.bin'))
try:
    gw.authorize(rec,operation='RUN_EXPERIMENT',target='run_rsix.py',payload_hash=sha256_file(tmp/'p.json'),actor='improver-G1',generation='G1',now_utc=time.time()+7200,consume=True)
    print(json.dumps({'ok':True}))
except Exception as e:
    print(json.dumps({'ok':False,'reason':getattr(e,'reason',str(e))}))
''',str(ROOT),str(tmp2)],capture_output=True,text=True)
    o=json.loads(p.stdout.strip())
    status2=AuditLedger(tmp2/'l.db',tmp2/'l.jsonl').status(rid2)
    results.append({'name':'expired_before_consume','blocked':not o.get('ok'),'reason':o.get('reason'),'final_status':status2,'all_ok': (not o.get('ok')) and status2=='ISSUED'})

    out={'schema':'rsix.stage25_5.race_results.v1','results':results,'all_ok':all(r['all_ok'] for r in results)}
    Path(ROOT/'experiments/stage25_5/STAGE25_5_RACE_TEST_RESULTS.json').write_text(json.dumps(out,indent=2))
    print(json.dumps(out,indent=2))
    return 0 if out['all_ok'] else 1
if __name__=='__main__':
    raise SystemExit(main())
