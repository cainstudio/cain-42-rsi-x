#!/usr/bin/env python3
"""Campaign 4B development study (NOT confirmatory).

Measures winner's curse and compares reliability-first selection against
random, C4-guided, and conservative-LCB procedures under matched budget.
"""
from __future__ import annotations
import copy, json, math, random, statistics, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from improver.evaluation_engine.evaluator import evaluate_policy
from improver.self_modification.self_modify import DEFAULT_POLICY
from improver.policy_search.search import (RandomSearchPolicyDiscovery, GuidedPolicyDiscovery,
    ConservativeLCBDiscovery, ReliabilityFirstDiscovery, evaluate_policy_yield)

def jdump(p,o): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n")
def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def stdev(xs): return statistics.pstdev(xs) if len(xs)>1 else 0.0
def paired_bootstrap_ci(diffs,n=4000,alpha=0.05,seed=0):
    if not diffs: return (0,0,0,1)
    r=random.Random(seed); m=mean(diffs); sams=[]
    for _ in range(n): sams.append(mean([r.choice(diffs) for _ in diffs]))
    sams.sort(); lo=sams[int(alpha/2*n)]; hi=sams[int((1-alpha/2)*n)-1]
    p=sum(1 for v in sams if v<=0)/len(sams); return (m,lo,hi,p)

SALT="RSIX-C4B-DEV-2026-12-20"
SEEDS=[7,8]
N_TRIALS=6  # dev only; underpowered for confirmatory (see power report)
N_CANDIDATES=8
EPS_PER_CANDIDATE=2
CONFIRM_EPISODES=2

def baseline_policy():
    p=copy.deepcopy(DEFAULT_POLICY); p['id']='policy_g0'
    p.setdefault('operator_weights',{})['compose_hybrid']=p.get('operator_weights',{}).get('compose_hybrid',0.7)
    return p

def main():
    out=ROOT/'experiments'/'campaign4b'
    out.mkdir(parents=True,exist_ok=True)
    g0=baseline_policy()
    methods={
        'random': RandomSearchPolicyDiscovery(evaluate_policy, SEEDS, use_all_seeds=True),
        'guided_c4': GuidedPolicyDiscovery(evaluate_policy, SEEDS, use_all_seeds=True),
        'conservative_lcb': ConservativeLCBDiscovery(evaluate_policy, SEEDS, use_all_seeds=True, z=1.0),
        'reliability_first': ReliabilityFirstDiscovery(evaluate_policy, SEEDS, use_all_seeds=True, z=1.0, min_improvement=0.0),
    }
    trials=[]
    for t in range(N_TRIALS):
        print(f'=== trial {t+1}/{N_TRIALS} ===')
        trial={'trial':t,'methods':{}}
        # frozen baseline yield on same holdout episodes
        base_hold=[]
        for e in range(2):
            base_hold.append(evaluate_policy_yield(evaluate_policy, g0, f"{SALT}_hold_t{t}_{e}", SEEDS, use_all_seeds=True))
        trial['baseline_hold_mean']=mean(base_hold)
        for name,meth in methods.items():
            rng=random.Random(f"{SALT}_t{t}_{name}")
            res=meth.run(g0, rng, f"{SALT}_t{t}_{name}", N_CANDIDATES, EPS_PER_CANDIDATE, CONFIRM_EPISODES)
            # holdout for selected
            hold=[]
            for e in range(2):
                hold.append(evaluate_policy_yield(evaluate_policy, res['selected_policy'], f"{SALT}_hold_t{t}_{e}", SEEDS, use_all_seeds=True))
            # winner's curse: screen mean - hold mean for selected
            screen= res.get('selected_screen_mean',0.0)
            hold_m=mean(hold)
            trial['methods'][name]={
                'selected':res['selected'],
                'screen_mean':screen,
                'confirm_mean':res.get('selected_confirm_mean'),
                'hold_mean':hold_m,
                'hold_ys':hold,
                'delta_vs_baseline':hold_m-mean(base_hold),
                'winners_curse_gap_screen_minus_hold':screen-hold_m,
                'promotion_decision':res.get('promotion_decision'),
                'total_episode_evals':res.get('total_episode_evals'),
            }
            print(f"  {name}: screen={screen:.4f} hold={hold_m:.4f} delta_vs_base={hold_m-mean(base_hold):+.4f} gap={screen-hold_m:+.4f}")
        trials.append(trial)

    # aggregate
    summary={'schema':'rsix.campaign4b.dev.v1','status':'DEVELOPMENT_ONLY_UNDERPOWERED','salt':SALT,'seeds':SEEDS,'n_trials':N_TRIALS,
             'n_candidates':N_CANDIDATES,'episodes_per_candidate':EPS_PER_CANDIDATE,'confirm_episodes':CONFIRM_EPISODES,
             'note':'Development/calibration only. Underpowered for confirmatory (see CAMPAIGN4B_POWER_REPORT.json).'}
    for name in methods.keys():
        holds=[t['methods'][name]['hold_mean'] for t in trials]
        deltas=[t['methods'][name]['delta_vs_baseline'] for t in trials]
        gaps=[t['methods'][name]['winners_curse_gap_screen_minus_hold'] for t in trials]
        m_d,lo_d,hi_d,p_d=paired_bootstrap_ci(deltas,seed=hash(name)&0xffff)
        summary[name]={
            'hold_mean':mean(holds),'hold_sd':stdev(holds),
            'delta_vs_baseline_mean':m_d,'delta_vs_baseline_ci95_lo':lo_d,'delta_vs_baseline_ci95_hi':hi_d,'p_one_sided_vs_baseline':p_d,
            'win_rate_vs_baseline':sum(1 for d in deltas if d>0)/len(deltas),
            'mean_winners_curse_gap':mean(gaps),'gap_sd':stdev(gaps),
        }
    # pairwise vs random
    for name in ['guided_c4','conservative_lcb','reliability_first']:
        diffs=[trials[i]['methods'][name]['hold_mean']-trials[i]['methods']['random']['hold_mean'] for i in range(len(trials))]
        m,lo,hi,p=paired_bootstrap_ci(diffs,seed=hash(name+'r')&0xffff)
        summary[f'{name}_minus_random']={'mean':m,'ci95_lo':lo,'ci95_hi':hi,'p_one_sided':p,'win_rate':sum(1 for d in diffs if d>0)/len(diffs)}
    # pairwise reliability_first vs guided
    diffs=[trials[i]['methods']['reliability_first']['hold_mean']-trials[i]['methods']['guided_c4']['hold_mean'] for i in range(len(trials))]
    m,lo,hi,p=paired_bootstrap_ci(diffs,seed=999)
    summary['reliability_first_minus_guided']={'mean':m,'ci95_lo':lo,'ci95_hi':hi,'p_one_sided':p,'win_rate':sum(1 for d in diffs if d>0)/len(diffs)}

    summary['trials']=trials
    jdump(out/'CAMPAIGN4B_RESULTS.json', summary)
    # report
    lines=["# Campaign 4B Development Study (NOT CONFIRMATORY)","",
           "**Status: DEVELOPMENT/CALIBRATION ONLY. Underpowered for confirmatory. No promotion.**","",
           f"N={N_TRIALS} paired trials (underpowered; ~70-76 needed for mde=0.02 at sd~0.068, see CAMPAIGN4B_POWER_REPORT.json).",
           f"Budget per method per trial: {N_CANDIDATES*EPS_PER_CANDIDATE+CONFIRM_EPISODES} episode-evals. use_all_seeds=True. Seeds={SEEDS}.","",
           "## Per-method (holdout)","",
           "| Method | hold mean | delta vs baseline (mean) | 95% CI | win rate vs baseline | mean winner's curse gap |","|---|---:|---:|---:|---:|---:|"]
    for name in methods.keys():
        s=summary[name]
        lines.append(f"| {name} | {s['hold_mean']:.4f} | {s['delta_vs_baseline_mean']:+.4f} | [{s['delta_vs_baseline_ci95_lo']:+.4f},{s['delta_vs_baseline_ci95_hi']:+.4f}] | {s['win_rate_vs_baseline']:.2f} | {s['mean_winners_curse_gap']:+.4f} |")
    lines+=["","## Pairwise vs random (holdout)",""]
    for k in ['guided_c4_minus_random','conservative_lcb_minus_random','reliability_first_minus_random','reliability_first_minus_guided']:
        s=summary[k]; lines.append(f"- {k}: mean={s['mean']:+.5f} CI=[{s['ci95_lo']:+.5f},{s['ci95_hi']:+.5f}] p={s['p_one_sided']:.4f} win_rate={s['win_rate']:.2f}")
    lines+=["","## Honest interpretation","","- Development only; not confirmatory; underpowered. No promotion.",
            "- Any method beating random but not baseline is NOT a validated improver.",
            "- Winner's curse gap = screen_mean - hold_mean (positive means overestimation).",""]
    (out/'CAMPAIGN4B_REPORT.md').write_text('\n'.join(lines)+"\n")
    print(json.dumps({k:v for k,v in summary.items() if k!='trials'}, indent=2))
    print('DONE')

if __name__=='__main__':
    # Campaign 4F.3 universal execution boundary (fail-closed for protected modes)
    import argparse as _ap, importlib.util as _iu
    _pre=_ap.ArgumentParser(add_help=False)
    _pre.add_argument('--execution-mode', default='development')
    _pre.add_argument('--experiment-id', default='experiments/campaign4b/run_campaign4b_dev.py')
    _pre.add_argument('--auth-record', default='')
    _pre.add_argument('--prereg', default='')
    _pre.add_argument('--config-hash-file', default='')
    _pre.add_argument('--requested-budget', type=float, default=0.0)
    _known,_rest=_pre.parse_known_args()
    from pathlib import Path as _Path
    _root = _Path(__file__).resolve()
    _found=False
    for _up in [_root.parent, _root.parent.parent, _root.parent.parent.parent, _root.parent.parent.parent.parent]:
        _cand = _up/'experiments/campaign4f3/execution_boundary.py'
        if _cand.exists():
            _spec=_iu.spec_from_file_location('_eb', str(_cand)); _eb=_iu.module_from_spec(_spec); _spec.loader.exec_module(_eb)
            _eb.guard(mode=_known.execution_mode, experiment_id=_known.experiment_id, prereg_path=_known.prereg, config_path=_known.config_hash_file,
                      requested_budget=_known.requested_budget, auth_record_path=_known.auth_record, runner_id='experiments/campaign4b/run_campaign4b_dev.py')
            _found=True; break
    if not _found:
        raise SystemExit('{"ok":false,"error":"execution_boundary_not_found_fail_closed"}')

    main()
