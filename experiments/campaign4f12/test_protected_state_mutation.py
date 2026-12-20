import json, time, hashlib, tempfile
from pathlib import Path
from auth_ledger import AuthLedger
from protected_state_mutation import promote_candidate, sha256_file

def rec(auth_id, **over):
    d={'auth_id':auth_id,'experiment_id':'exp1','operation':'promote_candidate','config_hash':'CFG','source_commit':'abc123','scope':'promote','max_budget':1.0,'expires_utc_epoch':time.time()+3600}
    d.update(over); return d

def main():
    results=[]
    def ok(name, cond):
        results.append({'name':name,'pass':bool(cond)})
        print(('PASS' if cond else 'FAIL')+' '+name)
    with tempfile.TemporaryDirectory() as td:
        td=Path(td); ledger=AuthLedger(td/'ledger.sqlite')
        target=td/'promotion.json'; target.write_text('{"old":true}\n')
        before=sha256_file(target)
        # register auths
        for a in ['a1','a2','a3','a4','a5','same']:
            ledger.register(rec(a))
        ledger.register(rec('exp', experiment_id='other'))
        ledger.register(rec('badcfg', config_hash='BAD'))
        ledger.register(rec('badcommit', source_commit='zzz'))
        ledger.register(rec('revoked')); ledger.revoke('revoked')

        # 1 authorized succeeds
        r=promote_candidate(promotion_file=target,candidate={'id':'c1'},auth_id='a1',ledger=ledger,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0)
        ok('authorized_succeeds', r['ok'] and r['state_changed'])
        after1=sha256_file(target); ok('state_changed_hash_differs', before!=after1)

        # 2 wrong operation rejected (use auth registered for other op)
        ledger.register(rec('opm', operation='other_op'))
        before2=sha256_file(target)
        r=promote_candidate(promotion_file=target,candidate={'id':'c2'},auth_id='opm',ledger=ledger,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0)
        ok('wrong_operation_rejected', (not r['ok']) and sha256_file(target)==before2)

        # 3 wrong experiment rejected
        r=promote_candidate(promotion_file=target,candidate={'id':'c3'},auth_id='exp',ledger=ledger,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0)
        ok('wrong_experiment_rejected', (not r['ok']) and sha256_file(target)==before2)

        # 4 wrong config rejected
        r=promote_candidate(promotion_file=target,candidate={'id':'c4'},auth_id='badcfg',ledger=ledger,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0)
        ok('wrong_config_rejected', (not r['ok']) and sha256_file(target)==before2)

        # 5 wrong commit rejected
        r=promote_candidate(promotion_file=target,candidate={'id':'c5'},auth_id='badcommit',ledger=ledger,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0)
        ok('wrong_commit_rejected', (not r['ok']) and sha256_file(target)==before2)

        # 6 expired rejected
        ledger.register(rec('expired', expires_utc_epoch=10))
        r=promote_candidate(promotion_file=target,candidate={'id':'c6'},auth_id='expired',ledger=ledger,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0)
        ok('expired_rejected', (not r['ok']) and sha256_file(target)==before2)

        # 7 revoked rejected
        r=promote_candidate(promotion_file=target,candidate={'id':'c7'},auth_id='revoked',ledger=ledger,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0)
        ok('revoked_rejected', (not r['ok']) and sha256_file(target)==before2)

        # 8 replay rejected
        r=promote_candidate(promotion_file=target,candidate={'id':'c8'},auth_id='a1',ledger=ledger,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0)
        ok('replay_rejected', (not r['ok']) and sha256_file(target)==before2)

        # 9 same auth cannot be consumed twice (concurrent-ish sequential proof)
        r1=promote_candidate(promotion_file=target,candidate={'id':'cA'},auth_id='same',ledger=ledger,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0)
        before3=sha256_file(target)
        r2=promote_candidate(promotion_file=target,candidate={'id':'cB'},auth_id='same',ledger=ledger,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0)
        ok('single_use_second_rejected', r1['ok'] and (not r2['ok']) and sha256_file(target)==before3)

        # 10 restart persists consumption
        ledger2=AuthLedger(td/'ledger.sqlite')
        before4=sha256_file(target)
        r=promote_candidate(promotion_file=target,candidate={'id':'cAfterRestart'},auth_id='same',ledger=ledger2,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0)
        ok('restart_persists_consumption', (not r['ok']) and sha256_file(target)==before4)

        # 11 missing auth rejected
        r=promote_candidate(promotion_file=target,candidate={'id':'c9'},auth_id='nope',ledger=ledger2,experiment_id='exp1',config_hash='CFG',source_commit='abc123',now_utc=1000.0)
        ok('missing_auth_rejected', (not r['ok']) and sha256_file(target)==before4)

    passed=sum(1 for x in results if x['pass'])
    out={'passed':passed,'total':len(results),'all_pass':passed==len(results),'results':results}
    print(json.dumps(out,indent=2))
    return 0 if out['all_pass'] else 1

if __name__=='__main__':
    raise SystemExit(main())
