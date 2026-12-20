import subprocess, sys, json
from pathlib import Path
root=Path(__file__).resolve().parents[2]
runners=[
 'run_rsix.py','run_campaign2.py','run_campaign3.py','run_campaign4_dev_pilot.py',
 'experiments/campaign4b/run_campaign4b_dev.py','experiments/campaign4b/run_campaign4b_dev_pilot_instrumented.py',
 'experiments/campaign4c/run_campaign4c_dev.py','experiments/campaign4b_confirmatory/run_promotion_gate_validation.py'
]
results=[]
for r in runners:
    p=root/r
    proc=subprocess.run([sys.executable,str(p)],capture_output=True,text=True,cwd=str(root))
    out=proc.stderr.strip() or proc.stdout.strip()
    ok_json=False
    denied=False
    try:
        j=json.loads(out.splitlines()[-1]) if out else {}
        ok_json=True
        denied=(j.get('ok') is False and ('AUTHORIZATION_REQUIRED' in str(j.get('error','')) or 'fail_closed' in str(j.get('error',''))))
    except Exception:
        j={'raw':out[-200:]}
    results.append({'runner':r,'exit_code':proc.returncode,'denied_before_compute':denied,'json':ok_json,'error':j.get('error')})
    print(r, 'DENIED=',denied, 'exit=',proc.returncode, 'err=',j.get('error'))
passed=sum(1 for x in results if x['denied_before_compute'])
print(json.dumps({'ok':passed==len(results),'passed':passed,'total':len(results)},indent=2))
sys.exit(0 if passed==len(results) else 1)
