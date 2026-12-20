#!/usr/bin/env python3
import json, sys
from pathlib import Path
root=Path(__file__).resolve().parents[2]
graph=json.loads((Path(__file__).resolve().parent/'EVIDENCE_GRAPH.json').read_text())
errs=[]
ids={n['id'] for n in graph.get('nodes',[])}
for n in graph.get('nodes',[]):
    if n.get('type')=='claim' and n.get('status') in ('SUPPORTED','CONFIRMED') and not n.get('evidence'):
        errs.append(f'strong_claim_without_evidence:{n["id"]}')
    for ev in n.get('evidence',[]):
        # evidence paths may be relative to RSI-X root or to campaign folder; check both
        p1=root/ev
        p2=Path(__file__).resolve().parent/ev
        if not p1.exists() and not p2.exists():
            errs.append(f'missing_evidence:{n["id"]}:{ev}')
for e in graph.get('edges',[]):
    if e['from'].startswith('claim.') and e['from'] not in ids: errs.append(f'missing_from:{e["from"]}')
    if e['to'].startswith('claim.') and e['to'] not in ids: errs.append(f'missing_to:{e["to"]}')
out={'ok':len(errs)==0,'errors':errs,'n_nodes':len(graph.get('nodes',[])),'n_edges':len(graph.get('edges',[]))}
print(json.dumps(out,indent=2))
sys.exit(0 if not errs else 1)
