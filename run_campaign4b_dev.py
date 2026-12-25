#!/usr/bin/env python3
"""Campaign 4B dev study (frozen draft protocol). Incremental, budget-matched."""
from __future__ import annotations
import copy, hashlib, json, random, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parent; sys.path.insert(0,str(ROOT))
from improver.policy_discovery.discover import PolicyDiscoveryConfig, guided_policy_search, random_policy_search, reliability_first_search, evaluate_policy_yield
from improver.self_modification.self_modify import DEFAULT_POLICY

def jdump(p,o): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n")
def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def paired_bootstrap(diffs,n=4000,seed=0):
    if not diffs: return (0.0,0.0,0.0,1.0)
    r=random.Random(seed); m=mean(diffs); sams=[]
    for _ in range(n): sams.append(mean([r.choice(diffs) for _ in diffs]))
    sams.sort(); lo=sams[int(0.025*n)]; hi=sams[int(0.975*n)-1]
    p=sum(1 for v in sams if v<=0)/len(sams); return (m,lo,hi,p)

def main():
    out=ROOT/'experiments/campaign4b'; out.mkdir(parents=True,exist_ok=True)
    base=copy.deepcopy(DEFAULT_POLICY); base['id']='policy_g0'
    base.setdefault('operator_weights',{})['compose_hybrid']=base.get('operator_weights',{}).get('compose_hybrid',0.7)
    cfg=PolicyDiscoveryConfig(n_candidates=6,screen_episodes=1,finalist_k=2,full_episodes=2,dev_per_domain=3,seeds=[7,8],use_all_seeds=True)
    N_TRIALS=40; CONFIRM_EP=2; salt_base='RSIX-C4B-FROZENDEV-2026-12-20'
    rows_path=out/'dev_trials.json'
    rows=[]
    if rows_path.exists():
        try: rows=json.loads(rows_path.read_text())
        except Exception: rows=[]
    done={r['trial'] for r in rows}
    for t in range(N_TRIALS):
        if t in done:
            print(f'=== skip {t} ==='); continue
        print(f'=== Trial {t} ==='); sys.stdout.flush()
        rs=random.Random(hashlib.sha256(f'{salt_base}:t{t}:r'.encode()).hexdigest())
        gs=random.Random(hashlib.sha256(f'{salt_base}:t{t}:g'.encode()).hexdigest())
        ls=random.Random(hashlib.sha256(f'{salt_base}:t{t}:l'.encode()).hexdigest())
        r_res=random_policy_search(base,cfg,rs,salt=f'{salt_base}:t{t}:rand')
        g_res=guided_policy_search(base,cfg,gs,salt=f'{salt_base}:t{t}:guided')
        l_res=reliability_first_search(base,cfg,ls,salt=f'{salt_base}:t{t}:rel')
        g_conf,_=evaluate_policy_yield(g_res['selected'],f'{salt_base}:c:t{t}:g',3,[7,8],CONFIRM_EP,True)
        r_conf,_=evaluate_policy_yield(r_res['selected'],f'{salt_base}:c:t{t}:r',3,[7,8],CONFIRM_EP,True)
        l_conf,_=evaluate_policy_yield(l_res['selected'],f'{salt_base}:c:t{t}:l',3,[7,8],CONFIRM_EP,True)
        b_conf,_=evaluate_policy_yield(base,f'{salt_base}:c:t{t}:b',3,[7,8],CONFIRM_EP,True)
        row={'trial':t,'base':b_conf,'guided':g_conf,'random':r_conf,'reliability_first':l_conf,
             'd_guided_base':g_conf-b_conf,'d_random_base':r_conf-b_conf,'d_rel_base':l_conf-b_conf,'d_guided_random':g_conf-r_conf,'d_rel_random':l_conf-r_conf,'d_rel_guided':l_conf-g_conf,
             'budget_guided':g_res['total_episode_evals'],'budget_random':r_res['total_episode_evals'],'budget_rel':l_res['total_episode_evals'],
             'rel_promoted':l_res.get('promoted'),'rel_reason':l_res.get('promotion_reason'),'rel_best_degradation':l_res.get('best_candidate_degradation'),
             'guided_selected':g_res['selected'].get('id'),'random_selected':r_res['selected'].get('id'),'rel_selected':l_res['selected'].get('id')}
        rows.append(row)
        jdump(rows_path, rows)
        print(f" t{t}: base={b_conf:.4f} guided={g_conf:.4f} random={r_conf:.4f} rel={l_conf:.4f} d_rel_base={row['d_rel_base']:+.4f} rel_promoted={row['rel_promoted']} reason={row['rel_reason']}")
        sys.stdout.flush()
    # summary
    def stats(diffs,name):
        m,lo,hi,p=paired_bootstrap(diffs,seed=hash(name)&0xffff)
        return {'mean':m,'ci95_lo':lo,'ci95_hi':hi,'p_one_sided_positive':p,'n':len(diffs)}
    summary={
        'schema':'rsix.campaign4b.frozen_dev.v1','status':'FROZEN_DEV_RUN_NOT_CONFIRMATORY','date':'2026-12-20','n_trials':len(rows),
        'config':{'n_candidates':cfg.n_candidates,'screen_episodes':cfg.screen_episodes,'finalist_k':cfg.finalist_k,'full_episodes':cfg.full_episodes,'confirm_episodes':CONFIRM_EP,'dev_per_domain':cfg.dev_per_domain,'seeds':cfg.seeds,'use_all_seeds':cfg.use_all_seeds,'salt_base':salt_base},
        'mean_base':mean([r['base'] for r in rows]),'mean_guided':mean([r['guided'] for r in rows]),'mean_random':mean([r['random'] for r in rows]),'mean_rel':mean([r['reliability_first'] for r in rows]),
        'd_guided_base':stats([r['d_guided_base'] for r in rows],'gb'),
        'd_random_base':stats([r['d_random_base'] for r in rows],'rb'),
        'd_rel_base':stats([r['d_rel_base'] for r in rows],'lb'),
        'd_guided_random':stats([r['d_guided_random'] for r in rows],'gr'),
        'd_rel_random':stats([r['d_rel_random'] for r in rows],'lr'),
        'd_rel_guided':stats([r['d_rel_guided'] for r in rows],'lg'),
        'rel_promotions':sum(1 for r in rows if r['rel_promoted']),'rel_rejections':sum(1 for r in rows if not r['rel_promoted']),
        'rel_reasons':{k:sum(1 for r in rows if r['rel_reason']==k) for k in sorted(set(r['rel_reason'] for r in rows))},
        'budget_matched': all(r['budget_guided']==r['budget_random']==r['budget_rel'] for r in rows),
        'honesty':'Dev study only. Not confirmatory. Power still limited (20 paired dev trials < ~76 recommended for 0.02 effect). No promotion without confirmatory prereg + untouched confirm.'
    }
    # decision
    d=summary['d_rel_base']; dr=summary['d_rel_random']
    summary['promotion_gate_pass']= bool(d['mean']>0 and d['ci95_lo']>0 and dr['mean']>0 and summary['n_trials']>=20)
    summary['verdict']= 'DEV_PROMOTION_CANDIDATE' if summary['promotion_gate_pass'] else 'DEV_NOT_CONFIRMED_NO_PROMOTION'
    jdump(out/'dev_summary.json', summary)
    print(json.dumps(summary, indent=2))

if __name__=='__main__':
    main()
