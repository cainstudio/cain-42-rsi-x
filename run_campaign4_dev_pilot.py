#!/usr/bin/env python3
"""Campaign 4 DEVELOPMENT PILOT (not confirmatory).

Compares GuidedPolicyDiscovery vs RandomSearchPolicyDiscovery over the same
frozen policy space under matched total episode-eval budget.

Purpose: estimate variance, check for credible advantage, decide whether to
proceed to preregistered confirmatory run. No promotion claims.
"""
from __future__ import annotations
import copy, json, math, random, statistics, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from improver.evaluation_engine.evaluator import evaluate_policy, make_transfer_task_suite, evaluate_mechanism
from improver.self_modification.self_modify import DEFAULT_POLICY
from improver.policy_search.search import RandomSearchPolicyDiscovery, GuidedPolicyDiscovery

def jdump(p,o): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n")
def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def stdev(xs): return statistics.pstdev(xs) if len(xs)>1 else 0.0
def paired_bootstrap_ci(diffs,n=4000,alpha=0.05,seed=0):
    if not diffs: return (0,0,0,1)
    r=random.Random(seed); m=mean(diffs); sams=[]
    for _ in range(n): sams.append(mean([r.choice(diffs) for _ in diffs]))
    sams.sort(); lo=sams[int(alpha/2*n)]; hi=sams[int((1-alpha/2)*n)-1]
    p=sum(1 for v in sams if v<=0)/len(sams); return (m,lo,hi,p)

SALT="RSIX-C4-DEV-2026-12-20"
SEEDS=[7,8]  # discovery/selection seeds (use_all_seeds=True per campaign3)
TRANSFER_SEEDS=[11,22,33]
N_TRIALS=10
N_CANDIDATES=8
EPS_PER_CANDIDATE=2  # screening episodes per candidate (total screen = 16)
CONFIRM_EPISODES=2   # fresh confirm episodes for selected candidate
# total per method per trial = 8*2 + 2 = 18 episode-evals

def baseline_policy():
    p=copy.deepcopy(DEFAULT_POLICY); p['id']='policy_g0'
    p.setdefault('operator_weights',{})['compose_hybrid']=p.get('operator_weights',{}).get('compose_hybrid',0.7)
    return p

def eval_transfer(policy):
    # quick transfer check on SCHED/ROUTE using the policy's discovered mechanism? 
    # evaluate_policy returns yield (improvement) on dev suite; for transfer we measure
    # the policy's ability to discover a mechanism that transfers. Use evaluate_policy-like
    # but on transfer task suite via manual run is expensive. Instead: measure selected
    # policy's yield on a transfer-flavored dev? Simpler: run evaluate_policy on same dev
    # but also report confirm yield. Transfer of the *selected mechanism* is better measured
    # by running discovery then evaluating discovered mechanism on transfer tasks.
    # For dev pilot keep it simple: use evaluate_policy yield as primary (same as c3).
    return None

def main():
    out=ROOT
    c4=out/'experiments'/'campaign4_dev'; c4.mkdir(parents=True,exist_ok=True)
    g0=baseline_policy()
    rand_disc=RandomSearchPolicyDiscovery(evaluate_policy, SEEDS, use_all_seeds=True)
    guid_disc=GuidedPolicyDiscovery(evaluate_policy, SEEDS, use_all_seeds=True)

    trials=[]
    for t in range(N_TRIALS):
        print(f'=== trial {t+1}/{N_TRIALS} ===')
        rng_r=random.Random(f"{SALT}_trial{t}_rand")
        rng_g=random.Random(f"{SALT}_trial{t}_guided")
        # both see same trial salt prefix family; methods differ internally but budget equal
        r_res=rand_disc.run(g0, rng_r, f"{SALT}_t{t}_rand", N_CANDIDATES, EPS_PER_CANDIDATE, CONFIRM_EPISODES)
        g_res=guid_disc.run(g0, rng_g, f"{SALT}_t{t}_guided", N_CANDIDATES, EPS_PER_CANDIDATE, CONFIRM_EPISODES)
        # fairness checks
        assert r_res['total_episode_evals']==g_res['total_episode_evals']
        assert r_res['actual_screen_evals']==N_CANDIDATES*EPS_PER_CANDIDATE
        assert g_res['actual_screen_evals']==N_CANDIDATES*EPS_PER_CANDIDATE
        # holdout: evaluate selected policies on 2 fresh heldout episodes (same for both)
        hold_ys_r=[]; hold_ys_g=[]
        for e in range(2):
            sy=f"{SALT}_hold_t{t}_{e}"
            # import here to avoid circular? no
            from improver.policy_search.search import evaluate_policy_yield
            hold_ys_r.append(evaluate_policy_yield(evaluate_policy, r_res['selected_policy'], sy, SEEDS, use_all_seeds=True))
            hold_ys_g.append(evaluate_policy_yield(evaluate_policy, g_res['selected_policy'], sy, SEEDS, use_all_seeds=True))
        row={
            'trial':t,
            'random':{'selected':r_res['selected'],'screen_mean':r_res['selected_screen_mean'],'confirm_mean':r_res['selected_confirm_mean'],'hold_mean':mean(hold_ys_r),'hold_ys':hold_ys_r,'total_episode_evals':r_res['total_episode_evals']},
            'guided':{'selected':g_res['selected'],'screen_mean':g_res['selected_screen_mean'],'confirm_mean':g_res['selected_confirm_mean'],'hold_mean':mean(hold_ys_g),'hold_ys':hold_ys_g,'total_episode_evals':g_res['total_episode_evals'],'n_candidates_evaluated':g_res['n_candidates_evaluated'],'knob_credits':g_res['knob_credits']},
            'delta_confirm_guided_minus_random':g_res['selected_confirm_mean']-r_res['selected_confirm_mean'],
            'delta_hold_guided_minus_random':mean(hold_ys_g)-mean(hold_ys_r),
        }
        trials.append(row)
        print(f"  random confirm={r_res['selected_confirm_mean']:.4f} hold={mean(hold_ys_r):.4f} | guided confirm={g_res['selected_confirm_mean']:.4f} hold={mean(hold_ys_g):.4f} | delta_hold={row['delta_hold_guided_minus_random']:+.4f}")

    # aggregate
    d_confirm=[t['delta_confirm_guided_minus_random'] for t in trials]
    d_hold=[t['delta_hold_guided_minus_random'] for t in trials]
    m_c,lo_c,hi_c,p_c=paired_bootstrap_ci(d_confirm,seed=9101)
    m_h,lo_h,hi_h,p_h=paired_bootstrap_ci(d_hold,seed=9102)
    summary={
        'schema':'rsix.campaign4.dev_pilot.v1',
        'date':'2026-12-20',
        'status':'DEVELOPMENT_PILOT_ONLY_NOT_CONFIRMATORY',
        'salt':SALT,'seeds':SEEDS,'use_all_seeds':True,
        'n_trials':N_TRIALS,'n_candidates':N_CANDIDATES,'episodes_per_candidate':EPS_PER_CANDIDATE,'confirm_episodes':CONFIRM_EPISODES,
        'total_episode_evals_per_method_per_trial':N_CANDIDATES*EPS_PER_CANDIDATE+CONFIRM_EPISODES,
        'policy_space':'c4.policy_space.v1',
        'methods':['random_search_uniform','guided_successive_halving_uncertainty_knobcredit_diversity'],
        'confirm_delta_guided_minus_random':{'mean':m_c,'sd':stdev(d_confirm),'ci95_lo':lo_c,'ci95_hi':hi_c,'p_one_sided':p_c,'win_rate':sum(1 for d in d_confirm if d>0)/len(d_confirm)},
        'holdout_delta_guided_minus_random':{'mean':m_h,'sd':stdev(d_hold),'ci95_lo':lo_h,'ci95_hi':hi_h,'p_one_sided':p_h,'win_rate':sum(1 for d in d_hold if d>0)/len(d_hold)},
        'random_confirm_mean':mean([t['random']['confirm_mean'] for t in trials]),
        'guided_confirm_mean':mean([t['guided']['confirm_mean'] for t in trials]),
        'random_hold_mean':mean([t['random']['hold_mean'] for t in trials]),
        'guided_hold_mean':mean([t['guided']['hold_mean'] for t in trials]),
        'decision_rule_dev':'Credible advantage requires positive mean delta and CI not dominated by noise; if absent, redesign before confirmatory.',
        'verdict':'CREDIBLE_DEV_ADVANTAGE' if (m_h>0 and lo_h> -0.01 and p_h<0.2) else ('NO_CREDIBLE_ADVANTAGE_REDESIGN' if m_h<=0 else 'WEAK_INCONCLUSIVE_REDESIGN_OR_MORE_POWER'),
        'trials':trials
    }
    jdump(c4/'dev_pilot_results.json', summary)
    # report
    md=["# Campaign 4 Development Pilot (NOT CONFIRMATORY)","",
        "**Status: DEVELOPMENT PILOT ONLY. No promotion. No confirmatory claim.**","",
        f"Compared guided policy-discovery vs random search over same frozen policy space (c4.policy_space.v1) under matched budget.",
        f"Trials={N_TRIALS}, candidates={N_CANDIDATES}, screen episodes/candidate={EPS_PER_CANDIDATE}, confirm episodes={CONFIRM_EPISODES}, total episode-evals/method/trial={N_CANDIDATES*EPS_PER_CANDIDATE+CONFIRM_EPISODES}.",
        f"Both methods: same seeds {SEEDS}, use_all_seeds=True, same policy bounds, same discovery/eval budgets (24/16).","",
        "## Aggregate (guided minus random)","",
        f"- Confirm delta: mean={m_c:+.5f}, sd={stdev(d_confirm):.5f}, 95% CI [{lo_c:.5f},{hi_c:.5f}], p_one_sided={p_c:.4f}, win_rate={summary['confirm_delta_guided_minus_random']['win_rate']:.2f}",
        f"- Holdout delta: mean={m_h:+.5f}, sd={stdev(d_hold):.5f}, 95% CI [{lo_h:.5f},{hi_h:.5f}], p_one_sided={p_h:.4f}, win_rate={summary['holdout_delta_guided_minus_random']['win_rate']:.2f}",
        f"- Verdict: **{summary['verdict']}**","",
        "## Interpretation (honest)","",
        "- Development pilot only. Not preregistered as confirmatory. Not a claim of second-order RSI.",
        "- If no credible advantage: mechanism must be redesigned before spending confirmatory resources.",
        "- Any apparent advantage must survive confirmatory preregistration, matched-compute verification, transfer, and random-baseline comparison on untouched data.","",
        "## Artifacts","- `experiments/campaign4_dev/dev_pilot_results.json`","- `run_campaign4_dev_pilot.py`","- `improver/policy_search/space.py`","- `improver/policy_search/search.py`","- `experiments/campaign4_preregistration_draft.json`"]
    (out/'reports'/'CAMPAIGN4_DEV_PILOT_REPORT.md').write_text('\n'.join(md)+"\n")
    print(json.dumps({k:v for k,v in summary.items() if k!='trials'}, indent=2))
    print('DONE')
if __name__=='__main__':
    # Campaign 4F.3 universal execution boundary (fail-closed for protected modes)
    import argparse as _ap, importlib.util as _iu
    _pre=_ap.ArgumentParser(add_help=False)
    _pre.add_argument('--execution-mode', default='development')
    _pre.add_argument('--experiment-id', default='run_campaign4_dev_pilot.py')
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
                      requested_budget=_known.requested_budget, auth_record_path=_known.auth_record, runner_id='run_campaign4_dev_pilot.py')
            _found=True; break
    if not _found:
        raise SystemExit('{"ok":false,"error":"execution_boundary_not_found_fail_closed"}')

    main()
