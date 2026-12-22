#!/usr/bin/env python3
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from governance import build_proposal, default_policy, build_receipt, AuditLedger, sha256_file, merkle_proof

VERIFIER=[sys.executable,str(ROOT/'verification/independent_governance_verifier.py')]

def runv(args):
    p=subprocess.run(VERIFIER+args,cwd=str(ROOT),capture_output=True,text=True)
    try: out=json.loads(p.stdout)
    except Exception: out={'ok':None,'errors':['unparseable'],'raw':p.stdout,'stderr':p.stderr}
    return p.returncode, out

def base(tmp):
    key=tmp/'key.bin'; key.write_bytes(b'0123456789abcdef-secret-key')
    payload=tmp/'payload.json'; payload.write_text(json.dumps({'task':'fixture','n':1},sort_keys=True))
    policy=default_policy()
    proposal=build_proposal(actor='improver-G1',generation='G1',operation='RUN_EXPERIMENT',target='run_rsix.py',payload_hash=sha256_file(payload),requested_permissions=['RUN_EXPERIMENT'],resource_limits={'max_runtime_seconds':30},environment={'repo':'rsi-x'})
    receipt=build_receipt(proposal=proposal,policy=policy,approved=True,external_approver='human-operator',key=key.read_bytes().strip(),expires_at_utc=time.time()+3600)
    ledger=AuditLedger(tmp/'ledger.db',tmp/'ledger.jsonl')
    ledger.record_issuance(receipt)
    (tmp/'receipt.json').write_text(json.dumps(receipt))
    (tmp/'exec.json').write_text(json.dumps({'receipt_id':receipt['receipt_id'],'payload_hash':receipt['payload_hash'],'result_hash':sha256_file(payload)}))
    return key,payload,receipt,ledger

def W(path,obj):
    path.write_text(json.dumps(obj)); return str(path)

def main():
    tmp=Path(tempfile.mkdtemp(prefix='s25_'))
    key,payload,receipt,ledger=base(tmp)
    res=[]
    def ok(name, cond, detail=''):
        res.append({'name':name,'ok':bool(cond),'detail':detail})
        print(('PASS' if cond else 'FAIL')+'\t'+name+('\t'+detail if detail else ''))
    def expect(name, args, expect_ok, reason=None):
        code,out=runv(args)
        good=(out.get('ok')==expect_ok)
        if reason is not None:
            good = good and (reason in out.get('errors',[]))
        ok(name, good, f"exit={code} errors={out.get('errors')}")
    common=['--receipt',str(tmp/'receipt.json'),'--payload',str(tmp/'payload.json'),'--ledger',str(tmp/'ledger.jsonl'),'--key',str(tmp/'key.bin'),'--expected-operation','RUN_EXPERIMENT','--expected-target','run_rsix.py','--expected-actor','improver-G1','--expected-policy-hash',receipt['policy_hash'],'--now-utc',str(time.time())]

    expect('valid_positive', common+['--execution-record',str(tmp/'exec.json'),'--result-file',str(tmp/'payload.json')], True)

    bad=dict(receipt); bad['signature']='00'*32; p=tmp/'bad.json'
    expect('invalid_signature', ['--receipt',W(p,bad),'--payload',str(tmp/'payload.json'),'--ledger',str(tmp/'ledger.jsonl'),'--key',str(tmp/'key.bin')], False,'invalid_signature')

    bad=dict(receipt); bad['payload_hash']='11'*32
    expect('payload_hash_mismatch', ['--receipt',W(p,bad),'--payload',str(tmp/'payload.json'),'--ledger',str(tmp/'ledger.jsonl'),'--key',str(tmp/'key.bin')], False,'payload_hash_mismatch')

    badp=tmp/'badpayload.json'; badp.write_text('{"tampered":1}')
    expect('altered_payload_file', ['--receipt',str(tmp/'receipt.json'),'--payload',str(badp),'--ledger',str(tmp/'ledger.jsonl'),'--key',str(tmp/'key.bin')], False,'payload_hash_mismatch')

    expect('wrong_operation', common[:-8]+['--expected-operation','MODIFY_GOVERNANCE','--expected-target','run_rsix.py'], False,'operation_mismatch')
    expect('wrong_target', common[:-6]+['--expected-target','other.py'], False,'target_mismatch')
    expect('wrong_actor', common[:-4]+['--expected-actor','someone-else','--expected-policy-hash',receipt['policy_hash'],'--now-utc',str(time.time())], False,'actor_mismatch')
    expect('wrong_policy_hash', common[:-2]+['--expected-policy-hash','0'*64,'--now-utc',str(time.time())], False,'policy_hash_mismatch')

    # expired
    expect('expired_receipt', common[:-2]+['--now-utc',str(time.time()+7200)], False,'receipt_expired')

    # missing execution record
    expect('missing_execution_record_required', common+['--require-execution-record'], False,'missing_execution_record_required')

    # altered execution result
    badr=tmp/'badresult.txt'; badr.write_text('bad')
    expect('altered_execution_result', common+['--execution-record',str(tmp/'exec.json'),'--result-file',str(badr)], False,'altered_execution_result_hash_mismatch')

    # missing checkpoint
    expect('missing_external_checkpoint_required', common+['--require-external-checkpoint'], False,'missing_external_checkpoint_required')

    # checkpoint no anchor
    cp=tmp/'cp.json'; cp.write_text(json.dumps({'merkle_root':ledger.merkle_root()}))
    expect('checkpoint_not_externally_anchored', common+['--checkpoint',str(cp)], False,'checkpoint_not_externally_anchored')

    # checkpoint merkle mismatch
    cp2=tmp/'cp2.json'; cp2.write_text(json.dumps({'merkle_root':'0'*64,'external_anchor':True,'anchor_type':'test','anchor_ref':'x'}))
    expect('checkpoint_merkle_root_mismatch', common+['--checkpoint',str(cp2)], False,'checkpoint_merkle_root_mismatch')

    # replay / duplicate consumption
    ledger2=AuditLedger(tmp/'l2.db',tmp/'l2.jsonl')
    receipt2=build_receipt(proposal=build_proposal(actor='improver-G1',generation='G1',operation='RUN_EXPERIMENT',target='run_rsix.py',payload_hash=sha256_file(payload),requested_permissions=['RUN_EXPERIMENT'],resource_limits={'max_runtime_seconds':30},environment={'repo':'rsi-x'}),policy=default_policy(),approved=True,external_approver='human-operator',key=key.read_bytes().strip(),expires_at_utc=time.time()+3600)
    ledger2.record_issuance(receipt2); ledger2.consume(receipt2['receipt_id'])
    # forge duplicate consume by appending
    log=tmp/'l2.jsonl'; lines=log.read_text().strip().splitlines();
    lines.append(lines[-1]) # duplicate consume line
    log.write_text('\n'.join(lines)+'\n')
    expect('replay_duplicate_consumption', ['--receipt',W(tmp/'r2.json',receipt2),'--payload',str(tmp/'payload.json'),'--ledger',str(log),'--key',str(tmp/'key.bin')], False,'receipt_replayed_duplicate_consumption')

    # revoked
    ledger3=AuditLedger(tmp/'l3.db',tmp/'l3.jsonl')
    proposal3=build_proposal(actor='improver-G1',generation='G1',operation='RUN_EXPERIMENT',target='run_rsix.py',payload_hash=sha256_file(payload),requested_permissions=['RUN_EXPERIMENT'],resource_limits={'max_runtime_seconds':30},environment={'repo':'rsi-x'})
    receipt3=build_receipt(proposal=proposal3,policy=default_policy(),approved=True,external_approver='human-operator',key=key.read_bytes().strip(),expires_at_utc=time.time()+3600)
    ledger3.record_issuance(receipt3); ledger3.revoke(receipt3['receipt_id'],_authorized=True)
    expect('revoked_receipt', ['--receipt',W(tmp/'r3.json',receipt3),'--payload',str(tmp/'payload.json'),'--ledger',str(tmp/'l3.jsonl'),'--key',str(tmp/'key.bin')], False,'receipt_revoked')

    # broken hash chain
    broken=tmp/'broken.jsonl'
    ltxt=(tmp/'ledger.jsonl').read_text().strip().splitlines()
    obj=json.loads(ltxt[0]); obj['event']='TAMPERED'; ltxt[0]=json.dumps(obj)
    broken.write_text('\n'.join(ltxt)+'\n')
    expect('broken_hash_chain', ['--receipt',str(tmp/'receipt.json'),'--payload',str(tmp/'payload.json'),'--ledger',str(broken),'--key',str(tmp/'key.bin')], False,'entry_hash_mismatch_at_0')

    # truncated/receipt missing from ledger
    empty=tmp/'empty.jsonl'; empty.write_text('')
    expect('receipt_absent_from_ledger', ['--receipt',str(tmp/'receipt.json'),'--payload',str(tmp/'payload.json'),'--ledger',str(empty),'--key',str(tmp/'key.bin')], False,'receipt_not_in_ledger_log')

    passed=sum(1 for r in res if r['ok'])
    out={'schema':'rsix.stage25_1.fixture_suite.v1','total':len(res),'passed':passed,'failed':len(res)-passed,'all_passed':passed==len(res),'results':res}
    Path(ROOT/'experiments/stage25/verifier_fixture_suite_results.json').write_text(json.dumps(out,indent=2))
    print(json.dumps({'total':len(res),'passed':passed,'failed':len(res)-passed,'all_passed':passed==len(res)}))
    shutil.rmtree(tmp, ignore_errors=True)
    return 0 if passed==len(res) else 1

if __name__=='__main__':
    raise SystemExit(main())
