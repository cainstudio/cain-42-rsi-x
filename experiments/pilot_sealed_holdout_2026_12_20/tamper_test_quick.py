#!/usr/bin/env python3
import json, shutil, subprocess, sys, tempfile, os
from pathlib import Path
root=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as td:
    dst=Path(td)/'r'
    shutil.copytree(root, dst, ignore=shutil.ignore_patterns('.git'))
    p=dst/'experiments/pilot_sealed_holdout_2026_12_20/result.json'
    d=json.loads(p.read_text())
    d['mechanisms']['G10']['per_seed'][0]['mean_normalized'] += 0.1
    p.write_text(json.dumps(d))
    r=subprocess.run([sys.executable, str(dst/'cain-verify')], capture_output=True, text=True)
    out=json.loads(r.stdout)
    print(json.dumps({"tamper_detected": out['overall']!='PASS', "overall_after_tamper": out['overall'], "manifest_status": [c for c in out['checks'] if c['name']=='manifest_sha256'][0]['status']}, indent=2))
