import json, subprocess, sys, os, tempfile, shutil
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
CTRL=ROOT/'experiments/campaign4d/RESEARCH_CONTROLLER.py'
GRAPH=ROOT/'experiments/campaign4d/EVIDENCE_GRAPH.json'

def run_validate(reg):
    with tempfile.NamedTemporaryFile('w',suffix='.json',delete=False) as f:
        json.dump(reg,f); name=f.name
    try:
        r=subprocess.run([sys.executable,str(CTRL),'validate','--registry',name,'--evidence',str(GRAPH)],capture_output=True,text=True)
        out=json.loads(r.stdout)
        return r.returncode, out
    finally:
        os.unlink(name)

def base_reg(state, **kw):
    e={'id':'test','state':state,'notes':''}
    e.update(kw)
    return {'schema':'test','experiments':[e]}

tests=[]
# 1 unauthorized confirmatory
rc,out=run_validate(base_reg('CONFIRMATORY_RUNNING', authorization=False))
tests.append(('reject_confirmatory_without_authorization', rc!=0 and not out['ok']))
# 2 published without remote verified
rc,out=run_validate(base_reg('PUBLISHED', remote_verified=False))
tests.append(('reject_published_without_remote_verified', rc!=0))
# 3 verified but verifier failed
rc,out=run_validate(base_reg('VERIFIED', verifier_passed=False))
tests.append(('reject_verified_when_verifier_failed', rc!=0))
# 4 invalid state
rc,out=run_validate(base_reg('MAGIC_SUCCESS'))
tests.append(('reject_invalid_state', rc!=0))
# 5 valid blocked state
rc,out=run_validate(base_reg('BLOCKED'))
tests.append(('accept_blocked_with_evidence_note', rc==0 and out['ok']))
# 6 valid development complete
rc,out=run_validate(base_reg('DEVELOPMENT_COMPLETE'))
tests.append(('accept_development_complete', rc==0))

passed=sum(1 for _,ok in tests if ok)
res={'ok':passed==len(tests),'passed':passed,'total':len(tests),'tests':[{'name':n,'pass':ok} for n,ok in tests]}
print(json.dumps(res,indent=2))
sys.exit(0 if res['ok'] else 1)
