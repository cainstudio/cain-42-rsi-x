#!/usr/bin/env python3
import json, hashlib, subprocess, sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
required=[
 'experiments/campaign4f1/authorization_gate.py',
 'experiments/campaign4f1/run_experiment_gate.py',
 'experiments/campaign4f3/execution_boundary.py',
 'experiments/campaign4f4/EXECUTION_PATH_INVENTORY.json',
 'experiments/campaign4f4/CAMPAIGN4F4_REPORT.md',
 'experiments/campaign4f4/PROVENANCE_MANIFEST.json',
]
errors=[]
for r in required:
    if not (root/r).exists(): errors.append(f'missing:{r}')
# check integrated runners contain guard marker
integrated=json.loads((root/'experiments/campaign4f4/EXECUTION_PATH_INVENTORY.json').read_text())['integrated_and_syntax_ok']
for p in integrated:
    t=(root/p).read_text(errors='ignore') if (root/p).exists() else ''
    if 'Campaign 4F.3 universal execution boundary' not in t and p!='experiments/campaign4f1/run_experiment_gate.py':
        errors.append(f'guard_marker_missing:{p}')
# run gate tests
r=subprocess.run([sys.executable, str(root/'experiments/campaign4f1/tests/test_authorization_gate.py')], capture_output=True, text=True)
if r.returncode!=0: errors.append('gate_tests_failed')
out={'ok':len(errors)==0,'errors':errors,'gate_tests_rc':r.returncode}
print(json.dumps(out,indent=2))
sys.exit(0 if not errors else 1)
