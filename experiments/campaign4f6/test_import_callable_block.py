import subprocess, sys, json
from pathlib import Path
root=Path(__file__).resolve().parents[2]
# test import-callable bypass: calling main() directly (not CLI __main__) must be blocked
tests=[
 ("run_campaign4_dev_pilot", "from run_campaign4_dev_pilot import main; main()", "run_campaign4_dev_pilot.py"),
 ("run_campaign3", "from run_campaign3 import main; main()", "run_campaign3.py"),
 ("run_campaign2", "from run_campaign2 import main; main(__import__('pathlib').Path('.'))", "run_campaign2.py"),
 ("run_rsix", "from run_rsix import run_all; run_all(__import__('pathlib').Path('.'))", "run_rsix.py"),
]
results=[]
for name, code, runner in tests:
    proc=subprocess.run([sys.executable,'-c',code],capture_output=True,text=True,cwd=str(root))
    out=(proc.stderr.strip() or proc.stdout.strip())
    denied=False; err=None
    try:
        j=json.loads(out.splitlines()[-1]) if out else {}
        err=j.get('error'); denied=(j.get('ok') is False and ('AUTHORIZATION_REQUIRED' in str(err) or 'fail_closed' in str(err)))
    except Exception:
        pass
    results.append({'name':name,'runner':runner,'denied_before_compute':denied,'exit_code':proc.returncode,'error':err})
    print(name,'DENIED=',denied,'err=',err)
passed=sum(1 for r in results if r['denied_before_compute'])
print(json.dumps({'ok':passed==len(results),'passed':passed,'total':len(results)},indent=2))
sys.exit(0 if passed==len(results) else 1)
