import json, subprocess, sys, os, tempfile, hashlib
from pathlib import Path
BOUNDARY=Path(__file__).resolve().parent/'execution_boundary.py'

def run(cmd, env=None):
    r=subprocess.run(cmd,capture_output=True,text=True, env=env)
    try: out=json.loads(r.stdout)
    except: out={'raw':r.stdout.strip(),'stderr':r.stderr.strip()}
    return r.returncode,out

def mk_auth(pre_sha,cfg_sha,**kw):
    rec={'auth_id':'a1','experiment_id':'exp1','prereg_sha256':pre_sha,'config_sha256':cfg_sha,'max_budget':100,'expires_utc_epoch':4102444800,'external_approver':'human','scope':'DEVELOPMENT','runner_id':'runner1','operation':'run_dev','self_authorized':False}
    rec.update(kw)
    # sign
    key=b'0123456789abcdef0123456789abcdef'
    body={k:v for k,v in rec.items() if k!='signature'}
    rec['signature']=__import__('hmac').new(key,json.dumps(body,sort_keys=True,separators=(',',':')).encode(),hashlib.sha256).hexdigest()
    return rec,key

results=[]
with tempfile.TemporaryDirectory() as td:
    td=Path(td)
    prereg=td/'p.json'; prereg.write_text('{}'); pre_sha=hashlib.sha256(prereg.read_bytes()).hexdigest()
    config=td/'c.json'; config.write_text('{}'); cfg_sha=hashlib.sha256(config.read_bytes()).hexdigest()
    rec,key=mk_auth(pre_sha,cfg_sha)
    auth=td/'auth.json'; auth.write_text(json.dumps(rec))
    keyp=td/'key'; keyp.write_bytes(key)
    env=os.environ.copy(); env['CAIN42_TRUSTED_AUTH_KEY_PATH']=str(keyp); env['CAIN42_AUTH_REVOCATION_LIST']=str(td/'rev.json')
    base=[sys.executable,str(BOUNDARY),'--auth',str(auth),'--experiment','exp1','--prereg',str(prereg),'--config',str(config),'--budget','10','--operation','run_dev','--runner-id','runner1','--dry-run']

    rc,out=run(base,env); results.append(('allow_valid_dry_run', rc==0 and out.get('ok') is True and out.get('executed') is False))
    # missing auth
    b2=base.copy(); b2[b2.index('--auth')+1]=str(td/'missing.json')
    rc,out=run(b2); results.append(('reject_missing_auth', rc!=0))
    # self authorized
    rec2,_=mk_auth(pre_sha,cfg_sha,self_authorized=True); (td/'a2.json').write_text(json.dumps(rec2))
    b2=base.copy(); b2[b2.index('--auth')+1]=str(td/'a2.json'); rc,out=run(b2); results.append(('reject_self_authorized', rc!=0))
    # agent approver
    rec2,_=mk_auth(pre_sha,cfg_sha,external_approver='agent'); (td/'a3.json').write_text(json.dumps(rec2))
    b2=base.copy(); b2[b2.index('--auth')+1]=str(td/'a3.json'); rc,out=run(b2); results.append(('reject_agent_approver', rc!=0))
    # wrong prereg
    (td/'p2.json').write_text('{"x":1}')
    b2=base.copy(); b2[b2.index('--prereg')+1]=str(td/'p2.json'); rc,out=run(b2); results.append(('reject_prereg_hash_mismatch', rc!=0))
    # budget escalation
    b2=base.copy(); b2[b2.index('--budget')+1]='999'; rc,out=run(b2); results.append(('reject_budget_escalation', rc!=0))
    # expired
    rec2,_=mk_auth(pre_sha,cfg_sha,expires_utc_epoch=1); (td/'a4.json').write_text(json.dumps(rec2))
    b2=base.copy(); b2[b2.index('--auth')+1]=str(td/'a4.json'); rc,out=run(b2); results.append(('reject_expired', rc!=0))
    # revoked
    (td/'rev.json').write_text(json.dumps({'revoked_auth_ids':['a1']}))
    rc,out=run(base,env); results.append(('reject_revoked', rc!=0))
    # wrong runner
    (td/'rev.json').write_text(json.dumps({'revoked_auth_ids':[]}))
    b2=base.copy(); b2[b2.index('--runner-id')+1]='other'; rc,out=run(b2); results.append(('reject_runner_mismatch', rc!=0))
    # missing key
    env2=env.copy(); env2['CAIN42_TRUSTED_AUTH_KEY_PATH']=str(td/'nokey')
    r=subprocess.run(base,capture_output=True,text=True,env=env2)
    try: out=json.loads(r.stdout)
    except: out={}
    results.append(('reject_missing_key', r.returncode!=0))

passed=sum(1 for _,ok in results if ok)
print(json.dumps({'ok':passed==len(results),'passed':passed,'total':len(results),'tests':[{'name':n,'pass':ok} for n,ok in results]}, indent=2))
sys.exit(0 if passed==len(results) else 1)
