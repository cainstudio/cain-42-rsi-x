#!/usr/bin/env python3
"""Campaign 4C dev comparison (NOT confirmatory, small N)."""
from __future__ import annotations
import copy,json,math,random,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from improver.evaluation_engine.evaluator import evaluate_policy
from improver.self_modification.self_modify import DEFAULT_POLICY
from improver.policy_search.search import (RandomSearchPolicyDiscovery, ConservativeLCBDiscovery,
    ReliabilityFirstDiscovery, FailureConditionedDiscovery, evaluate_policy_yield)

def jdump(p,o): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n")
def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def stdev(xs): return statistics.pstdev(xs) if len(xs)>1 else 0.0
def paired_bootstrap_ci(diffs,n=4000,alpha=0.05,seed=0):
    if not diffs: return (0,0,0,1)
    r=random.Random(seed); m=mean(diffs); sams=[]
    for _ in range(n): sams.append(mean([r.choice(diffs) for _ in diffs]))
    sams.sort(); lo=sams[int(alpha/2*n)]; hi=sams[int((1-alpha/2)*n)-1]
    p=sum(1 for v in sams if v<=0)/len(sams); return (m,lo,hi,p)

SALT="RSIX-C4C-DEV-2026-12-20"
SEEDS=[7,8]
N_TRIALS=5
N_CANDIDATES=8
EPS_PER_CANDIDATE=2
CONFIRM_EPISODES=2

def baseline_policy():
    p=copy.deepcopy(DEFAULT_POLICY); p['id']='policy_g0'
    p.setdefault('operator_weights',{})['compose_hybrid']=p.get('operator_weights',{}).get('compose_hybrid',0.7)
    return p

def main():
    out=ROOT/'experiments'/'campaign4c'
    g0=baseline_policy()
    methods={
        'random': RandomSearchPolicyDiscovery(evaluate_policy, SEEDS, use_all_seeds=True),
        'conservative_lcb': ConservativeLCBDiscovery(evaluate_policy, SEEDS, use_all_seeds=True, z=1.0),
        'reliability_first': ReliabilityFirstDiscovery(evaluate_policy, SEEDS, use_all_seeds=True, z=1.0, min_improvement=0.0),
        'failure_conditioned': FailureConditionedDiscovery(evaluate_policy, SEEDS, use_all_seeds=True, z=1.0, max_degradation=0.05, min_lcb=0.0),
    }
    trials=[]
    for t in range(N_TRIALS):
        print(f'=== trial {t+1}/{N_TRIALS} ===')
        base_hold=[evaluate_policy_yield(evaluate_policy,g0,f"{SALT}_hold_t{t}_{e}",SEEDS,True) for e in range(2)]
        row={'trial':t,'baseline_hold_mean':mean(base_hold),'methods':{}}
        for name,meth in methods.items():
            rng=random.Random(f"{SALT}_t{t}_{name}")
            res=meth.run(g0,rng,f"{SALT}_t{t}_{name}",N_CANDIDATES,EPS_PER_CANDIDATE,CONFIRM_EPISODES)
            hold=[evaluate_policy_yield(evaluate_policy,res['selected_policy'],f"{SALT}_hold_t{t}_{e}",SEEDS,True) for e in range(2)]
            hold_m=mean(hold); screen=res.get('selected_screen_mean',0.0)
            row['methods'][name]={'selected':res['selected'],'screen_mean':screen,'confirm_mean':res.get('selected_confirm_mean'),
                'hold_mean':hold_m,'delta_vs_baseline':hold_m-mean(base_hold),
                'winners_curse_gap_screen_minus_hold':screen-hold_m,'promotion_decision':res.get('promotion_decision'),
                'total_episode_evals':res.get('total_episode_evals')}
            print(f"  {name}: hold={hold_m:.4f} delta={hold_m-mean(base_hold):+.4f} gap={screen-hold_m:+.4f} gate={res.get('promotion_decision')}")
        trials.append(row)
    summary={'schema':'rsix.campaign4c.dev.v1','status':'DEVELOPMENT_ONLY_UNDERPOWERED','n_trials':N_TRIALS,'seeds':SEEDS,'budget_per_method_per_trial':N_CANDIDATES*EPS_PER_CANDIDATE+CONFIRM_EPISODES}
    for name in methods:
        holds=[t['methods'][name]['hold_mean'] for t in trials]
        deltas=[t['methods'][name]['delta_vs_baseline'] for t in trials]
        gaps=[t['methods'][name]['winners_curse_gap_screen_minus_hold'] for t in trials]
        m_d,lo,hi,p=paired_bootstrap_ci(deltas,seed=hash(name)&0xffff)
        summary[name]={'hold_mean':mean(holds),'delta_vs_baseline_mean':m_d,'ci95_lo':lo,'ci95_hi':hi,'p_one_sided_vs_baseline':p,'win_rate_vs_baseline':sum(1 for d in deltas if d>0)/len(deltas),'mean_winners_curse_gap':mean(gaps)}
    for name in ['conservative_lcb','reliability_first','failure_conditioned']:
        diffs=[trials[i]['methods'][name]['hold_mean']-trials[i]['methods']['random']['hold_mean'] for i in range(len(trials))]
        m,lo,hi,p=paired_bootstrap_ci(diffs,seed=hash(name+'r')&0xffff)
        summary[f'{name}_minus_random']={'mean':m,'ci95_lo':lo,'ci95_hi':hi,'p_one_sided':p,'win_rate':sum(1 for d in diffs if d>0)/len(diffs)}
    summary['trials']=trials
    jdump(out/'CAMPAIGN4C_RESULTS.json', summary)
    print(json.dumps({k:v for k,v in summary.items() if k!='trials'}, indent=2))
    print('DONE')
if __name__=='__main__': main()
