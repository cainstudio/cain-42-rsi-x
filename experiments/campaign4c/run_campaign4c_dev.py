#!/usr/bin/env python3
"""Campaign 4C dev (instrumented). DEV ONLY, NOT CONFIRMATORY.
Measures screening->fresh-holdout survival for PDE(v2, LCB+halving) vs RPS vs baseline.
Primary dev metric: P(selected candidate beats frozen baseline on fresh holdout).
"""
from __future__ import annotations
import copy, hashlib, json, math, random, statistics, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
V2=Path('/root/RSI-X-v2-evidence')
sys.path.insert(0,str(V2))
from improver.self_modification.self_modify import propose_policy_mutation as propose_policy_mutation_v2, DEFAULT_POLICY  # type: ignore
sys.path.pop(0); sys.path.insert(0,str(ROOT))
from improver.evaluation_engine.evaluator import evaluate_policy

SALT="RSIX-C4C-DEV-2026-12-20"
DISC=[7,8]; DEV_PER_DOMAIN=3; USE_ALL_SEEDS=True
FIXED_DISCOVERY_BUDGET=24; FIXED_EVAL_BUDGET=16

def jdump(p,o): p=Path(p); p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n")
def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def stdev(xs): return statistics.pstdev(xs) if len(xs)>1 else 0.0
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
    p=copy.deepcopy(p); p['discovery_budget']=FIXED_DISCOVERY_BUDGET; p['eval_budget']=FIXED_EVAL_BUDGET
    p['invention_quota']=int(max(0,min(p['discovery_budget'], int(p.get('invention_quota',2)))))
    p['accept_margin']=float(max(0.0,min(0.05,float(p.get('accept_margin',0.0)))))
    p['selection_ucb_c']=float(max(0.0,min(2.0,float(p.get('selection_ucb_c',0.5)))))
    ow=p.get('operator_weights',{})
    for k in ['mutate_param','crossover','strategy_switch','novelty','local_refine','compose_hybrid']:
        ow[k]=float(max(0.05,min(3.0,float(ow.get(k,1.0)))))
    p['operator_weights']=ow; return p
def policy_knob_vector(p):
    ow=p.get('operator_weights',{}); keys=['mutate_param','crossover','strategy_switch','novelty','local_refine','compose_hybrid']
    return [float(p.get('invention_quota',2)), float(p.get('accept_margin',0.0)), float(p.get('selection_ucb_c',0.5))] + [float(ow.get(k,1.0)) for k in keys]
def l2(a,b): return math.sqrt(sum((x-y)*(x-y) for x,y in zip(a,b)))
def eval_policy_on_episode(policy, salt, episode_idx):
    return evaluate_policy(policy, f"{salt}_ep{episode_idx}", dev_per_domain=DEV_PER_DOMAIN, seeds=DISC, use_all_seeds=USE_ALL_SEEDS)['improvement']

def random_policy(rng,parent):
    p=copy.deepcopy(parent); p['id']='randpol_'+hashlib.sha256(str(rng.random()).encode()).hexdigest()[:8]; p['origin']='random_search'
    p['invention_quota']=rng.randint(0,12); p['accept_margin']=round(rng.uniform(0.0,0.05),4); p['selection_ucb_c']=round(rng.uniform(0.0,2.0),4)
    for k in p['operator_weights']: p['operator_weights'][k]=round(rng.uniform(0.05,3.0),4)
    return clamp_policy(p)

def rps_search(parent,rng,salt,total_eval_calls,n_candidates):
    cands=[random_policy(rng,parent) for _ in range(n_candidates)]
    scores={c['id']:[] for c in cands}; ep=0
    for i in range(total_eval_calls):
        c=cands[i % n_candidates]; y=eval_policy_on_episode(c,salt,ep); scores[c['id']].append(y); ep+=1
    summaries=[]
    for c in cands:
        ys=scores[c['id']]; summaries.append({'policy':c,'id':c['id'],'origin':c.get('origin'),'n':len(ys),'mean':mean(ys),'stdev':stdev(ys),'ys':ys})
    best=max(summaries,key=lambda x:(x['mean'],-x['stdev']))
    return {'procedure':'RPS','best':best,'candidates':summaries,'total_eval_calls':total_eval_calls}

def pde_search(parent,rng,salt,total_eval_calls,n_candidates):
    probe_y=eval_policy_on_episode(parent,salt,99991)
    evidence={'selector_stats':{},'accept_rate':0.05 if probe_y<=0 else 0.25,'best_by_domain':{},'dev_improvement':probe_y}
    cands=[]
    for i in range(n_candidates):
        if i < max(2,n_candidates//2):
            muts=propose_policy_mutation_v2(parent,rng,n=1,evidence=evidence)
            p=clamp_policy(muts[0]); p['origin']='pde_evidence_driven_v2'
        else:
            p=random_policy(rng,parent); p['origin']='pde_diversity_random'
        cands.append(p)
    seen=set(); uniq=[]
    for c in cands:
        if c['id'] in seen: c=c.copy(); c['id']=c['id']+'_'+str(len(uniq))
        seen.add(c['id']); uniq.append(c)
    cands=uniq[:n_candidates]
    scores={c['id']:[] for c in cands}; alive=list(range(len(cands))); spent=1; ep=0
    while spent < total_eval_calls and alive:
        for idx in list(alive):
            if spent>=total_eval_calls: break
            c=cands[idx]; y=eval_policy_on_episode(c,salt,ep); scores[c['id']].append(y); spent+=1; ep+=1
        if spent+len(alive) <= total_eval_calls and len(alive)>2:
            def lcb(idx):
                ys=scores[cands[idx]['id']]; m=mean(ys); s=stdev(ys) if len(ys)>1 else 0.1
                return m - 1.0*(s/math.sqrt(len(ys)))
            ranked=sorted(alive,key=lcb,reverse=True); keep_n=max(2,math.ceil(len(ranked)/2)); keep_list=list(ranked[:keep_n])
            best_vec=policy_knob_vector(cands[ranked[0]]); farthest=None; far_dist=-1
            for idx in ranked[keep_n:]:
                d=l2(policy_knob_vector(cands[idx]),best_vec)
                if d>far_dist: far_dist=d; farthest=idx
            if farthest is not None and far_dist>0.5 and len(keep_list)>=2: keep_list[-1]=farthest
            alive=keep_list
        else: break
    while spent < total_eval_calls and alive:
        def lcb2(idx):
            ys=scores[cands[idx]['id']]; m=mean(ys); s=stdev(ys) if len(ys)>1 else 0.1
            return m - 1.0*(s/max(1,math.sqrt(len(ys))))
        leader=max(alive,key=lcb2); y=eval_policy_on_episode(cands[leader],salt,ep); scores[cands[leader]['id']].append(y); spent+=1; ep+=1
    summaries=[]
    for c in cands:
        ys=scores[c['id']]
        if not ys: continue
        s=stdev(ys) if len(ys)>1 else 0.0; lcb=mean(ys)-1.0*(s/max(1,math.sqrt(len(ys))))
        summaries.append({'policy':c,'id':c['id'],'origin':c.get('origin'),'n':len(ys),'mean':mean(ys),'stdev':s,'lcb':lcb,'ys':ys})
    best=max(summaries,key=lambda x:(x.get('lcb',x['mean']),x['mean']))
    return {'procedure':'PDE_v2','best':best,'candidates':summaries,'total_eval_calls':spent,'probe_y':probe_y}

def eval_fresh(policy,salt,n_episodes):
    return [eval_policy_on_episode(policy,salt,k) for k in range(n_episodes)]

def main():
    out=ROOT/'experiments'/'campaign4c'/'dev_results.json'
    rng=random.Random(hashlib.sha256(SALT.encode()).hexdigest())
    parent=baseline_policy()
    N_TRIALS=4; FRESH_EPISODES=6; TOTAL_EVAL_CALLS=24; N_CANDIDATES=8
    trials=[]; all_candidate_lifecycles=[]
    for t in range(N_TRIALS):
        print(f'=== trial {t} ===')
        salt=f"{SALT}_trial{t}"
        rps=rps_search(parent,rng,salt+'_rps',TOTAL_EVAL_CALLS,N_CANDIDATES)
        pde=pde_search(parent,rng,salt+'_pde',TOTAL_EVAL_CALLS,N_CANDIDATES)
        fresh_salt=f"{SALT}_fresh_trial{t}"  # independent fresh partition (different salt)
        g0_fresh=eval_fresh(parent,fresh_salt,FRESH_EPISODES)
        # evaluate ALL candidates on fresh holdout for survival analysis (instrumentation cost, dev-only)
        for proc in [rps,pde]:
            for cand in proc['candidates']:
                fresh=eval_fresh(cand['policy'], fresh_salt, FRESH_EPISODES)
                cand['fresh_mean']=mean(fresh); cand['fresh_ys']=fresh
                cand['beats_baseline_fresh']=mean(fresh) > mean(g0_fresh)
                cand['screen_minus_fresh']=cand['mean']-mean(fresh)
                all_candidate_lifecycles.append({'trial':t,'procedure':proc['procedure'],'candidate_id':cand['id'],'origin':cand.get('origin'),
                    'screen_n':cand['n'],'screen_mean':cand['mean'],'screen_lcb':cand.get('lcb'),
                    'fresh_mean':cand['fresh_mean'],'screen_minus_fresh':cand['screen_minus_fresh'],
                    'beats_baseline_fresh':cand['beats_baseline_fresh']})
        rps_sel=rps['best']; pde_sel=pde['best']
        # fresh outcomes for selected
        rps_fresh=[rps_sel['fresh_mean']]; pde_fresh=[pde_sel['fresh_mean']] # already computed
        pde_beats_baseline = pde_sel['fresh_mean'] > mean(g0_fresh)
        rps_beats_baseline = rps_sel['fresh_mean'] > mean(g0_fresh)
        pde_beats_rps = pde_sel['fresh_mean'] > rps_sel['fresh_mean']
        # false positive: screen looked good (>0) but fresh lost to baseline
        rps_false_positive = (rps_sel['mean']>mean(g0_fresh)) and (not rps_beats_baseline)
        pde_false_positive = (pde_sel['mean']>0) and (not pde_beats_baseline)
        rec={'trial':t,
            'g0_fresh_mean':mean(g0_fresh),
            'rps_selected_screen_mean':rps_sel['mean'],'rps_selected_fresh_mean':rps_sel['fresh_mean'],'rps_shrinkage':rps_sel['mean']-rps_sel['fresh_mean'],
            'pde_selected_screen_mean':pde_sel['mean'],'pde_selected_screen_lcb':pde_sel.get('lcb'),'pde_selected_fresh_mean':pde_sel['fresh_mean'],'pde_shrinkage':pde_sel['mean']-pde_sel['fresh_mean'],
            'pde_beats_baseline_fresh':pde_beats_baseline,'rps_beats_baseline_fresh':rps_beats_baseline,'pde_beats_rps_fresh':pde_beats_rps,
            'rps_false_positive':rps_false_positive,'pde_false_positive':pde_false_positive,
            'pde_vs_g0_fresh_delta':pde_sel['fresh_mean']-mean(g0_fresh),'rps_vs_g0_fresh_delta':rps_sel['fresh_mean']-mean(g0_fresh)}
        trials.append(rec)
        print(' trial',t,'pde_fresh',pde_sel['fresh_mean'],'rps_fresh',rps_sel['fresh_mean'],'g0',mean(g0_fresh),'pde_beats_base',pde_beats_baseline)

    # aggregate
    pde_deltas=[t['pde_vs_g0_fresh_delta'] for t in trials]
    rps_deltas=[t['rps_vs_g0_fresh_delta'] for t in trials]
    pde_minus_rps=[t['pde_selected_fresh_mean']-t['rps_selected_fresh_mean'] for t in trials]
    m,lo,hi,p=paired_bootstrap_ci(pde_minus_rps,seed=999)
    mg,log,hig,pg=paired_bootstrap_ci(pde_deltas,seed=1001)
    mr,lor,hir,pr=paired_bootstrap_ci(rps_deltas,seed=1002)
    summary={'schema':'rsix.campaign4c.dev.v1','date_utc':'2026-12-20','salt':SALT,
        'note':'DEV ONLY. NOT CONFIRMATORY. Instrumented screening->fresh-holdout survival. Fresh holdout uses independent salt partition.',
        'n_trials':N_TRIALS,'fresh_episodes_per_trial':FRESH_EPISODES,'total_eval_calls_per_procedure':TOTAL_EVAL_CALLS,'n_candidates':N_CANDIDATES,
        'use_all_seeds':USE_ALL_SEEDS,
        'pde_minus_rps_fresh_delta_mean':m,'pde_minus_rps_fresh_ci95':[lo,hi],'pde_minus_rps_p_one_sided':p,
        'pde_vs_g0_fresh_delta_mean':mg,'pde_vs_g0_fresh_ci95':[log,hig],
        'rps_vs_g0_fresh_delta_mean':mr,'rps_vs_g0_fresh_ci95':[lor,hir],
        'pde_beats_baseline_rate':sum(1 for t in trials if t['pde_beats_baseline_fresh'])/len(trials),
        'rps_beats_baseline_rate':sum(1 for t in trials if t['rps_beats_baseline_fresh'])/len(trials),
        'pde_beats_rps_rate':sum(1 for t in trials if t['pde_beats_rps_fresh'])/len(trials),
        'pde_false_positive_rate':sum(1 for t in trials if t['pde_false_positive'])/len(trials),
        'rps_false_positive_rate':sum(1 for t in trials if t['rps_false_positive'])/len(trials),
        'mean_pde_shrinkage':mean([t['pde_shrinkage'] for t in trials]),
        'mean_rps_shrinkage':mean([t['rps_shrinkage'] for t in trials]),
        'trials':trials,'candidate_lifecycles':all_candidate_lifecycles,
        'decision':'PROMISING_DEVELOPMENT_SIGNAL' if (mg>0 and sum(1 for t in trials if t['pde_beats_baseline_fresh'])>=3 and m>0) else 'REDESIGN_REQUIRED'}
    jdump(out,summary)
    # small report
    report = Path(ROOT/'experiments'/'campaign4c'/'CAMPAIGN4C_REPORT.md')
    report.write_text(f"""# Campaign 4C Dev Report (instrumented, DEV ONLY)

## Status: {summary['decision']}

- n_trials={N_TRIALS}, fresh_episodes={FRESH_EPISODES}, eval_calls/procedure={TOTAL_EVAL_CALLS}, candidates={N_CANDIDATES}, all_seeds={USE_ALL_SEEDS}
- PDE-RPS fresh delta: {m:+.5f} CI [{lo:+.5f},{hi:+.5f}] p={p:.4f}
- PDE vs G0 fresh delta: {mg:+.5f} CI [{log:+.5f},{hig:+.5f}]
- RPS vs G0 fresh delta: {mr:+.5f} CI [{lor:+.5f},{hir:+.5f}]
- P(PDE beats baseline on fresh): {summary['pde_beats_baseline_rate']:.2f}
- P(RPS beats baseline on fresh): {summary['rps_beats_baseline_rate']:.2f}
- P(PDE beats RPS on fresh): {summary['pde_beats_rps_rate']:.2f}
- False-positive rate (selected but loses to baseline on fresh): PDE {summary['pde_false_positive_rate']:.2f}, RPS {summary['rps_false_positive_rate']:.2f}
- Mean shrinkage (screen-fresh): PDE {summary['mean_pde_shrinkage']:+.5f}, RPS {summary['mean_rps_shrinkage']:+.5f}

## Interpretation
DEV ONLY. Not confirmatory. Small n (underpowered for MDE=0.02). No promotion.
""")
    print(json.dumps({k:v for k,v in summary.items() if k not in ('trials','candidate_lifecycles')}, indent=2))
if __name__=='__main__':
    # Campaign 4F.3 universal execution boundary (fail-closed for protected modes)
    import argparse as _ap, importlib.util as _iu
    _pre=_ap.ArgumentParser(add_help=False)
    _pre.add_argument('--execution-mode', default='development')
    _pre.add_argument('--experiment-id', default='experiments/campaign4c/run_campaign4c_dev.py')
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
                      requested_budget=_known.requested_budget, auth_record_path=_known.auth_record, runner_id='experiments/campaign4c/run_campaign4c_dev.py')
            _found=True; break
    if not _found:
        raise SystemExit('{"ok":false,"error":"execution_boundary_not_found_fail_closed"}')

    main()
