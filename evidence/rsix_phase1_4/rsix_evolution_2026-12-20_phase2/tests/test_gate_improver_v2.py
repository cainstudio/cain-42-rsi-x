#!/usr/bin/env python3
import json, os, sys, copy
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'code'))
import gate_improver_v2 as V2

fails=0
def check(n,c):
    global fails
    print(('PASS ' if c else 'FAIL ')+n)
    if not c: fails+=1

policy = {
  'candidate':'LIB_COSTGATE pilot','generation':0,'alpha':0.05,
  'criteria':[
    {'id':'beats_matched_compute','kind':'superiority','contrast':'P1','delta':0.05},
    {'id':'beats_cache','kind':'superiority','contrast':'S1','delta':0.05},
    {'id':'unseen_transfer_noninferior','kind':'noninferiority','contrast':'P5','delta':0.05,'tag':'unseen'},
    {'id':'structural_noninferior','kind':'noninferiority','contrast':'P4','delta':0.05,'tag':'struct'},
    {'id':'cost','kind':'cost_ratio','compute_key':'compute','candidate':'X','reference':'MATCHED','max_ratio':1.10},
    {'id':'verification','kind':'verification'},
    {'id':'repro','kind':'reproducibility','min_rerun':4},
    {'id':'seeds','kind':'seed_coverage','min_seeds':10},
  ]
}
decision = {'decision':'REJECT','failed':['beats_matched_compute','unseen_transfer_noninferior','independently_verified'],
  'criteria':[
    {'id':'beats_matched_compute','kind':'superiority','passed':False,'reason':'mean -0.16','mean':-0.16,'p_boot':1.0,'ci95':[-0.23,-0.085]},
    {'id':'beats_cache','kind':'superiority','passed':False,'reason':'p 0.12'},
    {'id':'unseen_transfer_noninferior','kind':'noninferiority','passed':False,'reason':'LCB -0.35','lcb95':-0.35},
    {'id':'structural_noninferior','kind':'noninferiority','passed':True,'lcb95':-0.045},
    {'id':'cost','kind':'cost_ratio','passed':True,'ratio':1.0},
    {'id':'verification','kind':'verification','passed':False,'reason':'no record'},
    {'id':'repro','kind':'reproducibility','passed':False,'reason':'0 reruns'},
    {'id':'seeds','kind':'seed_coverage','passed':True,'observed':10},
  ]}

# M2 transfer-first ordering
ordered = V2.transfer_first_order(policy['criteria'])
kinds = [c['kind'] for c in ordered]
check('transfer-first puts verification before superiority', kinds.index('verification') < kinds.index('superiority'))
check('transfer-first puts noninferiority before superiority', kinds.index('noninferiority') < kinds.index('superiority'))
check('transfer-first puts cost before superiority', kinds.index('cost_ratio') < kinds.index('superiority'))

# M1 failure memory
mem = V2.FailureMemory()
mem.remember('LIB_COSTGATE pilot', decision)
block = mem.known_block('LIB_COSTGATE pilot', {'criteria':decision['criteria']})
check('memory blocks repeated failing candidate class', block is not None and block['blocked'])
noblock = mem.known_block('DIFFERENT_CANDIDATE', {'criteria':decision['criteria']})
check('memory does not block different candidate class', noblock is None)

# M3 uncertainty
unc = V2.uncertainty_assessment(decision)
check('uncertainty flags underpowered confirmatory (10 seeds)', unc['defer_for_power'])

# improve_policy_v2
nextp = V2.improve_policy_v2(policy, decision, memory=mem, candidate='LIB_COSTGATE pilot')
check('generation increments', nextp['generation']==1)
check('has v2 marker', nextp['improver_version']=='gate_improver_v2')
check('has mechanisms list', len(nextp['mechanisms'])==3)
check('criteria reordered transfer-first', nextp['criteria'][0]['kind'] in ('verification','reproducibility','seed_coverage','resource_budget','cost_ratio'))
check('does not loosen delta', [c for c in nextp['criteria'] if c['id']=='beats_matched_compute'][0]['delta']==0.05)
check('diagnosis includes memory block', nextp['improver_diagnosis']['memory_block'] is not None)

# M1+M2 selection budget
cands = [
  {'candidate':'LIB_COSTGATE tol_0.0','known_failures':['beats_matched_compute','unseen_transfer_noninferior']},
  {'candidate':'NOVEL_MECH_A','known_failures':[]},
  {'candidate':'NOVEL_MECH_B','known_failures':[]},
]
sel = V2.select_next_experiment(cands, mem, budget=2)
check('budget respected', len(sel)==2)
check('known-bad candidate marked skipped', sel[0]['skipped_by_memory'] is not None)
check('novel candidate allocated', sel[1]['allocated']==True)

print(f"\n{'ALL PASS' if fails==0 else str(fails)+' FAIL'}")
sys.exit(1 if fails else 0)
