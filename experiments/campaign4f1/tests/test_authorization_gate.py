import json, os, time, hashlib, hmac, subprocess, sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from authorization_gate import sign_record, authorize

def canon(obj): return json.dumps(obj, sort_keys=True, separators=(',',':')).encode()

def make_record(key, **over):
    rec={
        'auth_id':'auth-001','experiment_id':'exp-c4d-confirm','prereg_sha256':'PRE','config_sha256':'CFG',
        'max_budget':100.0,'expires_utc_epoch':time.time()+3600,'external_approver':'human-operator','scope':'confirmatory',
    }
    rec.update(over)
    rec['signature']=sign_record(rec,key)
    return rec

def run_gate(args, env=None):
    e=os.environ.copy(); 
    if env: e.update(env)
    r=subprocess.run([sys.executable,str(ROOT/'run_experiment_gate.py')]+args,capture_output=True,text=True,env=e)
    return r.returncode, json.loads(r.stdout) if r.stdout.strip() else {'stderr':r.stderr}

def main(tmp):
    tmp=Path(tmp)
    key=b'super-secret-key-outside-repo-123456'
    keyp=tmp/'key'; keyp.write_bytes(key)
    prereg=tmp/'prereg.json'; prereg.write_text('{}')
    cfg=tmp/'cfg.json'; cfg.write_text('{}')
    pre_sha=hashlib.sha256(prereg.read_bytes()).hexdigest()
    cfg_sha=hashlib.sha256(cfg.read_bytes()).hexdigest()
    base=['--mode','confirmatory','--experiment-id','exp-c4d-confirm','--prereg',str(prereg),'--config',str(cfg),'--requested-budget','50']
    env={'CAIN42_TRUSTED_AUTH_KEY_PATH':str(keyp),'CAIN42_AUTH_REVOCATION_LIST':str(tmp/'rev.json')}

    results=[]
    def ok(name, cond, detail=None):
        results.append({'name':name,'pass':bool(cond),'detail':detail})
        print(('PASS' if cond else 'FAIL')+' '+name+(' :: '+str(detail) if detail and not cond else ''))

    # no auth record
    code,out=run_gate(base,env); ok('reject_no_auth_record', code!=0 and not out.get('ok'))
    # valid
    rec=make_record(key, prereg_sha256=pre_sha, config_sha256=cfg_sha)
    authp=tmp/'auth.json'; authp.write_text(json.dumps(rec))
    code,out=run_gate(base+['--auth-record',str(authp)],env); ok('accept_valid_auth', code==0 and out.get('ok')==True)
    # self-authorization
    rec=make_record(key, prereg_sha256=pre_sha, config_sha256=cfg_sha, external_approver='agent')
    authp.write_text(json.dumps(rec)); code,out=run_gate(base+['--auth-record',str(authp)],env)
    ok('reject_self_approver_agent', code!=0)
    # altered record (budget) but old signature
    rec=make_record(key, prereg_sha256=pre_sha, config_sha256=cfg_sha); rec['max_budget']=9999
    authp.write_text(json.dumps(rec)); code,out=run_gate(base+['--auth-record',str(authp)],env)
    ok('reject_tampered_record', code!=0)
    # expired
    rec=make_record(key, prereg_sha256=pre_sha, config_sha256=cfg_sha, expires_utc_epoch=time.time()-10)
    authp.write_text(json.dumps(rec)); code,out=run_gate(base+['--auth-record',str(authp)],env)
    ok('reject_expired', code!=0)
    # revoked
    rec=make_record(key, prereg_sha256=pre_sha, config_sha256=cfg_sha, auth_id='auth-revoked')
    (tmp/'rev.json').write_text(json.dumps({'revoked_auth_ids':['auth-revoked']}))
    authp.write_text(json.dumps(rec)); code,out=run_gate(base+['--auth-record',str(authp)],env)
    ok('reject_revoked', code!=0)
    # changed prereg (hash mismatch)
    (tmp/'rev.json').write_text(json.dumps({'revoked_auth_ids':[]}))
    rec=make_record(key, prereg_sha256='WRONG', config_sha256=cfg_sha)
    authp.write_text(json.dumps(rec)); code,out=run_gate(base+['--auth-record',str(authp)],env)
    ok('reject_prereg_hash_mismatch', code!=0)
    # budget escalation
    rec=make_record(key, prereg_sha256=pre_sha, config_sha256=cfg_sha, max_budget=10)
    authp.write_text(json.dumps(rec)); code,out=run_gate(base+['--auth-record',str(authp)],env)
    ok('reject_budget_escalation', code!=0)
    # missing key (agent cannot self-authorize)
    rec=make_record(key, prereg_sha256=pre_sha, config_sha256=cfg_sha)
    authp.write_text(json.dumps(rec)); code,out=run_gate(base+['--auth-record',str(authp)],{'CAIN42_TRUSTED_AUTH_KEY_PATH':str(tmp/'missing-key')})
    ok('reject_missing_trusted_key', code!=0)

    passed=sum(1 for r in results if r['pass'])
    print(json.dumps({'passed':passed,'total':len(results),'all_pass':passed==len(results)}))
    return 0 if passed==len(results) else 1

if __name__=='__main__':
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        raise SystemExit(main(td))
