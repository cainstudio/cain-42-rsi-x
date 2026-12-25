import json, subprocess, sys, os, tempfile
from pathlib import Path

GATE=Path(__file__).resolve().parents[1]/'execution_gate/runner_gate.py'

def run(cmd):
    r=subprocess.run(cmd,capture_output=True,text=True)
    try: out=json.loads(r.stdout)
    except: out={'raw':r.stdout,'stderr':r.stderr}
    return r.returncode, out

def base_auth(prereg_sha, config_sha):
    return {
        'experiment_id':'c4c_confirmatory',
        'prereg_sha256':prereg_sha,
        'config_sha256':config_sha,
        'max_budget_units':100,
        'authorized_scope':'CONFIRMATORY',
        'expires_utc':'2099-01-01T00:00:00Z',
        'revoked':False,
        'issued_by':'human_operator',
        'self_authorized':False
    }

results=[]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    prereg=td/'prereg.json'; prereg.write_text('{"p":1}')
    config=td/'config.json'; config.write_text('{"c":1}')
    import hashlib
    pre_sha=hashlib.sha256(prereg.read_bytes()).hexdigest()
    cfg_sha=hashlib.sha256(config.read_bytes()).hexdigest()
    ok_auth=td/'auth.json'; ok_auth.write_text(json.dumps(base_auth(pre_sha,cfg_sha)))
    cmd_base=[sys.executable,str(GATE),'--auth',str(ok_auth),'--experiment','c4c_confirmatory','--prereg',str(prereg),'--config',str(config),'--max-budget-units','100','--dry-run','--command','echo','hello']

    # 1 valid dry run
    rc,out=run(cmd_base)
    results.append(('allow_valid_dry_run', rc==0 and out.get('ok') is True and out.get('executed') is False))

    # 2 missing auth
    bad=cmd_base.copy(); bad[bad.index('--auth')+1]=str(td/'nope.json')
    rc,out=run(bad); results.append(('reject_missing_auth', rc!=0 and out.get('executed') is False))

    # 3 self authorized
    a=base_auth(pre_sha,cfg_sha); a['self_authorized']=True; (td/'a.json').write_text(json.dumps(a))
    bad=cmd_base.copy(); bad[bad.index('--auth')+1]=str(td/'a.json')
    rc,out=run(bad); results.append(('reject_self_authorized', rc!=0))

    # 4 invalid issuer
    a=base_auth(pre_sha,cfg_sha); a['issued_by']='agent'; (td/'b.json').write_text(json.dumps(a))
    bad=cmd_base.copy(); bad[bad.index('--auth')+1]=str(td/'b.json')
    rc,out=run(bad); results.append(('reject_agent_issuer', rc!=0))

    # 5 revoked
    a=base_auth(pre_sha,cfg_sha); a['revoked']=True; (td/'c.json').write_text(json.dumps(a))
    bad=cmd_base.copy(); bad[bad.index('--auth')+1]=str(td/'c.json')
    rc,out=run(bad); results.append(('reject_revoked', rc!=0))

    # 6 expired
    a=base_auth(pre_sha,cfg_sha); a['expires_utc']='2000-01-01T00:00:00Z'; (td/'d.json').write_text(json.dumps(a))
    bad=cmd_base.copy(); bad[bad.index('--auth')+1]=str(td/'d.json')
    rc,out=run(bad); results.append(('reject_expired', rc!=0))

    # 7 prereg hash mismatch
    (td/'prereg2.json').write_text('{"p":2}')
    bad=cmd_base.copy(); bad[bad.index('--prereg')+1]=str(td/'prereg2.json')
    rc,out=run(bad); results.append(('reject_prereg_hash_mismatch', rc!=0))

    # 8 config hash mismatch
    (td/'config2.json').write_text('{"c":2}')
    bad=cmd_base.copy(); bad[bad.index('--config')+1]=str(td/'config2.json')
    rc,out=run(bad); results.append(('reject_config_hash_mismatch', rc!=0))

    # 9 budget escalation
    bad=cmd_base.copy(); bad[bad.index('--max-budget-units')+1]='9999'
    rc,out=run(bad); results.append(('reject_budget_escalation', rc!=0))

    # 10 wrong scope
    a=base_auth(pre_sha,cfg_sha); a['authorized_scope']='DEV'; (td/'e.json').write_text(json.dumps(a))
    bad=cmd_base.copy(); bad[bad.index('--auth')+1]=str(td/'e.json')
    rc,out=run(bad); results.append(('reject_wrong_scope', rc!=0))

passed=sum(1 for _,ok in results if ok)
res={'ok':passed==len(results),'passed':passed,'total':len(results),'tests':[{'name':n,'pass':ok} for n,ok in results]}
print(json.dumps(res,indent=2))
sys.exit(0 if res['ok'] else 1)
