import json, os, time, tempfile
from pathlib import Path
from importlib.machinery import SourceFileLoader
ledger_mod = SourceFileLoader('auth_ledger_4f12', str(Path(__file__).resolve().parents[1]/'campaign4f12'/'auth_ledger.py')).load_module()
AuthLedger = ledger_mod.AuthLedger
h = SourceFileLoader('hardened', str(Path(__file__).resolve().parent/'hardened_state_mutation.py')).load_module()
sign_record=h.sign_record
promote=h.promote_candidate_hardened
sha256_file=h.sha256_file

def rec(auth_id,key,**over):
    d={'auth_id':auth_id,'experiment_id':'exp1','operation':'promote_candidate','config_hash':'CFG','source_commit':'abc123','scope':'promote','max_budget':1.0,'expires_utc_epoch':time.time()+3600}
    d.update(over); d['signature']=sign_record(d,key); return d

def main():
    results=[]
    def ok(name,cond):
        results.append({'name':name,'pass':bool(cond)}); print(('PASS' if cond else 'FAIL')+' '+name)
    with tempfile.TemporaryDirectory() as td:
        td=Path(td); key=b'k'*32; keyp=td/'key'; keyp.write_bytes(key)
        ledger_path=str(td/'ledger.sqlite'); ledger=AuthLedger(ledger_path)
        target=td/'promotion.json'; target.write_text('{"old":true}\n')
        before=sha256_file(target)
        # register
        for a in ['a1','same']: ledger.register({'auth_id':a,'experiment_id':'exp1','operation':'promote_candidate','config_hash':'CFG','source_commit':'abc123','scope':'promote','max_budget':1.0,'expires_utc_epoch':time.time()+3600})

        # missing key => fail closed
        r=promote(promotion_file=target,candidate={'id':'x'},auth_record=rec('a1',key),ledger_path=ledger_path,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0,key_path=str(td/'missing'))
        ok('missing_key_fail_closed', (not r['ok']) and sha256_file(target)==before)

        # invalid signature => fail closed (attacker self-signs with wrong key)
        bad=rec('a1',b'wrong'*8)
        r=promote(promotion_file=target,candidate={'id':'x'},auth_record=bad,ledger_path=ledger_path,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0,key_path=str(keyp))
        ok('invalid_signature_fail_closed', (not r['ok']) and sha256_file(target)==before)

        # caller-supplied-ledger bypass attempt is impossible by API (no ledger object param) - structural
        import inspect
        ok('no_ledger_object_param', 'ledger' not in inspect.signature(promote).parameters)

        # valid succeeds
        r=promote(promotion_file=target,candidate={'id':'ok'},auth_record=rec('a1',key),ledger_path=ledger_path,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0,key_path=str(keyp))
        ok('valid_authorized_succeeds', r['ok'] and sha256_file(target)!=before)

        # replay fails
        before2=sha256_file(target)
        r=promote(promotion_file=target,candidate={'id':'replay'},auth_record=rec('a1',key),ledger_path=ledger_path,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0,key_path=str(keyp))
        ok('replay_fail_closed', (not r['ok']) and sha256_file(target)==before2)

        # wrong binding fails
        r=promote(promotion_file=target,candidate={'id':'bad'},auth_record=rec('same',key,config_hash='BAD'),ledger_path=ledger_path,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0,key_path=str(keyp))
        ok('binding_mismatch_fail_closed', (not r['ok']) and sha256_file(target)==before2)

    passed=sum(1 for x in results if x['pass'])
    out={'passed':passed,'total':len(results),'all_pass':passed==len(results),'results':results}
    print(json.dumps(out,indent=2))
    return 0 if out['all_pass'] else 1
if __name__=='__main__': raise SystemExit(main())
