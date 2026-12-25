#!/usr/bin/env python3
"""Campaign 4 DEV PILOT (not confirmatory): procedural comparison of guided vs random policy discovery.

Compares PROCEDURES under matched budget. See experiments/campaign4/preregistration_campaign4_draft.json.
AGI/RSI/FULL RSI: NOT ESTABLISHED.
"""
from __future__ import annotations
import copy, hashlib, json, math, random, statistics, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from improver.policy_discovery.discover import PolicyDiscoveryConfig, guided_policy_search, random_policy_search, evaluate_policy_yield
from improver.self_modification.self_modify import DEFAULT_POLICY
from improver.evaluation_engine.evaluator import make_transfer_task_suite, evaluate_mechanism

def jdump(p,o): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n")
def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def bootstrap_ci(xs,n=4000,alpha=0.05,seed=0):
    if not xs: return (0.0,0.0,0.0)
    r=random.Random(seed); m=mean(xs); sams=[]
    for _ in range(n): sams.append(mean([r.choice(xs) for _ in xs]))
    sams.sort(); return (m, sams[int(alpha/2*n)], sams[int((1-alpha/2)*n)-1])
def paired_bootstrap(diffs,n=4000,alpha=0.05,seed=0):
    if not diffs: return (0.0,0.0,0.0,1.0)
    r=random.Random(seed); m=mean(diffs); sams=[]
    for _ in range(n): sams.append(mean([r.choice(diffs) for _ in diffs]))
    sams.sort(); lo=sams[int(alpha/2*n)]; hi=sams[int((1-alpha/2)*n)-1]
    p=sum(1 for v in sams if v<=0)/len(sams)
    return (m,lo,hi,p)

def main():
    out=ROOT/'reports/campaign4_dev'
    out.mkdir(parents=True, exist_ok=True)
    base=copy.deepcopy(DEFAULT_POLICY); base['id']='policy_g0'
    base.setdefault('operator_weights',{})['compose_hybrid']=base.get('operator_weights',{}).get('compose_hybrid',0.7)

    # DEV pilot config (underpowered by design; see prereg)
    cfg = PolicyDiscoveryConfig(
        n_candidates=6,
        screen_episodes=1,
        finalist_k=2,
        full_episodes=2,
        dev_per_domain=3,
        seeds=[7,8],
        use_all_seeds=True,
        diversity_min=0.05,
    )
    N_TRIALS=6
    CONFIRM_EP=3
    salt_base='RSIX-C4-DEV-2026-12-20'

    rows=[]
    for t in range(N_TRIALS):
        print(f'=== Trial {t} ===')
        rs=random.Random(hashlib.sha256(f'{salt_base}:trial{t}:random'.encode()).hexdigest())
        gs=random.Random(hashlib.sha256(f'{salt_base}:trial{t}:guided'.encode()).hexdigest())
        # paired salts: same family name, different procedure tag to avoid identical candidate IDs but same task structure? 
        # We use same salt root per trial so the evaluation tasks encountered are comparable.
        r_res=random_policy_search(base, cfg, rs, salt=f'{salt_base}:t{t}:rand')
        g_res=guided_policy_search(base, cfg, gs, salt=f'{salt_base}:t{t}:guided')

        # confirmatory (small dev-confirm) on fresh episodes
        g_conf_mean,g_conf_ys = evaluate_policy_yield(g_res['selected'], f'{salt_base}:confirm:t{t}:guided', 3, [7,8], CONFIRM_EP, True)
        r_conf_mean,r_conf_ys = evaluate_policy_yield(r_res['selected'], f'{salt_base}:confirm:t{t}:rand', 3, [7,8], CONFIRM_EP, True)
        base_conf_mean,_ = evaluate_policy_yield(base, f'{salt_base}:confirm:t{t}:base', 3, [7,8], CONFIRM_EP, True)

        row={
            'trial':t,
            'guided_selected_full_yield':g_res['selected_full_yield'],
            'random_selected_full_yield':r_res['selected_full_yield'],
            'guided_confirm_mean':g_conf_mean,
            'random_confirm_mean':r_conf_mean,
            'base_confirm_mean':base_conf_mean,
            'delta_guided_minus_random':g_conf_mean-r_conf_mean,
            'delta_guided_minus_base':g_conf_mean-base_conf_mean,
            'delta_random_minus_base':r_conf_mean-base_conf_mean,
            'guided_total_episode_evals':g_res['total_episode_evals'],
            'random_total_episode_evals':r_res['total_episode_evals'],
            'guided_selected_id':g_res['selected'].get('id'),
            'random_selected_id':r_res['selected'].get('id'),
            'guided_knob_credit_top': sorted(g_res.get('knob_credit',{}).items(), key=lambda x:-x[1])[:5],
            'budget_matched': g_res['total_episode_evals']==r_res['total_episode_evals'],
        }
        rows.append(row)
        print(f" trial {t}: guided={g_conf_mean:.4f} random={r_conf_mean:.4f} delta={row['delta_guided_minus_random']:+.4f} base={base_conf_mean:.4f} budget_matched={row['budget_matched']}")

    diffs=[r['delta_guided_minus_random'] for r in rows]
    m,lo,hi,p = paired_bootstrap(diffs, seed=404)
    summary={
        'schema':'rsix.campaign4.dev_pilot.v1',
        'status':'DEV_PILOT_NOT_CONFIRMATORY',
        'config':{'n_trials':N_TRIALS,'n_candidates':cfg.n_candidates,'screen_episodes':cfg.screen_episodes,'finalist_k':cfg.finalist_k,'full_episodes':cfg.full_episodes,'confirm_episodes':CONFIRM_EP,'dev_per_domain':cfg.dev_per_domain,'seeds':cfg.seeds,'use_all_seeds':cfg.use_all_seeds,'total_episode_evals_per_procedure':rows[0]['guided_total_episode_evals'] if rows else None},
        'paired_delta_guided_minus_random':{'mean':m,'ci95_lo':lo,'ci95_hi':hi,'p_one_sided_guided_better':p,'n':len(diffs)},
        'guided_wins': sum(1 for d in diffs if d>0),
        'random_wins': sum(1 for d in diffs if d<0),
        'ties': sum(1 for d in diffs if d==0),
        'mean_guided_confirm': mean([r['guided_confirm_mean'] for r in rows]),
        'mean_random_confirm': mean([r['random_confirm_mean'] for r in rows]),
        'mean_base_confirm': mean([r['base_confirm_mean'] for r in rows]),
        'mean_delta_guided_minus_base': mean([r['delta_guided_minus_base'] for r in rows]),
        'mean_delta_random_minus_base': mean([r['delta_random_minus_base'] for r in rows]),
        'budget_matched_all': all(r['budget_matched'] for r in rows),
        'conclusion': (
            'DEV_SIGNAL_GUIDED_BETTER' if (m>0 and lo>0) else
            'DEV_SIGNAL_INCONCLUSIVE' if (m>0) else
            'DEV_NO_ADVANTAGE_OVER_RANDOM'
        ),
        'honesty': 'Underpowered dev pilot (N=6). Not confirmatory. Human-authored guided heuristics. No AGI/full RSI claim.'
    }
    jdump(out/'trials.json', rows)
    jdump(out/'summary.json', summary)

    # short report
    lines=["# Campaign 4 DEV Pilot Report","","**AGI: NOT ESTABLISHED. RSI: EXPERIMENTAL. FULL RSI: NOT ESTABLISHED.**","",
           "Procedural comparison (matched budget): guided policy discovery vs random policy discovery over same policy space.","",
           f"- Trials (paired): {N_TRIALS}",
           f"- Budget/procedure: {summary['config']['total_episode_evals_per_procedure']} episode-evals (n_candidates={cfg.n_candidates}, screen={cfg.screen_episodes}, finalist_k={cfg.finalist_k}, full={cfg.full_episodes}, base_full=2)",
           f"- Budget matched all: {summary['budget_matched_all']}",
           f"- Guided confirm mean: {summary['mean_guided_confirm']:.4f}",
           f"- Random confirm mean: {summary['mean_random_confirm']:.4f}",
           f"- Base confirm mean: {summary['mean_base_confirm']:.4f}",
           f"- Paired delta (guided-random): {m:+.4f} (95% CI [{lo:.4f}, {hi:.4f}], one-sided p={p:.4f})",
           f"- Wins (guided/random/tie): {summary['guided_wins']}/{summary['random_wins']}/{summary['ties']}",
           f"- Conclusion: **{summary['conclusion']}**","",
           "## Limits","- Underpowered dev pilot (N=6). Not confirmatory, not promotion.",
           "- Guided heuristics are human-authored (adaptive knob credit/diversity/screening), not autonomously invented.",
           "- Synthetic task family only; no unseen-family transfer proof here.",
           "- Confirms only procedure-level dev signal; Campaign 3 random-null problem remains the bar for confirmatory Campaign 4."]
    (out/'REPORT.md').write_text('\n'.join(lines)+"\n")
    print(json.dumps(summary, indent=2))
    print('DONE')

if __name__=='__main__':
    main()
