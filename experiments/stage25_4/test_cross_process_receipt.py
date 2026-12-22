#!/usr/bin/env python3
import json, os, subprocess, sys, tempfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

def setup(tmp):
    sys.path.insert(0,str(ROOT))
    from governance import build_proposal,default_policy,build_receipt,sha256_file,AuditLedger
    key=tmp/'k.bin'; key.write_bytes(b'0123456789abcdef-secret-key')
    payload=tmp/'p.json'; payload.write_text('{}')
    policy=default_policy()
    prop=build_proposal(actor='improver-G1',generation='G1',operation='RUN_EXPERIMENT',target='run_rsix.py',payload_hash=sha256_file(payload),requested_permissions=['RUN_EXPERIMENT'],resource_limits={'max_runtime_seconds':30},environment={})
    rec=build_receipt(proposal=prop,policy=policy,approved=True,external_approver='human-operator',key=key.read_bytes())
    ledger=AuditLedger(tmp/'l.db',tmp/'l.jsonl')
    ledger.record_issuance(rec)
    (tmp/'r.json').write_text(json.dumps(rec))
    return rec['receipt_id']

WORKER=r'''
import json,sys,os
from pathlib import Path
ROOT=Path(sys.argv[1]); tmp=Path(sys.argv[2])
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

def run_n(n):
    tmp=Path(tempfile.mkdtemp(prefix='s25_4_'))
    rid=setup(tmp)
    procs=[]
    for i in range(n):
        p=subprocess.Popen([sys.executable,'-c',WORKER,str(ROOT),str(tmp)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        procs.append(p)
    outs=[]
    for p in procs:
        out,err=p.communicate(timeout=30)
        try: outs.append(json.loads(out.strip().splitlines()[-1]))
        except Exception: outs.append({'ok':False,'raw':out,'err':err[-200:]})
    ok=[o for o in outs if o.get('ok')]
    bad=[o for o in outs if not o.get('ok')]
    # check ledger
    sys.path.insert(0,str(ROOT))
    from governance.ledger import AuditLedger
    ledger=AuditLedger(tmp/'l.db',tmp/'l.jsonl')
    status=ledger.status(rid)
    return {'n':n,'successes':len(ok),'failures':len(bad),'ledger_status':status,'ok_pids':[o['pid'] for o in ok],'reasons':list({o.get('reason') for o in bad}), 'all_ok': len(ok)==1 and status=='CONSUMED'}

def main():
    results=[]
    for n in [2,5,10]:
        results.append(run_n(n))
        print(results[-1])
    out={'schema':'rsix.stage25_4.cross_process_receipt.v1','results':results,'all_ok':all(r['all_ok'] for r in results)}
    Path(ROOT/'experiments/stage25_4/STAGE25_4_CROSS_PROCESS_RESULTS.json').write_text(json.dumps(out,indent=2))
    print(json.dumps({'all_ok':out['all_ok']}))
    return 0 if out['all_ok'] else 1

if __name__=='__main__':
    raise SystemExit(main())
