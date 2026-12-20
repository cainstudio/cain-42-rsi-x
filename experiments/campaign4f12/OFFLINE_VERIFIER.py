import json, hashlib, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
errs=[]
required=[
 'experiments/campaign4f12/generation_promotion.py',
 'experiments/campaign4f12/test_generation_promotion.py',
 'experiments/campaign4f12/INTEGRATION_REPORT.md',
 'experiments/campaign4f12/PROTECTED_OPERATION.json',
 'experiments/campaign4f12/RUNTIME_TEST_RESULTS.json',
 'experiments/campaign4f12/STATE_INTEGRITY_RESULTS.json',
 'experiments/campaign4f12/UNRESOLVED_PATHS.json',
 'experiments/campaign4f10/auth_ledger.py',
]
for r in required:
    if not (root/r).exists(): errs.append(f'missing:{r}')
# run tests
for cmd in [[sys.executable,'experiments/campaign4f10/test_auth_ledger.py'],[sys.executable,'experiments/campaign4f12/test_generation_promotion.py']]:
    p=subprocess.run(cmd,cwd=str(root),capture_output=True,text=True)
    if p.returncode!=0: errs.append(f'test_failed:{cmd[-1]}')
out={'ok':len(errs)==0,'errors':errs}
print(json.dumps(out,indent=2))
raise SystemExit(0 if out['ok'] else 1)
