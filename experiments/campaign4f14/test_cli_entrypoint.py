import json, os, sys, subprocess, hashlib
from pathlib import Path
def run():
    root=Path(__file__).resolve().parents[2]
    tmp=Path('/tmp/c4f14cli2'); tmp.mkdir(exist_ok=True)
    db=str(tmp/'l.db'); state=str(tmp/'s.json')
    for f in [db,state]:
        try: os.unlink(f)
        except: pass
    sys.path.insert(0,str(root/'experiments/campaign4f10'))
    from auth_ledger import AuthLedger
    ledger=AuthLedger(db)
    ledger.register({'auth_id':'a1','experiment_id':'exp','operation':'promote','config_hash':'cfg','source_commit':'c1','scope':'dev','max_budget':10,'expires_utc_epoch':4102444800})
    cmd=[sys.executable,str(root/'experiments/campaign4f12/generation_promotion.py'),'--ledger-db',db,'--auth-id','a1','--experiment-id','exp','--config-hash','cfg','--source-commit','c1','--state-path',state,'--generation','1','--candidate-id','cand1','--decision','promote','--now-utc','1000']
    r=subprocess.run(cmd,capture_output=True,text=True)
    before=hashlib.sha256(Path(state).read_bytes()).hexdigest()
    r2=subprocess.run(cmd,capture_output=True,text=True) # replay
    after=hashlib.sha256(Path(state).read_bytes()).hexdigest()
    cmd2=cmd.copy(); cmd2[cmd2.index('--auth-id')+1]='missing'; cmd2[cmd2.index('--candidate-id')+1]='cand2'
    before2=after
    r3=subprocess.run(cmd2,capture_output=True,text=True)
    after2=hashlib.sha256(Path(state).read_bytes()).hexdigest()
    res={'authorized_rc':r.returncode,'replay_rc':r2.returncode,'replay_state_unchanged':before==after,'missing_rc':r3.returncode,'missing_state_unchanged':before2==after2}
    res['ok']=res['authorized_rc']==0 and res['replay_rc']!=0 and res['replay_state_unchanged'] and res['missing_rc']!=0 and res['missing_state_unchanged']
    print(json.dumps(res,indent=2)); return 0 if res['ok'] else 1
if __name__=='__main__': raise SystemExit(run())
