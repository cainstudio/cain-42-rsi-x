#!/usr/bin/env python3
import json, hashlib, sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
g=json.loads((root/'experiments/campaign4d/EVIDENCE_GRAPH.json').read_text())
errors=[]; checks=0
for c in g.get('claims',[]):
    for e in c.get('evidence',[]):
        if e.startswith('(remote)'): continue
        checks+=1
        p=root/e
        if not p.exists():
            errors.append(f"missing_evidence:{c['id']}:{e}")
# hash check for inventory-linked files
inv_p=root/'experiments/campaign4d/RECOVERY_INVENTORY.json'
if inv_p.exists():
    inv=json.loads(inv_p.read_text())
    for item in inv.get('items',[]):
        pth=item.get('path'); h=item.get('sha256')
        if not pth or h is None or pth.startswith('(remote)'): continue
        p=root/pth
        if not p.exists(): errors.append(f"inventory_missing:{pth}"); continue
        checks+=1
        got=hashlib.sha256(p.read_bytes()).hexdigest()
        if got!=h: errors.append(f"hash_mismatch:{pth}:{h}:{got}")
res={'ok':len(errors)==0,'checks':checks,'errors':errors}
print(json.dumps(res,indent=2))
sys.exit(0 if res['ok'] else 1)
