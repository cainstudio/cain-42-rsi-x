#!/usr/bin/env python3
import json, hashlib, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
reg=json.loads((ROOT/'experiments/stage25_33/CLAIM_REGISTRY.json').read_text())
errors=[]
for c in reg['claims']:
    if c['status'] in ('SUPPORTED','PASS'):
        for rel in c.get('required_evidence',[]):
            p=ROOT/rel
            if not p.exists():
                errors.append(f"{c['id']}: missing evidence {rel}")
        # commands not auto-run here; require explicit --run
if '--run' in sys.argv:
    for c in reg['claims']:
        for cmd in c.get('verification_commands',[]):
            r=subprocess.run(cmd, cwd=str(ROOT), shell=True, capture_output=True, text=True)
            if r.returncode!=0:
                errors.append(f"{c['id']}: command failed: {cmd}")
# README consistency check
readme=(ROOT/'README.md').read_text().lower()
if 'rsi-x closure: not established' not in readme:
    errors.append('README missing RSI-X CLOSURE: NOT ESTABLISHED')
if 'external replication: not established' not in readme:
    errors.append('README missing EXTERNAL REPLICATION: NOT ESTABLISHED')
out={'ok':len(errors)==0,'errors':errors,'claims_checked':len(reg['claims'])}
print(json.dumps(out,indent=2))
raise SystemExit(0 if not errors else 1)
