import json, subprocess, sys, tempfile
from pathlib import Path

def run(data):
    tmp=Path(tempfile.mkdtemp())/'p.json'
    tmp.write_text(json.dumps(data))
    r=subprocess.run([sys.executable,'experiments/campaign4f19/validate_prereg.py',str(tmp)],capture_output=True,text=True)
    return json.loads(r.stdout)

base=json.loads(Path('experiments/campaign4f19/PREREG_DIAGNOSTIC_V2.json').read_text())
results=[]
results.append(('valid_prereg', run(base)['ok']==True))

bad=dict(base); bad.pop('decision_rules')
results.append(('missing_decision_rules', run(bad)['ok']==False))

bad=json.loads(json.dumps(base)); bad['evaluation']['salt']='RSIX-C4-DEV-2026-12-20'
results.append(('reused_exposed_salt', run(bad)['ok']==False))

bad=json.loads(json.dumps(base)); bad['evaluation']['discovery_seeds']=[7,8]
results.append(('reused_exposed_seeds', run(bad)['ok']==False))

bad=json.loads(json.dumps(base)); bad['primary_outcome'].pop('sesoi')
results.append(('missing_sesoi', run(bad)['ok']==False))

bad=json.loads(json.dumps(base)); bad['statistics']['bootstrap_samples']=100
results.append(('bootstrap_too_small', run(bad)['ok']==False))

bad=json.loads(json.dumps(base)); bad['budgets']['max_trials']=99
results.append(('budget_trials_mismatch', run(bad)['ok']==False))

ok=all(v for _,v in results)
print(json.dumps({'ok':ok,'results':results}, indent=2))
sys.exit(0 if ok else 1)
