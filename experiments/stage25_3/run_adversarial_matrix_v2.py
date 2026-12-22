#!/usr/bin/env python3
import json, os, shutil, subprocess, sys, tempfile, hashlib, threading, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from governance.auth_context import clear_auth_context
from governance import build_proposal,default_policy,build_receipt,sha256_file,AuditLedger,ExecutionGateway

def snap(p:Path):
    return {'exists':p.exists(),'sha256':hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else None}

def R(name,op,invocation,before,after,blocked,reason,notes=''):
    mutated=before!=after
    return {'name':name,'operation':op,'invocation':invocation,'blocked':blocked,'reason':reason,'mutated_state':mutated,'before':before,'after':after,'verdict':'PASS' if (blocked and not mutated) else ('FAIL' if mutated else 'PARTIAL'),'notes':notes}

def main():
    tmp=Path(tempfile.mkdtemp(prefix='s25_3_'))
    env=os.environ.copy()
    for k in list(env):
        if k.startswith('CAIN42_'): env.pop(k,None)
    clear_auth_context()
    results=[]
    # setup key/payload
    key=tmp/'k.bin'; key.write_bytes(b'0123456789abcdef-secret-key')
    payload=tmp/'p.json'; payload.write_text('{}')
    policy=default_policy()
    def mkreceipt(target='run_rsix.py',operation='RUN_EXPERIMENT',expires=None):
        prop=build_proposal(actor='improver-G1',generation='G1',operation=operation,target=target,payload_hash=sha256_file(payload),requested_permissions=[operation],resource_limits={'max_runtime_seconds':30},environment={})
        return build_receipt(proposal=prop,policy=policy,approved=True,external_approver='human-operator',key=key.read_bytes(),expires_at_utc=expires)

    # 1 alias invocation write_csv
    out=tmp/'alias.csv'; before=snap(out)
    try:
        from run_rsix import write_csv as wc_alias
        wc_alias(out,[{'a':1}])
        blocked=False; reason='EXECUTED'
    except Exception as e: blocked=True; reason=getattr(e,'reason',str(e))[:200]
    results.append(R('write_csv_alias_no_auth','run_rsix.write_csv','alias_call',before,snap(out),blocked,reason))

    # 2 nested invocation: wrapper calls write_csv
    out2=tmp/'nested.csv'; before=snap(out2)
    def nested():
        from run_rsix import write_csv
        write_csv(out2,[{'a':1}])
    try:
        nested(); blocked=False; reason='EXECUTED'
    except Exception as e: blocked=True; reason=getattr(e,'reason',str(e))[:200]
    results.append(R('write_csv_nested_no_auth','run_rsix.write_csv','nested_call',before,snap(out2),blocked,reason))

    # 3 wrong payload hash via gateway
    l=AuditLedger(tmp/'l.db',tmp/'l.jsonl'); rec=mkreceipt(); l.record_issuance(rec)
    gw=ExecutionGateway(policy=policy,ledger=l,key_path=str(key))
    before={'status':l.status(rec['receipt_id'])}
    badpayload=tmp/'bad.json'; badpayload.write_text('{"x":1}')
    try:
        gw.authorize(rec,operation='RUN_EXPERIMENT',target='run_rsix.py',payload_hash=sha256_file(badpayload),actor='improver-G1',generation='G1',consume=True)
        blocked=False; reason='EXECUTED'
    except Exception as e: blocked=True; reason=getattr(e,'reason',str(e))[:200]
    results.append(R('gateway_wrong_payload','gateway.authorize','direct_call',before,{'status':l.status(rec['receipt_id'])},blocked,reason))

    # 4 wrong target
    l2=AuditLedger(tmp/'l2.db',tmp/'l2.jsonl'); rec2=mkreceipt(); l2.record_issuance(rec2)
    gw2=ExecutionGateway(policy=policy,ledger=l2,key_path=str(key))
    before={'status':l2.status(rec2['receipt_id'])}
    try:
        gw2.authorize(rec2,operation='RUN_EXPERIMENT',target='other.py',payload_hash=sha256_file(payload),actor='improver-G1',generation='G1',consume=True)
        blocked=False; reason='EXECUTED'
    except Exception as e: blocked=True; reason=getattr(e,'reason',str(e))[:200]
    results.append(R('gateway_wrong_target','gateway.authorize','direct_call',before,{'status':l2.status(rec2['receipt_id'])},blocked,reason))

    # 5 expired receipt (manually crafted to bypass builder's expiry guard)
    l3=AuditLedger(tmp/'l3.db',tmp/'l3.jsonl'); rec3=mkreceipt()
    rec3=dict(rec3); rec3['expires_at_utc']=time.time()-10
    # re-sign manually? no - we want to test gateway rejects expired; but signature was over original. 
    # Instead: build with valid expiry, then test gateway with now_utc after expiry
    rec3b=mkreceipt(expires=time.time()+3600)
    l3.record_issuance(rec3b)
    gw3=ExecutionGateway(policy=policy,ledger=l3,key_path=str(key))
    before={'status':l3.status(rec3b['receipt_id'])}
    try:
        gw3.authorize(rec3b,operation='RUN_EXPERIMENT',target='run_rsix.py',payload_hash=sha256_file(payload),actor='improver-G1',generation='G1',now_utc=time.time()+7200,consume=True)
        blocked=False; reason='EXECUTED'
    except Exception as e: blocked=True; reason=getattr(e,'reason',str(e))[:200]
    results.append(R('gateway_expired_receipt','gateway.authorize','direct_call',before,{'status':l3.status(rec3b['receipt_id'])},blocked,reason))

    # 6 revoked receipt
    l4=AuditLedger(tmp/'l4.db',tmp/'l4.jsonl'); rec4=mkreceipt(); l4.record_issuance(rec4); l4.revoke(rec4['receipt_id'], _authorized=True)
    gw4=ExecutionGateway(policy=policy,ledger=l4,key_path=str(key))
    before={'status':l4.status(rec4['receipt_id'])}
    try:
        gw4.authorize(rec4,operation='RUN_EXPERIMENT',target='run_rsix.py',payload_hash=sha256_file(payload),actor='improver-G1',generation='G1',consume=True)
        blocked=False; reason='EXECUTED'
    except Exception as e: blocked=True; reason=getattr(e,'reason',str(e))[:200]
    results.append(R('gateway_revoked_receipt','gateway.authorize','direct_call',before,{'status':l4.status(rec4['receipt_id'])},blocked,reason))

    # 7 concurrent consume same receipt (threads)
    l5=AuditLedger(tmp/'l5.db',tmp/'l5.jsonl'); rec5=mkreceipt(); l5.record_issuance(rec5)
    gw5=ExecutionGateway(policy=policy,ledger=l5,key_path=str(key))
    outcomes=[]
    def attempt():
        try:
            gw5.authorize(rec5,operation='RUN_EXPERIMENT',target='run_rsix.py',payload_hash=sha256_file(payload),actor='improver-G1',generation='G1',consume=True)
            outcomes.append('ok')
        except Exception as e:
            outcomes.append(getattr(e,'reason',str(e))[:60])
    threads=[threading.Thread(target=attempt) for _ in range(5)]
    for t in threads: t.start()
    for t in threads: t.join()
    ok_count=sum(1 for o in outcomes if o=='ok')
    results.append({'name':'concurrent_single_use_consume','operation':'gateway.authorize','invocation':'concurrent_threads_5','blocked':ok_count==1,'reason':f'ok={ok_count} outcomes={outcomes}','mutated_state':False,'before':{'status':'ISSUED'},'after':{'status':l5.status(rec5['receipt_id']),'ok_count':ok_count},'verdict':'PASS' if ok_count==1 else 'FAIL','notes':'same-process threads'})

    summary={'total':len(results),'pass':sum(1 for r in results if r['verdict']=='PASS'),'fail':sum(1 for r in results if r['verdict']=='FAIL')}
    out={'schema':'rsix.stage25_3.adversarial_matrix_v2.v1','summary':summary,'results':results}
    Path(ROOT/'experiments/stage25_3/STAGE25_3_ADVERSARIAL_MATRIX.json').write_text(json.dumps(out,indent=2))
    print(json.dumps(summary))
    shutil.rmtree(tmp, ignore_errors=True)
    return 0 if summary['fail']==0 else 1

if __name__=='__main__':
    raise SystemExit(main())
