#!/usr/bin/env python3
import json, sys
from pathlib import Path

REQUIRED_TOP = ['schema','title','status','starting_commit','hypothesis','baseline','candidate','primary_outcome','evaluation','statistics','budgets','decision_rules','stopping_rules','exclusion_rules','provenance']
EXPOSED_4F18_SALT = "RSIX-C4-DEV-2026-12-20"
EXPOSED_4F18_SEEDS = [7,8]
EXPOSED_4F18_TRANSFER = [11,22,33]

def fail(msg): 
    print(json.dumps({'ok':False,'error':msg}))
    sys.exit(1)

def main():
    p = Path(sys.argv[1]) if len(sys.argv)>1 else Path('experiments/campaign4f19/PREREG_DIAGNOSTIC_V2.json')
    d=json.loads(p.read_text())
    for k in REQUIRED_TOP:
        if k not in d: fail(f'missing_field:{k}')
    if d['status'] not in ('FROZEN_BEFORE_NEW_EVAL','DRAFT'): fail('invalid_status')
    # hypothesis
    h=d['hypothesis']
    for k in ['primary','direction','diagnostic_rationale']:
        if not h.get(k): fail(f'missing_hypothesis:{k}')
    # outcome
    o=d['primary_outcome']
    if not isinstance(o.get('sesoi'), (int,float)): fail('missing_sesoi')
    # evaluation freshness
    ev=d['evaluation']
    if ev.get('salt') == EXPOSED_4F18_SALT: fail('exposed_4f18_salt_reused')
    if ev.get('discovery_seeds') == EXPOSED_4F18_SEEDS: fail('exposed_4f18_seeds_reused')
    if any(s in EXPOSED_4F18_TRANSFER for s in ev.get('holdout_seeds',[])): fail('exposed_4f18_transfer_seed_reused')
    for k in ['salt','discovery_seeds','holdout_seeds','n_trials','n_candidates','episodes_per_candidate','confirm_episodes']:
        if k not in ev: fail(f'missing_evaluation:{k}')
    # stats
    st=d['statistics']
    for k in ['bootstrap_rng','bootstrap_seed','bootstrap_samples','resampling_unit','confidence_interval','hypothesis_test','multiplicity_correction']:
        if not st.get(k) and st.get(k)!=0: fail(f'missing_statistics:{k}')
    if int(st['bootstrap_samples']) < 1000: fail('bootstrap_samples_too_small')
    # decision rules
    dr=d['decision_rules']
    for k in ['SUPPORTED','NOT_SUPPORTED','INCONCLUSIVE','INVALID']:
        if not dr.get(k): fail(f'missing_decision_rule:{k}')
    # budgets
    b=d['budgets']
    for k in ['max_wall_clock_seconds','max_trials','max_episode_evals_per_method_per_trial','equal_budget_required']:
        if k not in b: fail(f'missing_budget:{k}')
    if b['max_trials'] != ev['n_trials']: fail('budget_trials_mismatch')
    # consistency: SESOI negative means disadvantage threshold
    if o['sesoi'] > 0: fail('sesoi_sign_unexpected_for_disadvantage_diagnostic')
    print(json.dumps({'ok':True,'salt':ev['salt'],'sesoi':o['sesoi'],'n_trials':ev['n_trials']}))
    return 0

if __name__=='__main__':
    raise SystemExit(main())
