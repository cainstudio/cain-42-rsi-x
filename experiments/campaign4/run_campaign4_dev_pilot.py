#!/usr/bin/env python3
"""Campaign 4 DEV PILOT (not confirmatory).

Compares PolicyDiscoveryEngine (PDE) vs RandomPolicySearch (RPS) over the SAME
policy space with IDENTICAL total evaluate_policy-call budgets.

Honesty: dev pilot only. Do NOT treat as confirmatory evidence.
"""
from __future__ import annotations
import copy, hashlib, json, math, random, statistics, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from improver.evaluation_engine.evaluator import evaluate_policy, make_transfer_task_suite, evaluate_mechanism, make_task_suite, DOMAINS
from improver.self_modification.self_modify import propose_policy_mutation, DEFAULT_POLICY

SALT = "RSIX-C4-DEV-2026-12-20"
DISC = [7, 8]
DEV_PER_DOMAIN = 3
USE_ALL_SEEDS = True
# fairness: fixed
FIXED_DISCOVERY_BUDGET = 24
FIXED_EVAL_BUDGET = 16

def jdump(p, o):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(o, indent=2, ensure_ascii=False) + "\n")

def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def stdev(xs): return statistics.pstdev(xs) if len(xs) > 1 else 0.0

def bootstrap_ci(xs, n=2000, alpha=0.05, seed=0):
    if not xs: return (0.0,0.0,0.0)
    r=random.Random(seed); m=mean(xs); sams=[]
    for _ in range(n): sams.append(mean([r.choice(xs) for _ in xs]))
    sams.sort(); return (m, sams[int(alpha/2*n)], sams[int((1-alpha/2)*n)-1])

def paired_bootstrap_ci(diffs, n=4000, alpha=0.05, seed=0):
    if not diffs: return (0.0,0.0,0.0,1.0)
    r=random.Random(seed); m=mean(diffs); sams=[]
    for _ in range(n): sams.append(mean([r.choice(diffs) for _ in diffs]))
    sams.sort(); lo=sams[int(alpha/2*n)]; hi=sams[int((1-alpha/2)*n)-1]
    p=sum(1 for v in sams if v<=0)/len(sams); return (m,lo,hi,p)

def baseline_policy():
    p=copy.deepcopy(DEFAULT_POLICY); p['id']='policy_g0'
    p.setdefault('operator_weights',{})['compose_hybrid']=p.get('operator_weights',{}).get('compose_hybrid',0.7)
    return p

def clamp_policy(p):
    p=copy.deepcopy(p)
    p['discovery_budget']=FIXED_DISCOVERY_BUDGET
    p['eval_budget']=FIXED_EVAL_BUDGET
    p['invention_quota']=int(max(0,min(p['discovery_budget'], int(p.get('invention_quota',2)))))
    p['accept_margin']=float(max(0.0,min(0.05,float(p.get('accept_margin',0.0)))))
    p['selection_ucb_c']=float(max(0.0,min(2.0,float(p.get('selection_ucb_c',0.5)))))
    ow=p.get('operator_weights',{})
    for k in ['mutate_param','crossover','strategy_switch','novelty','local_refine','compose_hybrid']:
        ow[k]=float(max(0.05,min(3.0,float(ow.get(k,1.0)))))
    p['operator_weights']=ow
    return p

def policy_knob_vector(p):
    ow=p.get('operator_weights',{})
    keys=['mutate_param','crossover','strategy_switch','novelty','local_refine','compose_hybrid']
    return [float(p.get('invention_quota',2)), float(p.get('accept_margin',0.0)), float(p.get('selection_ucb_c',0.5))] + [float(ow.get(k,1.0)) for k in keys]

def l2(a,b):
    return math.sqrt(sum((x-y)*(x-y) for x,y in zip(a,b)))

def eval_policy_on_episode(policy, salt, episode_idx):
    # one evaluate_policy call = one policy-evaluation unit
    return evaluate_policy(policy, f"{salt}_ep{episode_idx}", dev_per_domain=DEV_PER_DOMAIN, seeds=DISC, use_all_seeds=USE_ALL_SEEDS)['improvement']

def random_policy(rng, parent):
    # uniform-ish random mutation over same space, fairness-fixed budgets
    p=copy.deepcopy(parent)
    p['id']='randpol_'+hashlib.sha256(str(rng.random()).encode()).hexdigest()[:8]
    p['origin']='random_search'
    p['invention_quota']=rng.randint(0,12)
    p['accept_margin']=round(rng.uniform(0.0,0.05),4)
    p['selection_ucb_c']=round(rng.uniform(0.0,2.0),4)
    for k in p['operator_weights']:
        p['operator_weights'][k]=round(rng.uniform(0.05,3.0),4)
    return clamp_policy(p)

def rps_search(parent, rng, salt, total_eval_calls, n_candidates):
    """Random Policy Search: sample n_candidates, allocate eval calls round-robin across shared episodes."""
    cands=[random_policy(rng,parent) for _ in range(n_candidates)]
    scores={c['id']:[] for c in cands}
    # round-robin allocation of total_eval_calls
    order=list(range(n_candidates))
    ep=0
    for i in range(total_eval_calls):
        ci=order[i % n_candidates]
        c=cands[ci]
        y=eval_policy_on_episode(c, salt, ep)
        scores[c['id']].append(y)
        ep+=1
    summaries=[]
    for c in cands:
        ys=scores[c['id']]
        summaries.append({'policy':c,'id':c['id'],'n':len(ys),'mean':mean(ys),'stdev':stdev(ys),'ys':ys})
    # RPS baseline selection: best by mean (predeclared)
    best=max(summaries, key=lambda x:(x['mean'],-x['stdev']))
    return {'procedure':'RPS','best':best,'candidates':summaries,'total_eval_calls':total_eval_calls}

def pde_search(parent, rng, salt, total_eval_calls, n_candidates):
    """PolicyDiscoveryEngine: evidence-driven proposals + successive halving + LCB selection + diversity."""
    # propose diverse pool: half evidence-driven/mutated, half random (for diversity)
    cands=[]
    # evidence-driven seed: do one small probe of parent to get signal
    probe_y=eval_policy_on_episode(parent, salt, 99991)  # 1 eval (counted)
    # use probe to bias: if low, favor exploration knobs
    evidence={'selector_stats':{},'accept_rate':0.05 if probe_y<=0 else 0.25,
              'best_by_domain':{},'dev_improvement':probe_y}
    for i in range(n_candidates):
        if i < max(2, n_candidates//2):
            try:
                muts=propose_policy_mutation(parent, rng, n=1, evidence=evidence)
            except TypeError:
                muts=propose_policy_mutation(parent, rng, n=1)
            p=clamp_policy(muts[0]); p['origin']='pde_evidence_driven'
        else:
            p=random_policy(rng,parent); p['origin']='pde_diversity_random'
        cands.append(p)
    # dedupe by id
    seen=set(); uniq=[]
    for c in cands:
        if c['id'] in seen: c['id']=c['id']+'_'+str(len(uniq))
        seen.add(c['id']); uniq.append(c)
    cands=uniq[:n_candidates]

    scores={c['id']:[] for c in cands}
    alive=list(range(len(cands)))
    spent=1  # probe
    ep=0
    # successive halving: rounds allocate 1 eval per alive candidate per round
    round_idx=0
    while spent < total_eval_calls and alive:
        round_idx+=1
        # evaluate each alive candidate once on shared episode index
        for idx in list(alive):
            if spent >= total_eval_calls: break
            c=cands[idx]
            y=eval_policy_on_episode(c, salt, ep)
            scores[c['id']].append(y)
            spent += 1
            ep += 1
        # if we can do another full round, halve (keep best by LCB, but preserve one diverse candidate)
        if spent + len(alive) <= total_eval_calls and len(alive) > 2:
            # compute LCB
            def lcb(idx):
                ys=scores[cands[idx]['id']]
                m=mean(ys); s=stdev(ys) if len(ys)>1 else 0.1
                return m - 1.0 * (s / math.sqrt(len(ys)))  # k=1 preregistered for dev
            ranked=sorted(alive, key=lcb, reverse=True)
            keep_n=max(2, math.ceil(len(ranked)/2))
            keep=set(ranked[:keep_n])
            # diversity: ensure at least one candidate far from current best survives if possible
            best_idx=ranked[0]
            best_vec=policy_knob_vector(cands[best_idx])
            farthest=None; far_dist=-1
            for idx in ranked[keep_n:]:
                d=l2(policy_knob_vector(cands[idx]), best_vec)
                if d>far_dist: far_dist=d; farthest=idx
            if farthest is not None and len(keep) >= 2:
                # replace last kept with farthest if farthest is diverse enough
                keep_list=list(ranked[:keep_n])
                if far_dist > 0.5:
                    keep_list[-1]=farthest
                keep=set(keep_list)
            alive=[i for i in ranked if i in keep]
        else:
            # not enough budget for another full round; break
            break
    # if budget remains, spend on top-2 alive
    while spent < total_eval_calls and alive:
        # focus on current LCB leader
        def lcb2(idx):
            ys=scores[cands[idx]['id']]
            m=mean(ys); s=stdev(ys) if len(ys)>1 else 0.1
            return m - 1.0*(s/max(1,math.sqrt(len(ys))))
        leader=max(alive, key=lcb2)
        y=eval_policy_on_episode(cands[leader], salt, ep)
        scores[cands[leader]['id']].append(y); spent+=1; ep+=1

    summaries=[]
    for c in cands:
        ys=scores[c['id']]
        if not ys: continue
        s=stdev(ys) if len(ys)>1 else 0.0
        lcb = mean(ys) - 1.0*(s/max(1,math.sqrt(len(ys))))
        summaries.append({'policy':c,'id':c['id'],'n':len(ys),'mean':mean(ys),'stdev':s,'lcb':lcb,'ys':ys})
    # PDE selection: best by LCB (uncertainty-aware, preregistered)
    best=max(summaries, key=lambda x:(x['lcb'], x['mean']))
    return {'procedure':'PDE','best':best,'candidates':summaries,'total_eval_calls':spent,'probe_y':probe_y,'n_candidates':n_candidates}

def confirmatory_eval(policy, salt, n_episodes):
    ys=[]
    for k in range(n_episodes):
        ys.append(eval_policy_on_episode(policy, salt, k))
    return ys

def main():
    out=ROOT/'experiments'/'campaign4'/'dev_pilot_results.json'
    rng=random.Random(hashlib.sha256(SALT.encode()).hexdigest())
    parent=baseline_policy()
    N_TRIALS=5          # dev pilot (prereg says 5)
    CONF_EPISODES=10    # dev pilot (prereg says 10)
    TOTAL_EVAL_CALLS=24 # equal budget per trial (eval_policy calls)
    N_CANDIDATES=8      # same candidate pool size

    trials=[]
    for t in range(N_TRIALS):
        print(f'=== trial {t} ===')
        salt=f"{SALT}_trial{t}"
        # matched budgets
        rps=rps_search(parent, rng, salt+'_rps', TOTAL_EVAL_CALLS, N_CANDIDATES)
        pde=pde_search(parent, rng, salt+'_pde', TOTAL_EVAL_CALLS, N_CANDIDATES)
        # independent confirmatory (dev-pilot only; uses DEV salts, not confirmatory)
        conf_salt=f"{SALT}_conf_trial{t}"
        rps_conf=confirmatory_eval(rps['best']['policy'], conf_salt, CONF_EPISODES)
        pde_conf=confirmatory_eval(pde['best']['policy'], conf_salt, CONF_EPISODES)
        diffs=[pde_conf[i]-rps_conf[i] for i in range(CONF_EPISODES)]
        m,lo,hi,p=paired_bootstrap_ci(diffs, seed=100+t)
        # also compare both to G0 baseline
        g0_conf=confirmatory_eval(parent, conf_salt, CONF_EPISODES)
        pde_vs_g0=[pde_conf[i]-g0_conf[i] for i in range(CONF_EPISODES)]
        rps_vs_g0=[rps_conf[i]-g0_conf[i] for i in range(CONF_EPISODES)]
        pm,plo,phi,pp=paired_bootstrap_ci(pde_vs_g0, seed=200+t)
        rm,rlo,rhi,rp=paired_bootstrap_ci(rps_vs_g0, seed=300+t)
        rec={
            'trial':t,
            'budget_total_eval_calls':TOTAL_EVAL_CALLS,
            'n_candidates':N_CANDIDATES,
            'rps_best_id':rps['best']['id'],'rps_best_selection_mean':rps['best']['mean'],'rps_best_n':rps['best']['n'],
            'pde_best_id':pde['best']['id'],'pde_best_selection_mean':pde['best']['mean'],'pde_best_selection_lcb':pde['best']['lcb'],'pde_best_n':pde['best']['n'],
            'pde_spent':pde['total_eval_calls'],
            'rps_confirm_mean':mean(rps_conf),'pde_confirm_mean':mean(pde_conf),
            'delta_pde_minus_rps':m,'ci95_lo':lo,'ci95_hi':hi,'p_one_sided':p,
            'pde_vs_g0_delta':pm,'pde_vs_g0_ci95':[plo,phi],
            'rps_vs_g0_delta':rm,'rps_vs_g0_ci95':[rlo,rhi],
            'confirm_episodes':CONF_EPISODES,
        }
        trials.append(rec)
        print(' trial',t,'delta pde-rps',m,'ci',[lo,hi],'pde_vs_g0',pm,'rps_vs_g0',rm)
    deltas=[t['delta_pde_minus_rps'] for t in trials]
    m,lo,hi,p=paired_bootstrap_ci(deltas, seed=999)
    summary={
        'schema':'rsix.campaign4.dev_pilot.v1',
        'date_utc':'2026-12-20',
        'salt':SALT,
        'note':'DEV PILOT ONLY. Not confirmatory. Uses dev salts only.',
        'n_trials':N_TRIALS,'confirm_episodes_per_trial':CONF_EPISODES,
        'budget_total_eval_calls':TOTAL_EVAL_CALLS,'n_candidates':N_CANDIDATES,
        'use_all_seeds':USE_ALL_SEEDS,'discovery_budget_per_eval':FIXED_DISCOVERY_BUDGET,
        'aggregate_delta_pde_minus_rps':m,'aggregate_ci95_lo':lo,'aggregate_ci95_hi':hi,'aggregate_p_one_sided':p,
        'pde_win_rate':sum(1 for t in trials if t['delta_pde_minus_rps']>0)/len(trials),
        'mean_pde_vs_g0':mean([t['pde_vs_g0_delta'] for t in trials]),
        'mean_rps_vs_g0':mean([t['rps_vs_g0_delta'] for t in trials]),
        'trials':trials,
        'decision':'GO_TO_CONFIRMATORY_DESIGN' if (m>0 and sum(1 for t in trials if t['delta_pde_minus_rps']>0) >= 3) else 'REDESIGN',
    }
    jdump(out, summary)
    print(json.dumps({k:v for k,v in summary.items() if k!='trials'}, indent=2))

if __name__=='__main__':
    main()
