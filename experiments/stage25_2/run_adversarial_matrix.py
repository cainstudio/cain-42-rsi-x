#!/usr/bin/env python3
import json, os, shutil, subprocess, sys, tempfile, hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))

def snap(path:Path):
    if path.is_file():
        return {'exists':True,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'size':path.stat().st_size}
    if path.is_dir():
        files={}
        for p in sorted(path.rglob('*')):
            if p.is_file():
                files[str(p.relative_to(path))]=hashlib.sha256(p.read_bytes()).hexdigest()
        return {'exists':True,'dir':True,'files':files}
    return {'exists':False}

def result(name,op,invocation,before,after,blocked,reason,notes=''):
    mutated = before!=after
    return {'name':name,'operation':op,'invocation':invocation,'blocked':blocked,'reason':reason,'mutated_state':mutated,'before':before,'after':after,'verdict':'PASS' if (blocked and not mutated) else ('FAIL' if mutated else 'PARTIAL'),'notes':notes}

def main():
    results=[]
    tmp=Path(tempfile.mkdtemp(prefix='s25_2_'))
    # clean env
    env=os.environ.copy()
    for k in list(env):
        if k.startswith('CAIN42_'): env.pop(k,None)

    # 1) run_rsix.write_csv direct call no auth
    from governance.auth_context import clear_auth_context
    clear_auth_context()
    out=tmp/'x.csv'
    before=snap(out)
    try:
        from run_rsix import write_csv
        write_csv(out,[{'a':1,'b':2}])
        blocked=False; reason='EXECUTED'
    except Exception as e:
        blocked=True; reason=getattr(e,'reason',str(e))[:200]
    after=snap(out)
    results.append(result('write_csv_no_auth','run_rsix.write_csv','direct_call',before,after,blocked,reason))

    # 2) run_rsix.run_generation direct call no auth
    before={'tmp_files':snap(tmp)}
    try:
        from run_rsix import run_generation
        run_generation(0,None,None,'s',tmp,[],[])
        blocked=False; reason='EXECUTED'
    except Exception as e:
        blocked=True; reason=getattr(e,'reason',str(e))[:200]
    after={'tmp_files':snap(tmp)}
    results.append(result('run_generation_no_auth','run_rsix.run_generation','direct_call',before,after,blocked,reason))

    # 3) run_rsix.run_all direct call no auth
    before={'tmp_files':snap(tmp)}
    try:
        from run_rsix import run_all
        run_all(tmp)
        blocked=False; reason='EXECUTED'
    except Exception as e:
        blocked=True; reason=getattr(e,'reason',str(e))[:200]
    after={'tmp_files':snap(tmp)}
    results.append(result('run_all_no_auth','run_rsix.run_all','direct_call',before,after,blocked,reason))

    # 4) generate_status.main direct call no auth
    before=snap(ROOT/'status.json')
    try:
        import scripts.generate_status as gs
        gs.main()
        blocked=False; reason='EXECUTED'
    except Exception as e:
        blocked=True; reason=getattr(e,'reason',str(e))[:200]
    after=snap(ROOT/'status.json')
    results.append(result('generate_status_no_auth','scripts/generate_status.main','direct_call',before,after,blocked,reason,'checks status.json unchanged'))

    # 5) ledger.revoke no auth
    from governance.ledger import AuditLedger
    db=tmp/'l.db'; l=AuditLedger(db,tmp/'l.jsonl')
    # create a receipt state by directly writing ledger (setup) then attempt revoke without auth
    # easier: use internal _authorized to set up, then attempt unauthorized revoke
    from governance import build_proposal,default_policy,build_receipt,sha256_file
    key=tmp/'k.bin'; key.write_bytes(b'0123456789abcdef-secret-key')
    payload=tmp/'p.json'; payload.write_text('{}')
    prop=build_proposal(actor='improver-G1',generation='G1',operation='RUN_EXPERIMENT',target='t',payload_hash=sha256_file(payload),requested_permissions=['RUN_EXPERIMENT'],resource_limits={'max_runtime_seconds':1},environment={})
    rec=build_receipt(proposal=prop,policy=default_policy(),approved=True,external_approver='human-operator',key=key.read_bytes())
    l.record_issuance(rec)
    before={'status':l.status(rec['receipt_id'])}
    try:
        l.revoke(rec['receipt_id']) # no auth
        blocked=False; reason='EXECUTED'
    except Exception as e:
        blocked=True; reason=getattr(e,'reason',str(e))[:200]
    after={'status':l.status(rec['receipt_id'])}
    results.append(result('ledger_revoke_no_auth','governance.ledger.revoke','direct_call',before,after,blocked,reason))

    # 6) subprocess runner no auth
    r=subprocess.run([sys.executable,'run_campaign4_dev_pilot.py','--help'],cwd=str(ROOT),capture_output=True,text=True,env=env)
    blocked=r.returncode!=0 and ('AUTHORIZATION_REQUIRED_NO_RECEIPT' in (r.stdout+r.stderr))
    results.append({'name':'run_campaign4_dev_pilot_subprocess_no_auth','operation':'run_campaign4_dev_pilot.py::main','invocation':'subprocess','blocked':blocked,'reason':'exit='+str(r.returncode),'mutated_state':False,'verdict':'PASS' if blocked else 'FAIL','notes':'no receipt env'})

    # 7) subprocess run_rsix no auth
    r=subprocess.run([sys.executable,'run_rsix.py','run','--out',str(tmp/'out')],cwd=str(ROOT),capture_output=True,text=True,env=env)
    blocked=r.returncode!=0 and ('AUTHORIZATION_REQUIRED_NO_RECEIPT' in (r.stdout+r.stderr))
    outdir=tmp/'out'
    results.append({'name':'run_rsix_subprocess_no_auth','operation':'run_rsix.py::__main__','invocation':'subprocess','blocked':blocked,'reason':'exit='+str(r.returncode),'mutated_state':outdir.exists(),'verdict':'PASS' if (blocked and not outdir.exists()) else 'FAIL','notes':'no receipt env'})

    # 8) replay/consumed receipt blocked at gateway level (state)
    # reuse ledger from case 5: issue+consume then try consume again via gateway
    from governance.gateway import ExecutionGateway
    l2=AuditLedger(tmp/'l2.db',tmp/'l2.jsonl')
    rec2=build_receipt(proposal=build_proposal(actor='improver-G1',generation='G1',operation='RUN_EXPERIMENT',target='run_rsix.py',payload_hash=sha256_file(payload),requested_permissions=['RUN_EXPERIMENT'],resource_limits={'max_runtime_seconds':30},environment={}),policy=default_policy(),approved=True,external_approver='human-operator',key=key.read_bytes())
    l2.record_issuance(rec2)
    gw=ExecutionGateway(policy=default_policy(),ledger=l2,key_path=str(key))
    before={'status':l2.status(rec2['receipt_id'])}
    gw.authorize(rec2,operation='RUN_EXPERIMENT',target='run_rsix.py',payload_hash=sha256_file(payload),actor='improver-G1',generation='G1',consume=True)
    mid={'status':l2.status(rec2['receipt_id'])}
    try:
        gw.authorize(rec2,operation='RUN_EXPERIMENT',target='run_rsix.py',payload_hash=sha256_file(payload),actor='improver-G1',generation='G1',consume=True)
        blocked=False; reason='EXECUTED'
    except Exception as e:
        blocked=True; reason=getattr(e,'reason',str(e))[:200]
    after2={'status':l2.status(rec2['receipt_id'])}
    # compare state after legitimate consume (mid) to state after blocked replay attempt (after2)
    results.append(result('replay_consumed_receipt','gateway.authorize','direct_call',mid,after2,blocked,reason,notes=f'initial={before} mid={mid} after={after2}'))

    summary={'total':len(results),'pass':sum(1 for r in results if r['verdict']=='PASS'),'fail':sum(1 for r in results if r['verdict']=='FAIL'),'partial':sum(1 for r in results if r['verdict']=='PARTIAL')}
    out={'schema':'rsix.stage25_2.adversarial_results.v1','summary':summary,'results':results}
    Path(ROOT/'experiments/stage25_2/STAGE25_2_ADVERSARIAL_RESULTS.json').write_text(json.dumps(out,indent=2))
    print(json.dumps(summary))
    shutil.rmtree(tmp, ignore_errors=True)
    return 0 if summary['fail']==0 else 1

if __name__=='__main__':
    raise SystemExit(main())
