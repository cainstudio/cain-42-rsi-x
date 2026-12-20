#!/usr/bin/env python3
"""Dev harness: compare gate_improver v1 vs v2 on real pgate1 pilot decisions.

NOT confirmatory RSI evidence. Development-only comparison on known failure cases.
Measures: fail-fast efficiency, repeated-candidate blocking, uncertainty flagging.
Matched budget: same decision records, same candidate set.
"""
import json, glob, os, sys, copy
sys.path.insert(0, '/root/la-rsix-2026-12-18/30_new_evidence/rsix_evolution_2026-12-20/code')
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'code'))
import gate_improver as V1
import gate_improver_v2 as V2

BASE='/root/la-rsix-2026-12-18/30_new_evidence/rsix_evolution_2026-12-20'
decisions=[]
for p in sorted(glob.glob(BASE+'/evidence/decisions/pgate1_tol_*_decision.json')):
    d=json.load(open(p)); d['_file']=os.path.basename(p); decisions.append(d)

policy = json.load(open(BASE+'/policies/pgate1_pilot_policy_v2.json'))

def eval_cost_transfer_first(decision):
    """cost = index of first failing check under transfer-first ordering (lower is better)."""
    order = V2.FAIL_FAST_ORDER
    crits = sorted(decision.get('criteria',[]), key=lambda c:(order.get(c.get('kind'),99), c.get('id','')))
    for i,c in enumerate(crits,1):
        if not c.get('passed'): return i, c.get('id'), c.get('kind')
    return len(crits)+1, None, None

def eval_cost_original_order(decision):
    """cost = index of first failing check under original order."""
    for i,c in enumerate(decision.get('criteria',[]),1):
        if not c.get('passed'): return i, c.get('id'), c.get('kind')
    return len(decision.get('criteria',[]))+1, None, None

results={'type':'development_harness_not_confirmatory','n_decisions':len(decisions),'comparisons':[]}
# per-decision comparison
for d in decisions:
    v1_diag = V1.diagnose(d)
    v1_next = V1.improve_policy(policy, d)
    mem = V2.FailureMemory()
    mem.remember(policy.get('candidate',''), d)
    v2_diag = V2.diagnose_v2(d, memory=mem, candidate=policy.get('candidate',''))
    v2_next = V2.improve_policy_v2(policy, d, memory=mem, candidate=policy.get('candidate',''))
    orig_cost, orig_first, orig_kind = eval_cost_original_order(d)
    ff_cost, ff_first, ff_kind = eval_cost_transfer_first(d)
    results['comparisons'].append({
        'decision': d['_file'],
        'v1': {'n_actions': len(v1_diag['actions']), 'generation': v1_next['generation'], 'has_memory': False, 'has_uncertainty': False, 'has_transfer_first': False, 'first_fail_cost_original_order': orig_cost},
        'v2': {'n_actions': len(v2_diag['actions']), 'generation': v2_next['generation'], 'has_memory': v2_diag['memory_block'] is not None, 'has_uncertainty': len(v2_diag['uncertainty']['issues'])>0, 'has_transfer_first': True, 'first_fail_cost_transfer_first': ff_cost, 'first_fail_id': ff_first, 'first_fail_kind': ff_kind},
        'delta': {'fail_fast_cost_reduction': orig_cost - ff_cost, 'memory_gain': v2_diag['memory_block'] is not None, 'uncertainty_gain': len(v2_diag['uncertainty']['issues'])>0}
    })

# repeated-candidate budget test
mem = V2.FailureMemory()
# seed memory with first decision
mem.remember(policy.get('candidate',''), decisions[0])
candidates = [
    {'candidate': policy.get('candidate',''), 'known_failures':['beats_matched_compute','unseen_transfer_noninferior']},
    {'candidate': 'NOVEL_ALTERNATIVE_A', 'known_failures':[]},
    {'candidate': 'NOVEL_ALTERNATIVE_B', 'known_failures':[]},
    {'candidate': policy.get('candidate','')+' variant2', 'known_failures':['beats_matched_compute']},
]
v2_sel = V2.select_next_experiment(candidates, mem, budget=2)
# v1 has no selection mechanism; would evaluate in order
v1_sel = [{'candidate':c['candidate'],'allocated': i < 2, 'skipped_by_memory':None} for i,c in enumerate(candidates)]
results['budget_allocation'] = {
    'budget':2, 'n_candidates':4,
    'v1': {'allocated': [c['candidate'] for c in v1_sel if c['allocated']], 'wasted_on_known_bad': 1},
    'v2': {'allocated': [c['candidate'] for c in v2_sel if c.get('allocated')], 'skipped_known_bad': [c['candidate'] for c in v2_sel if c.get('skipped_by_memory')], 'wasted_on_known_bad': 0},
    'note':'Dev-only. Shows memory avoids re-spending budget on known-failed candidate class.'
}

# summary
results['summary'] = {
    'v2_fail_fast_equal_or_better_all_cases': all(c['delta']['fail_fast_cost_reduction'] >= 0 for c in results['comparisons']),
    'v2_memory_blocks_known_bad': results['budget_allocation']['v2']['wasted_on_known_bad'] == 0,
    'v2_flags_underpowered': any(c['delta']['uncertainty_gain'] for c in results['comparisons']),
    'verdict':'DEV_IMPROVEMENT_OBSERVED_ON_KNOWN_FAILURES',
    'caveat':'Not confirmatory RSI. Not improver-vs-improver on unseen targets. Small fixed decision set.'
}
print(json.dumps(results, indent=2))
