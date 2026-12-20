#!/usr/bin/env python3
import json, hashlib, sys
from pathlib import Path
root=Path(__file__).resolve().parent
required=['CAMPAIGN4C_AUDIT.md','CAMPAIGN4C_INSTRUMENTATION_SPEC.md','CAMPAIGN4C_BASELINE_SPECIFICATION.md','CAMPAIGN4C_STATISTICAL_DESIGN.md','CAMPAIGN4C_PREREGISTRATION_DRAFT.json','CAMPAIGN4C_POWER_REPORT.json','CAMPAIGN4C_TASK_REGISTRY.json','CAMPAIGN4C_SEED_REGISTRY.json','CAMPAIGN4C_COMPUTE_ACCOUNTING.json','CAMPAIGN4C_CANDIDATE_LIFECYCLE.json','CAMPAIGN4C_DISCOVERY_RUNS.json','CAMPAIGN4C_INVENTION_HISTORY.json','CAMPAIGN4C_RESULTS.json','CAMPAIGN4C_REPORT.md','CAMPAIGN4C_FAILURE_ANALYSIS.md','CAMPAIGN4C_LIMITATIONS.md','CAMPAIGN4C_STATUS.json','SHA256SUMS.txt']
errs=[]
for name in required:
    if not (root/name).exists(): errs.append(f'missing:{name}')
# sha256
for line in (root/'SHA256SUMS.txt').read_text().splitlines():
    if not line.strip(): continue
    h,_,p=line.partition('  ')
    p=p.strip(); fp=root/p
    if not fp.exists(): errs.append(f'sum_missing:{p}'); continue
    got=hashlib.sha256(fp.read_bytes()).hexdigest()
    if got!=h: errs.append(f'sum_mismatch:{p}')
# basic consistency
r=json.loads((root/'CAMPAIGN4C_RESULTS.json').read_text())
lc=json.loads((root/'CAMPAIGN4C_CANDIDATE_LIFECYCLE.json').read_text())
if lc['n_records']!=len(lc['records']): errs.append('lifecycle_count_mismatch')
if lc['n_records']!=r['n_trials']*4: errs.append('lifecycle_expected_4_methods_per_trial')
status=json.loads((root/'CAMPAIGN4C_STATUS.json').read_text())
if status.get('status')!='DEVELOPMENT_ONLY_PARTIAL_UNDERPOWERED_NO_PROMOTION': errs.append('status_not_dev_only')
out={'ok':len(errs)==0,'errors':errs,'n_required':len(required),'n_lifecycle_records':lc['n_records']}
print(json.dumps(out,indent=2))
sys.exit(0 if not errs else 1)
