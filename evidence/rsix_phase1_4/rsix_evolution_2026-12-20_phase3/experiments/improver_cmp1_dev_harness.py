#!/usr/bin/env python3
"""IMPROVER-CMP-1 DEV harness (NOT CONFIRMATORY).

Compares v1 vs v2 vs ablations on known-failure pilot decisions.
Labels all output DEV_ONLY_NOT_CONFIRMATORY. No unseen confirmatory claims.
"""
import json, glob, os, sys, copy, hashlib
BASE20='/root/la-rsix-2026-12-18/30_new_evidence/rsix_evolution_2026-12-20'
PH2='/root/la-rsix-2026-12-18/30_new_evidence/rsix_evolution_2026-12-20_phase2'
sys.path.insert(0, os.path.join(BASE20,'code'))
sys.path.insert(0, os.path.join(PH2,'code'))
import gate_improver as V1
import gate_improver_v2 as V2

def load_decisions():
    ds=[]
    for p in sorted(glob.glob(os.path.join(BASE20,'evidence/decisions/pgate1_tol_*_decision.json'))):
        d=json.load(open(p)); d['_file']=os.path.basename(p); ds.append(d)
    return ds

def first_fail_cost(decision, transfer_first=False):
    order = V2.FAIL_FAST_ORDER
    crits = list(decision.get('criteria',[]))
    if transfer_first:
        crits = sorted(crits, key=lambda c:(order.get(c.get('kind'),99), c.get('id','')))
    for i,c in enumerate(crits,1):
        if not c.get('passed'):
            return {'cost':i,'criterion':c.get('id'),'kind':c.get('kind')}
    return {'cost':len(crits)+1,'criterion':None,'kind':None}

def arm_v1(decisions, candidates, budget):
    # no memory, no transfer-first, no uncertainty
    mem = V2.FailureMemory() # unused
    alloc=[]
    for i,c in enumerate(candidates):
        alloc.append({'candidate':c['candidate'],'allocated': i < budget,'skipped_by_memory':None})
    per=[]
    for d in decisions:
        ff=first_fail_cost(d, transfer_first=False)
        diag=V1.diagnose(d)
        per.append({'decision':d['_file'],'first_fail':ff,'n_actions':len(diag['actions']),'has_memory':False,'has_uncertainty':False})
    return {'arm':'A_v1_frozen','per_decision':per,'allocation':alloc,'wasted_on_known_bad':sum(1 for a in alloc if a['allocated'] and a['candidate'].startswith('PGATE-1'))}

def arm_v2(decisions, candidates, budget, use_memory=True, use_transfer_first=True, use_uncertainty=True, name='B_v2_full'):
    mem = V2.FailureMemory()
    # seed memory with seen failures
    for d in decisions:
        mem.remember('PGATE-1 LIB_COSTGATE (cost-aware promotion gate) - PILOT SCREEN', d)
    alloc=[]
    selected=0
    for c in candidates:
        block=None
        if use_memory:
            fake={'criteria':[{'id':f} for f in c.get('known_failures',[])]}
            if c.get('known_failures'): block=mem.known_block(c['candidate'], fake)
        if block:
            alloc.append({'candidate':c['candidate'],'allocated':False,'skipped_by_memory':block['reason']})
        elif selected < budget:
            alloc.append({'candidate':c['candidate'],'allocated':True,'skipped_by_memory':None}); selected+=1
        else:
            alloc.append({'candidate':c['candidate'],'allocated':False,'skipped_by_memory':None})
    per=[]
    for d in decisions:
        ff=first_fail_cost(d, transfer_first=use_transfer_first)
        diag=V2.diagnose_v2(d, memory=mem if use_memory else None, candidate='PGATE-1 LIB_COSTGATE (cost-aware promotion gate) - PILOT SCREEN')
        unc = diag['uncertainty'] if use_uncertainty else {'issues':[],'defer_for_power':False}
        per.append({'decision':d['_file'],'first_fail':ff,'n_actions':len(diag['actions']),'has_memory':diag['memory_block'] is not None,'has_uncertainty':len(unc['issues'])>0})
    wasted=sum(1 for a in alloc if a['allocated'] and a['candidate'].startswith('PGATE-1'))
    return {'arm':name,'per_decision':per,'allocation':alloc,'wasted_on_known_bad':wasted}

def main():
    decisions=load_decisions()
    budget=2
    candidates=[
        {'candidate':'PGATE-1 LIB_COSTGATE (cost-aware promotion gate) - PILOT SCREEN','known_failures':['beats_matched_compute','unseen_transfer_noninferior']},
        {'candidate':'NOVEL_ALTERNATIVE_A','known_failures':[]},
        {'candidate':'NOVEL_ALTERNATIVE_B','known_failures':[]},
        {'candidate':'PGATE-1 LIB_COSTGATE variant2','known_failures':['beats_matched_compute']},
    ]
    res={
        'label':'DEV_ONLY_NOT_CONFIRMATORY',
        'prereg':'IMPROVER-CMP-1 DRAFT_NOT_FROZEN',
        'n_decisions':len(decisions),
        'budget':budget,
        'candidates':candidates,
        'arms':[
            arm_v1(decisions,candidates,budget),
            arm_v2(decisions,candidates,budget,True,True,True,'B_v2_full'),
            arm_v2(decisions,candidates,budget,False,True,True,'C_v2_no_memory'),
            arm_v2(decisions,candidates,budget,True,False,True,'D_v2_no_transfer_first'),
            arm_v2(decisions,candidates,budget,True,True,False,'E_v2_no_uncertainty'),
        ],
        'notes':[
            'Known-failure controls only; not unseen confirmatory evidence.',
            'No world-runs executed; harness measures decision/allocation behavior on existing artifacts.',
            'Does not establish improver improvement or RSI.'
        ]
    }
    # summary
    res['summary']={a['arm']:{'wasted_on_known_bad':a['wasted_on_known_bad'],'mean_first_fail_cost':sum(x['first_fail']['cost'] for x in a['per_decision'])/len(a['per_decision'])} for a in res['arms']}
    print(json.dumps(res, indent=2))

if __name__=='__main__':
    main()
