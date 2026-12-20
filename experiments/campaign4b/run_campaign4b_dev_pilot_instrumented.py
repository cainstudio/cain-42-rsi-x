#!/usr/bin/env python3
"""Campaign 4B instrumented dev pilot. DEV ONLY.
PDE uses v2 evidence-driven mutation (loaded from v2 evidence bundle) + successive halving + LCB + diversity.
RPS matched. Records per-candidate screening traces for winner's-curse diagnosis.
"""
from __future__ import annotations
import copy, hashlib, json, math, random, statistics, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
# load v2 evidence-driven self_modify
V2 = Path('/root/RSI-X-v2-evidence')
sys.path.insert(0, str(V2))
from improver.self_modification.self_modify import propose_policy_mutation as propose_policy_mutation_v2, DEFAULT_POLICY  # type: ignore
sys.path.pop(0)
sys.path.insert(0, str(ROOT))
from improver.evaluation_engine.evaluator import evaluate_policy

SALT="RSIX-C4B-DEV-2026-12-20"
DISC=[7,8]; DEV_PER_DOMAIN=3; USE_ALL_SEEDS=True
FIXED_DISCOVERY_BUDGET=24; FIXED_EVAL_BUDGET=16

def jdump(p,o): p=Path(p); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n")
def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def stdev(xs): return statistics.pstdev(xs) if len(xs)>1 else 0.0
def bootstrap_ci(xs,n=2000,alpha=0.05,seed=0):
    if not xs: return (0.0,0.0,0.0)
    r=random.Random(seed); m=mean(xs); sams=[]
    for _ in range(n): sams.append(mean([r.choice(xs) for _ in xs]))
    sams.sort(); return (m, sams[int(alpha/2*n)], sams[int((1-alpha/2)*n)-1])
def paired_bootstrap_ci(diffs,n=4000,alpha=0.05,seed=0):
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
    p['discovery_budget']=FIXED_DISCOVERY_BUDGET; p['eval_budget']=FIXED_EVAL_BUDGET
    p['invention_quota']=int(max(0,min(p['discovery_budget'], int(p.get('invention_quota',2)))))
    p['accept_margin']=float(max(0.0,min(0.05,float(p.get('accept_margin',0.0)))))
    p['selection_ucb_c']=float(max(0.0,min(2.0,float(p.get('selection_ucb_c',0.5)))))
    ow=p.get('operator_weights',{})
    for k in ['mutate_param','crossover','strategy_switch','novelty','local_refine','compose_hybrid']:
        ow[k]=float(max(0.05,min(3.0,float(ow.get(k,1.0)))))
    p['operator_weights']=ow
    return p

def policy_knob_vector(p):
    ow=p.get('operator_weights',{}); keys=['mutate_param','crossover','strategy_switch','novelty','local_refine','compose_hybrid']
    return [float(p.get('invention_quota',2)), float(p.get('accept_margin',0.0)), float(p.get('selection_ucb_c',0.5))] + [float(ow.get(k,1.0)) for k in keys]
def l2(a,b): return math.sqrt(sum((x-y)*(x-y) for x,y in zip(a,b)))

def eval_policy_on_episode(policy, salt, episode_idx):
    return evaluate_policy(policy, f"{salt}_ep{episode_idx}", dev_per_domain=DEV_PER_DOMAIN, seeds=DISC, use_all_seeds=USE_ALL_SEEDS)['improvement']

def random_policy(rng, parent):
    p=copy.deepcopy(parent); p['id']='randpol_'+hashlib.sha256(str(rng.random()).encode()).hexdigest()[:8]; p['origin']='random_search'
    p['invention_quota']=rng.randint(0,12); p['accept_margin']=round(rng.uniform(0.0,0.05),4); p['selection_ucb_c']=round(rng.uniform(0.0,2.0),4)
    for k in p['operator_weights']: p['operator_weights'][k]=round(rng.uniform(0.05,3.0),4)
    return clamp_policy(p)

def rps_search(parent, rng, salt, total_eval_calls, n_candidates):
    cands=[random_policy(rng,parent) for _ in range(n_candidates)]
    scores={c['id']:[] for c in cands}
    ep=0
    for i in range(total_eval_calls):
        ci=i % n_candidates; c=cands[ci]; y=eval_policy_on_episode(c, salt, ep); scores[c['id']].append(y); ep+=1
    summaries=[]
    for c in cands:
        ys=scores[c['id']]; summaries.append({'policy':c,'id':c['id'],'n':len(ys),'mean':mean(ys),'stdev':stdev(ys),'ys':ys})
    best=max(summaries, key=lambda x:(x['mean'],-x['stdev']))
    return {'procedure':'RPS','best':best,'candidates':summaries,'total_eval_calls':total_eval_calls}

def pde_search(parent, rng, salt, total_eval_calls, n_candidates):
    # probe for evidence (counted)
    probe_y=eval_policy_on_episode(parent, salt, 99991)
    evidence={'selector_stats':{},'accept_rate':0.05 if probe_y<=0 else 0.25,'best_by_domain':{},'dev_improvement':probe_y}
    cands=[]
    for i in range(n_candidates):
        if i < max(2, n_candidates//2):
            muts=propose_policy_mutation_v2(parent, rng, n=1, evidence=evidence)
            p=clamp_policy(muts[0]); p['origin']='pde_evidence_driven_v2'
        else:
            p=random_policy(rng,parent); p['origin']='pde_diversity_random'
        cands.append(p)
    # dedupe ids
    seen=set(); uniq=[]
    for c in cands:
        if c['id'] in seen: c=c.copy(); c['id']=c['id']+'_'+str(len(uniq))
        seen.add(c['id']); uniq.append(c)
    cands=uniq[:n_candidates]
    scores={c['id']:[] for c in cands}
    alive=list(range(len(cands))); spent=1; ep=0
    while spent < total_eval_calls and alive:
        for idx in list(alive):
            if spent >= total_eval_calls: break
            c=cands[idx]; y=eval_policy_on_episode(c, salt, ep); scores[c['id']].append(y); spent+=1; ep+=1
        if spent + len(alive) <= total_eval_calls and len(alive) > 2:
            def lcb(idx):
                ys=scores[cands[idx]['id']]; m=mean(ys); s=stdev(ys) if len(ys)>1 else 0.1
                return m - 1.0*(s/math.sqrt(len(ys)))
            ranked=sorted(alive,key=lcb,reverse=True)
            keep_n=max(2, math.ceil(len(ranked)/2))
            keep_list=list(ranked[:keep_n])
            best_vec=policy_knob_vector(cands[ranked[0]])
            farthest=None; far_dist=-1
            for idx in ranked[keep_n:]:
                d=l2(policy_knob_vector(cands[idx]), best_vec)
                if d>far_dist: far_dist=d; farthest=idx
            if farthest is not None and far_dist>0.5 and len(keep_list)>=2:
                keep_list[-1]=farthest
            alive=keep_list
        else:
            break
    while spent < total_eval_calls and alive:
        def lcb2(idx):
            ys=scores[cands[idx]['id']]; m=mean(ys); s=stdev(ys) if len(ys)>1 else 0.1
            return m - 1.0*(s/max(1,math.sqrt(len(ys))))
        leader=max(alive,key=lcb2)
        y=eval_policy_on_episode(cands[leader], salt, ep); scores[cands[leader]['id']].append(y); spent+=1; ep+=1
    summaries=[]
    for c in cands:
        ys=scores[c['id']]
        if not ys: continue
        s=stdev(ys) if len(ys)>1 else 0.0
        lcb=mean(ys)-1.0*(s/max(1,math.sqrt(len(ys))))
        summaries.append({'policy':c,'id':c['id'],'n':len(ys),'mean':mean(ys),'stdev':s,'lcb':lcb,'ys':ys})
    best=max(summaries, key=lambda x:(x['lcb'],x['mean']))
    return {'procedure':'PDE_v2_instrumented','best':best,'candidates':summaries,'total_eval_calls':spent,'probe_y':probe_y}

def confirmatory_eval(policy, salt, n_episodes):
    return [eval_policy_on_episode(policy, salt, k) for k in range(n_episodes)]

def main():
    # CAIN-42 fail-closed execution boundary (Campaign 4F.9 operation-level)
    import importlib.util as _iu, sys as _sys
    from pathlib import Path as _P
    _found=False
    for _up in [_P(__file__).resolve().parent, *_P(__file__).resolve().parents]:
        _cand=_up/'experiments/campaign4f6/fail_closed_guard.py'
        if _cand.exists():
            _s=_iu.spec_from_file_location('_cain_fc_guard',str(_cand)); _m=_iu.module_from_spec(_s); _s.loader.exec_module(_m)
            _m.guard_cli_runner(runner_id=str(_P(__file__).name), experiment_id_default=_P(__file__).name)
            _found=True; break
    if not _found:
        print('{"ok":false,"error":"fail_closed_guard_not_found"}', file=_sys.stderr); _sys.exit(2)
    out=ROOT/'experiments'/'campaign4b'/'dev_pilot_instrumented_results.json'
    rng=random.Random(hashlib.sha256(SALT.encode()).hexdigest())
    parent=baseline_policy()
    N_TRIALS=5; CONF_EPISODES=10; TOTAL_EVAL_CALLS=24; N_CANDIDATES=8
    trials=[]
    for t in range(N_TRIALS):
        print(f'=== trial {t} ===')
        salt=f"{SALT}_trial{t}"
        rps=rps_search(parent,rng,salt+'_rps',TOTAL_EVAL_CALLS,N_CANDIDATES)
        pde=pde_search(parent,rng,salt+'_pde',TOTAL_EVAL_CALLS,N_CANDIDATES)
        conf_salt=f"{SALT}_conf_trial{t}"
        rps_conf=confirmatory_eval(rps['best']['policy'], conf_salt, CONF_EPISODES)
        pde_conf=confirmatory_eval(pde['best']['policy'], conf_salt, CONF_EPISODES)
        g0_conf=confirmatory_eval(parent, conf_salt, CONF_EPISODES)
        diffs=[pde_conf[i]-rps_conf[i] for i in range(CONF_EPISODES)]
        m,lo,hi,p=paired_bootstrap_ci(diffs, seed=100+t)
        # winner's curse diagnostic: selection mean vs confirm mean for selected candidates
        rps_sel=rps['best']['mean']; rps_hold=mean(rps_conf)
        pde_sel=pde['best']['mean']; pde_hold=mean(pde_conf)
        rec={'trial':t,'budget_total_eval_calls':TOTAL_EVAL_CALLS,'n_candidates':N_CANDIDATES,
             'rps_best_selection_mean':rps_sel,'rps_confirm_mean':rps_hold,'rps_winners_curse_shrinkage':rps_sel-rps_hold,
             'pde_best_selection_mean':pde_sel,'pde_best_selection_lcb':pde['best'].get('lcb'),'pde_confirm_mean':pde_hold,'pde_winners_curse_shrinkage':pde_sel-pde_hold,
             'delta_pde_minus_rps':m,'ci95_lo':lo,'ci95_hi':hi,'p_one_sided':p,
             'pde_vs_g0_delta':mean([pde_conf[i]-g0_conf[i] for i in range(CONF_EPISODES)]),
             'rps_vs_g0_delta':mean([rps_conf[i]-g0_conf[i] for i in range(CONF_EPISODES)]),
             'pde_best_n_screen_evals':pde['best']['n'],'rps_best_n_screen_evals':rps['best']['n']}
        trials.append(rec)
        print(' trial',t,'delta',m,'ci',[lo,hi],'pde_wc',rec['pde_winners_curse_shrinkage'],'rps_wc',rec['rps_winners_curse_shrinkage'])
    deltas=[t['delta_pde_minus_rps'] for t in trials]
    m,lo,hi,p=paired_bootstrap_ci(deltas, seed=999)
    summary={'schema':'rsix.campaign4b.dev_pilot.instrumented.v1','date_utc':'2026-12-20','salt':SALT,
        'note':'DEV PILOT ONLY. Instrumented. Uses v2 evidence-driven mutation. Not confirmatory.',
        'n_trials':N_TRIALS,'confirm_episodes_per_trial':CONF_EPISODES,'budget_total_eval_calls':TOTAL_EVAL_CALLS,
        'n_candidates':N_CANDIDATES,'use_all_seeds':USE_ALL_SEEDS,
        'aggregate_delta_pde_minus_rps':m,'aggregate_ci95_lo':lo,'aggregate_ci95_hi':hi,'aggregate_p_one_sided':p,
        'pde_win_rate':sum(1 for t in trials if t['delta_pde_minus_rps']>0)/len(trials),
        'mean_pde_winners_curse_shrinkage':mean([t['pde_winners_curse_shrinkage'] for t in trials]),
        'mean_rps_winners_curse_shrinkage':mean([t['rps_winners_curse_shrinkage'] for t in trials]),
        'mean_pde_vs_g0':mean([t['pde_vs_g0_delta'] for t in trials]),
        'mean_rps_vs_g0':mean([t['rps_vs_g0_delta'] for t in trials]),
        'trials':trials,
        'decision':'GO_TO_POWERED_DEV' if (m>0 and sum(1 for t in trials if t['delta_pde_minus_rps']>0) >= 3) else 'REDESIGN'}
    jdump(out, summary)
    print(json.dumps({k:v for k,v in summary.items() if k!='trials'}, indent=2))

if __name__=='__main__':

    main()
