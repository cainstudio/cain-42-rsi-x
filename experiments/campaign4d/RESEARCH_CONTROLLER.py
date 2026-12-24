#!/usr/bin/env python3
import json, argparse, sys
from pathlib import Path

ALLOWED={'DRAFT','READY_FOR_DEVELOPMENT','DEVELOPMENT_RUNNING','DEVELOPMENT_COMPLETE','REDESIGN_REQUIRED','READY_FOR_FREEZE','FROZEN','AWAITING_AUTHORIZATION','CONFIRMATORY_RUNNING','CONFIRMATORY_COMPLETE','VERIFIED','PUBLISHED','BLOCKED','REJECTED'}

def validate_registry(reg):
    errs=[]
    for e in reg.get('experiments',[]):
        if e.get('state') not in ALLOWED: errs.append(f"invalid_state:{e.get('id')}:{e.get('state')}")
        # fail-closed guards
        if e.get('state')=='PUBLISHED' and not e.get('remote_verified', False):
            # allow historical if note says verified externally; but default fail-closed
            if 'remote' not in str(e.get('notes','')).lower():
                errs.append(f"published_without_remote_verified:{e.get('id')}")
        if e.get('state')=='CONFIRMATORY_RUNNING' and not e.get('authorization', False):
            errs.append(f"confirmatory_without_authorization:{e.get('id')}")
        if e.get('state')=='VERIFIED' and e.get('verifier_passed') is False:
            errs.append(f"verified_but_verifier_failed:{e.get('id')}")
    return errs

def validate_graph(graph):
    errs=[]
    ids={n['id'] for n in graph.get('nodes',[])}
    for edge in graph.get('edges',[]):
        # edges may reference artifact paths or node ids; only enforce node-id refs when looks like node
        if edge['from'].startswith('claim.') and edge['from'] not in ids: errs.append(f"missing_node:{edge['from']}")
        if edge['to'].startswith('claim.') and edge['to'] not in ids: errs.append(f"missing_node:{edge['to']}")
    # claims with strong status must have evidence
    for n in graph.get('nodes',[]):
        if n.get('type')=='claim' and n.get('status') in ('SUPPORTED','CONFIRMED') and not n.get('evidence'):
            errs.append(f"strong_claim_without_evidence:{n['id']}")
    return errs

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['validate'])
    ap.add_argument('--registry', required=True)
    ap.add_argument('--evidence', required=True)
    args=ap.parse_args()
    reg=json.loads(Path(args.registry).read_text())
    graph=json.loads(Path(args.evidence).read_text())
    errs=validate_registry(reg)+validate_graph(graph)
    out={'ok':len(errs)==0,'errors':errs,'n_experiments':len(reg.get('experiments',[])),'n_nodes':len(graph.get('nodes',[]))}
    print(json.dumps(out,indent=2))
    sys.exit(0 if not errs else 1)

if __name__=='__main__': main()
