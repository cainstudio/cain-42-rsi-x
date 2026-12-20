#!/usr/bin/env python3
"""RSI-X Campaign 2: post-G5 plateau attack (stdlib-only).

Builds on frozen G0-G5 baseline. Adds:
- expanded invention grammar (6 templates) + compose_hybrid operator (code already in improver/)
- G6-G10 experimental lineage (same per-generation discovery budget; policy self-mod active)
- stronger second-order experiment (preregistered): 30 independent meta-episodes, equal budget, frozen G0 vs best post-G5 policy
- cross-domain transfer on genuinely different task families (SCHED, ROUTE)
- preserves all prior evidence; writes new artifacts under experiments/campaign2 and generations/G6..G10
"""
from __future__ import annotations
import copy, csv, hashlib, json, math, random, statistics, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from improver.evaluation_engine.evaluator import evaluate_mechanism, evaluate_policy, make_task_suite, make_transfer_task_suite, DOMAINS, TRANSFER_DOMAINS, solve_task
from improver.candidate_generation.generator import generate_candidates
from improver.invention_engine.invent import invent_mechanisms
from improver.adaptive_selection.selector import AdaptiveSelector
from improver.self_modification.self_modify import propose_policy_mutation, DEFAULT_POLICY

def jdump(p,o): p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n")
def jload(p): return json.loads(p.read_text())
def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def bootstrap_ci(xs,n=2000,alpha=0.05,seed=0):
    if not xs: return (0,0,0)
    r=random.Random(seed); m=mean(xs); sams=[]
    for _ in range(n): sams.append(mean([r.choice(xs) for _ in xs]))
    sams.sort(); return (m, sams[int(alpha/2*n)], sams[int((1-alpha/2)*n)-1])
def paired_bootstrap_ci(diffs,n=4000,alpha=0.05,seed=0):
    if not diffs: return (0,0,0,1)
    r=random.Random(seed); m=mean(diffs); sams=[]
    for _ in range(n): sams.append(mean([r.choice(diffs) for _ in diffs]))
    sams.sort(); lo=sams[int(alpha/2*n)]; hi=sams[int((1-alpha/2)*n)-1]
    p=sum(1 for v in sams if v<=0)/len(sams); return (m,lo,hi,p)

SALT="RSIX-C2-2026-12-18"
SEEDS=[11,22,33,44,55]
DISC=[7,8]

def baseline_policy():
    p=copy.deepcopy(DEFAULT_POLICY); p['id']='policy_g0'
    p.setdefault('operator_weights',{})['compose_hybrid']=p.get('operator_weights',{}).get('compose_hybrid',0.7)
    return p

# reuse generation runner logic (simplified copy for isolation)
def run_generation(gen, parent_mech, parent_policy, outdir: Path):
    gdir=outdir/"generations"/f"G{gen}"; gdir.mkdir(parents=True,exist_ok=True)
    rng=random.Random(hashlib.sha256(f"c2gen{gen}|{SALT}".encode()).hexdigest())
    dev=make_task_suite(f"{SALT}_g{gen}","dev",4, parent_policy.get('eval_budget',16))
    hold=make_task_suite(f"{SALT}_g{gen}","hold",4, parent_policy.get('eval_budget',16))
    selector=AdaptiveSelector(parent_policy)
    incumbent=copy.deepcopy(parent_mech)
    inc_dev=evaluate_mechanism(incumbent,dev,DISC)["mean_quality"]
    budget=int(parent_policy['discovery_budget']); inv_quota=int(parent_policy['invention_quota'])
    invented=invent_mechanisms(rng, inv_quota, salt=f"c2g{gen}")
    best=incumbent; best_dev=inc_dev; history=[]
    def _eval_cand(cand):
        nonlocal best,best_dev
        sc=evaluate_mechanism(cand,dev,DISC)["mean_quality"]
        delta=sc-best_dev; accepted=delta>float(parent_policy.get('accept_margin',0.0))
        selector.observe(cand.get('origin','unknown'), delta)
        rec={"candidate_id":cand.get('id'),"origin":cand.get('origin'),"kind":cand.get('kind'),
             "dev_score":sc,"delta_vs_incumbent":delta,"accepted":accepted}
        if cand.get('kind')=='program':
            rec['template']=cand.get('template'); rec['code_sha256']=hashlib.sha256(cand.get('code','').encode()).hexdigest()
        history.append(rec)
        if accepted: best,best_dev=cand,sc
    for cand in invented: _eval_cand(cand)
    remaining=max(0,budget-len(invented)); produced=0; batch=max(2,remaining//4) if remaining>0 else 0
    while produced < remaining:
        n=min(batch, remaining-produced)
        for cand in generate_candidates(best,rng,n=n,policy=parent_policy,adaptive=selector): _eval_cand(cand)
        produced+=n
    best_hold=evaluate_mechanism(best,hold,SEEDS)["mean_quality"]
    parent_hold=evaluate_mechanism(incumbent,hold,SEEDS)["mean_quality"]
    mechanism_adopted = best_hold > parent_hold
    # self-mod
    policy_before=copy.deepcopy(parent_policy); policy_after=copy.deepcopy(parent_policy)
    policy_search=[]; policy_adopted=False
    if gen>=2:
        def meta_yield(pol, salt_prefix, n_episodes=3):
            vals=[]
            for ep in range(n_episodes): vals.append(evaluate_policy(pol,f"{salt_prefix}_{ep}",dev_per_domain=3,seeds=DISC)["improvement"])
            return sum(vals)/len(vals)
        meta_salt=f"{SALT}_meta_g{gen}"; base_yield=meta_yield(parent_policy,meta_salt,3)
        best_policy=parent_policy; best_yield=base_yield
        for cand_pol in propose_policy_mutation(parent_policy,rng,n=8):
            cand_pol['discovery_budget']=parent_policy['discovery_budget']; cand_pol['eval_budget']=parent_policy['eval_budget']
            y=meta_yield(cand_pol,meta_salt,3)
            policy_search.append({"policy_id":cand_pol['id'],"yield":y,"delta":y-best_yield,"accepted":y>best_yield,
                                  "knobs":{k:cand_pol[k] for k in ["invention_quota","accept_margin","selection_ucb_c","operator_weights"]}})
            if y>best_yield: best_policy,best_yield=cand_pol,y
        meta_hold_salt=f"{SALT}_meta_hold_g{gen}"; base_hold_y=meta_yield(parent_policy,meta_hold_salt,3); cand_hold_y=meta_yield(best_policy,meta_hold_salt,3)
        policy_adopted = cand_hold_y > base_hold_y
        policy_after = best_policy if policy_adopted else parent_policy
        policy_search_meta={"base_meta_dev_yield":base_yield,"best_meta_dev_yield":best_yield,"base_meta_hold_yield":base_hold_y,"cand_meta_hold_yield":cand_hold_y,"adopted":policy_adopted,"n_dev_episodes":3,"n_hold_episodes":3}
    else:
        policy_search_meta={"note":"self-mod from G2 onward"}
    adopted_mech = best if mechanism_adopted else incumbent
    sealed=make_task_suite(f"{SALT}_sealed","sealed",5,parent_policy.get('eval_budget',16))
    sealed_score=evaluate_mechanism(adopted_mech,sealed,SEEDS)
    parent_sealed=evaluate_mechanism(parent_mech,sealed,SEEDS)
    manifest={"generation":gen,"salt":SALT,"parent_mechanism":parent_mech.get('id'),"adopted_mechanism":adopted_mech.get('id'),
              "mechanism_adopted":mechanism_adopted,"parent_hold_quality":parent_hold,"best_hold_quality":best_hold,
              "dev_incumbent_quality":inc_dev,"dev_best_quality":best_dev,"policy_before":policy_before.get('id'),"policy_after":policy_after.get('id'),
              "policy_adopted":policy_adopted,"n_candidates_evaluated":len(history),
              "n_invented":sum(1 for h in history if h['origin']=='invention_engine'),
              "n_invented_accepted":sum(1 for h in history if h['origin']=='invention_engine' and h['accepted']),
              "n_accepted":sum(1 for h in history if h['accepted']),
              "sealed_quality_mean":sealed_score['mean_quality'],"sealed_quality_by_domain":sealed_score['by_domain'],
              "parent_sealed_quality_mean":parent_sealed['mean_quality'],"delta_vs_parent_sealed":sealed_score['mean_quality']-parent_sealed['mean_quality']}
    jdump(gdir/'config.json',{"generation":gen,"policy":policy_after,"mechanism":adopted_mech,"parent_mechanism_id":parent_mech.get('id'),"parent_policy_id":parent_policy.get('id'),"salt":SALT})
    jdump(gdir/'policy_before.json',policy_before); jdump(gdir/'policy_after.json',policy_after)
    jdump(gdir/'mechanism.json',adopted_mech); jdump(gdir/'candidates.json',history)
    jdump(gdir/'policy_search.json',{"meta":policy_search_meta,"candidates":policy_search})
    jdump(gdir/'evaluation.json',{"sealed":sealed_score,"parent_sealed":parent_sealed,"manifest":manifest})
    jdump(gdir/'selector_stats.json',selector.stats())
    inv_dir=gdir/'invented'; inv_dir.mkdir(exist_ok=True)
    for cand in invented:
        (inv_dir/f"{cand['id']}.py").write_text(cand['code']); jdump(inv_dir/f"{cand['id']}.json",{k:v for k,v in cand.items() if k!='code'})
    lineage={"generation":gen,"parent_generation":gen-1,"inherited_mechanism":parent_mech.get('id'),"inherited_policy":parent_policy.get('id'),
             "adopted_mechanism":adopted_mech.get('id'),"adopted_policy":policy_after.get('id'),
             "mechanism_changed":adopted_mech.get('id')!=parent_mech.get('id'),"policy_changed":policy_after.get('id')!=parent_policy.get('id')}
    jdump(gdir/'lineage.json',lineage)
    return {"manifest":manifest,"mechanism":adopted_mech,"policy":policy_after}


def main(outdir: Path):
    # prereg
    jdump(outdir/'experiments/campaign2/preregistration_campaign2.json',{
        "schema":"rsix.campaign2.prereg.v1","date":"2026-12-18","salt":SALT,
        "purpose":"Post-G5 plateau attack and stronger second-order test.",
        "primary_second_order":"Mean discovery-yield improvement of best post-campaign policy vs frozen G0 policy over 30 independent meta-episodes (equal discovery budget).",
        "secondary":["G6-G10 sealed quality vs G5","cross-domain transfer (SCHED,ROUTE)","invention adoption rate","regressions"],
        "seeds":SEEDS,"discovery_seeds":DISC,"meta_episodes":30,
        "decision_rule":"Second-order SUPPORTED only if delta>0 and 95% bootstrap CI lower bound > 0. Otherwise INCONCLUSIVE/NOT SUPPORTED.",
        "controls":["frozen G0 policy","random search baseline","no-inheritance baseline"],
        "honesty":"No claim of AGI/full RSI; synthetic domains only; grammar human-authored."
    })

    # load G5 as starting point
    g5_cfg=jload(outdir/'generations/G5/config.json')
    mech=g5_cfg['mechanism']; policy=g5_cfg['policy']
    results=[]
    for gen in range(6,11):
        print(f"=== Running G{gen} ===")
        r=run_generation(gen,mech,policy,outdir)
        results.append(r['manifest']); mech=r['mechanism']; policy=r['policy']
        print(f" G{gen}: sealed={r['manifest']['sealed_quality_mean']:.4f} delta_vs_parent={r['manifest']['delta_vs_parent_sealed']:+.4f} mech_adopted={r['manifest']['mechanism_adopted']} policy_adopted={r['manifest']['policy_adopted']}")

    # evaluation on original sealed suite
    sealed=make_task_suite(f"RSIX-2026-12-18_sealed","sealed",5,16)
    comp=[]
    for gen in range(0,11):
        cfg=jload(outdir/f'generations/G{gen}/config.json')
        per_seed=[]
        for s in SEEDS:
            rows=[solve_task(t,cfg['mechanism'],s) for t in sealed]
            per_seed.append(mean([r['quality'] for r in rows]))
        m,lo,hi=bootstrap_ci(per_seed,seed=gen+200)
        comp.append({"generation":f"G{gen}","mean_quality":m,"ci95_lo":lo,"ci95_hi":hi,"per_seed":per_seed})
    jdump(outdir/'results/statistics/generational_comparison_g0_g10.json',comp)

    # stronger second-order: G0 vs best policy among G6-G10 (and G5) on 30 episodes
    print('=== Strong second-order experiment (30 episodes) ===')
    g0_pol=baseline_policy()
    # pick best candidate policy by meta-dev yield on separate selection episodes (not test episodes)
    candidates=[('G0',g0_pol)]
    for gen in range(5,11):
        candidates.append((f'G{gen}', jload(outdir/f'generations/G{gen}/config.json')['policy']))
    # selection phase (preregistered): choose by mean yield on 5 selection episodes disjoint from test
    sel_scores={}
    for name,pol in candidates:
        ys=[]
        for k in range(5):
            ys.append(evaluate_policy(pol,f"{SALT}_select_{name}_{k}",dev_per_domain=3,seeds=DISC)['improvement'])
        sel_scores[name]=mean(ys)
    best_name=max(sel_scores, key=lambda n: sel_scores[n])
    best_pol=dict(candidates)[best_name]
    # confirmatory test on 30 fresh episodes
    g0_y=[]; gx_y=[]
    for k in range(30):
        sy=f"{SALT}_confirm_{k}"
        g0_y.append(evaluate_policy(g0_pol,sy,dev_per_domain=3,seeds=DISC)['improvement'])
        gx_y.append(evaluate_policy(best_pol,sy,dev_per_domain=3,seeds=DISC)['improvement'])
    diffs=[gx_y[i]-g0_y[i] for i in range(len(g0_y))]
    m,lo,hi,p=paired_bootstrap_ci(diffs,seed=2026)
    second={"question":"Does selected post-G5 policy improve mechanism-discovery yield vs frozen G0 under equal compute?","selected_policy":best_name,
            "selection_scores":sel_scores,"n_confirmatory_episodes":30,"discovery_budget_equal":g0_pol['discovery_budget'],
            "g0_mean_yield":mean(g0_y),"selected_mean_yield":mean(gx_y),"delta_mean":m,"ci95_lo":lo,"ci95_hi":hi,"p_one_sided":p,
            "g0_yields":g0_y,"selected_yields":gx_y,
            "conclusion":"SUPPORTED within synthetic scope" if (lo>0 and m>0) else "INCONCLUSIVE/NOT SUPPORTED in this run"}
    jdump(outdir/'experiments/campaign2/second_order_campaign2.json',second)

    # cross-domain transfer (SCHED, ROUTE) - different task families
    print('=== Cross-domain transfer ===')
    transfer_tasks=make_transfer_task_suite(f"{SALT}_xfer2","transfer",8,20)
    xfer=[]
    for gen in range(0,11):
        cfg=jload(outdir/f'generations/G{gen}/config.json')
        xfer.append({"generation":f"G{gen}","cross_domain_transfer_mean":evaluate_mechanism(cfg['mechanism'],transfer_tasks,SEEDS)['mean_quality']})
    # random control
    rand=[]
    for sidx,s in enumerate(SEEDS):
        rng=random.Random(5000+sidx)
        dev=make_task_suite(f"{SALT}_rand_{sidx}","dev",4,16)
        best= {"id":"baseline_g0","kind":"param","strategy":"epsilon_greedy","epsilon":0.3,"ucb_c":1.0,"prior":0.5,"warmup":1,"origin":"baseline"}
        best_sc=evaluate_mechanism(best,dev,[7])['mean_quality']
        for _ in range(24):
            cand={"id":f"r{_}","kind":"param","strategy":rng.choice(["epsilon_greedy","ucb","thompson","successive_halving"]),
                  "epsilon":rng.uniform(0.01,0.9),"ucb_c":rng.uniform(0.1,3.0),"prior":rng.uniform(0,1),"warmup":rng.randint(1,4),"origin":"random_search"}
            sc=evaluate_mechanism(cand,dev,[7])['mean_quality']
            if sc>best_sc: best,best_sc=cand,sc
        rand.append(evaluate_mechanism(best,transfer_tasks,[s])['mean_quality'])
    xfer_res={"note":"Cross-domain transfer uses different task families SCHED/ROUTE (different n/noise/structure) not in original REPAIR/MATH/CAUSAL. Still synthetic.","domains":TRANSFER_DOMAINS,
              "g_scores":xfer,"random_control_mean":mean(rand),"random_control_per_seed":rand,
              "g10_vs_g0_delta":xfer[-1]['cross_domain_transfer_mean']-xfer[0]['cross_domain_transfer_mean'],
              "g10_vs_g5_delta":xfer[-1]['cross_domain_transfer_mean']-xfer[5]['cross_domain_transfer_mean']}
    jdump(outdir/'experiments/campaign2/cross_domain_transfer.json',xfer_res)

    # compounding G0-G10
    means=[c['mean_quality'] for c in comp]
    deltas=[{"from":comp[i-1]['generation'],"to":comp[i]['generation'],"delta":means[i]-means[i-1]} for i in range(1,len(comp))]
    regressions=[d for d in deltas if d['delta'] < -1e-9]
    jdump(outdir/'experiments/campaign2/compounding_g0_g10.json',{"means":comp,"deltas":deltas,"n_regressions":len(regressions),"regressions":regressions,"g10_minus_g0":means[-1]-means[0],"g10_minus_g5":means[-1]-means[5]})

    # report
    md=["# Campaign 2 Report (Post-G5)","","**AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED.**","","## What changed vs baseline",
        "- Expanded invention grammar from 4 to 6 templates (added `ucb_tuned`, `greedy_then_ucb`).",
        "- Added `compose_hybrid` candidate-generation operator (structural composition).",
        "- Added cross-domain transfer families SCHED/ROUTE (different structure/noise/n).",
        "- Ran G6-G10 with same per-generation budget and self-mod active.",
        "- Ran stronger second-order confirmatory test (30 meta-episodes, preregistered decision rule).",
        "- Baseline G0-G5 preserved in `experiments/baseline_snapshot/`.","","## G0-G10 sealed performance (original sealed suite)","",
        "| Gen | Mean | 95% CI |","|---|---:|---:|"]
    for c in comp: md.append(f"| {c['generation']} | {c['mean_quality']:.4f} | [{c['ci95_lo']:.4f}, {c['ci95_hi']:.4f}] |")
    md+=["",f"G10-G0 delta: {means[-1]-means[0]:+.4f}. G10-G5 delta: {means[-1]-means[5]:+.4f}. Regressions: {len(regressions)}.","",
         "## Stronger second-order (30 confirmatory meta-episodes)","",
         f"- Selected policy: {second['selected_policy']} (selection scores: {second['selection_scores']})",
         f"- G0 mean yield: {second['g0_mean_yield']:.4f}",
         f"- Selected mean yield: {second['selected_mean_yield']:.4f}",
         f"- Delta: {second['delta_mean']:+.4f} (95% CI [{second['ci95_lo']:.4f}, {second['ci95_hi']:.4f}], one-sided p={second['p_one_sided']:.4f})",
         f"- Conclusion: **{second['conclusion']}**","",
         "## Cross-domain transfer (SCHED/ROUTE, different families)","",
         "| Gen | Mean |","|---|---:|"]
    for r in xfer: md.append(f"| {r['generation']} | {r['cross_domain_transfer_mean']:.4f} |")
    md+=["",f"Random control: {mean(rand):.4f}. G10-G0 delta: {xfer_res['g10_vs_g0_delta']:+.4f}. G10-G5 delta: {xfer_res['g10_vs_g5_delta']:+.4f}.","",
         "## Honesty/limits","","- Still synthetic tasks (no real-world benchmark). Grammar remains human-authored (expanded, not removed).",
         "- No external replication. No GitHub publication verified by this run.",
         "- Second-order result must be read by CI, not point estimate.",
         "- Plateau indicates local optimum / search-space limit under current budget; not solved by this campaign unless metrics show it."]
    (outdir/'reports/CAMPAIGN2_REPORT.md').write_text('\n'.join(md)+"\n")
    jdump(outdir/'reports/campaign2_summary.json',{"g0_g10":comp,"second_order":second,"cross_domain_transfer":xfer_res,"compounding":{"g10_minus_g0":means[-1]-means[0],"g10_minus_g5":means[-1]-means[5],"n_regressions":len(regressions)}})
    print('DONE campaign2')

if __name__=='__main__':
    # Campaign 4F.3 universal execution boundary (fail-closed for protected modes)
    import argparse as _ap, importlib.util as _iu
    _pre=_ap.ArgumentParser(add_help=False)
    _pre.add_argument('--execution-mode', default='development')
    _pre.add_argument('--experiment-id', default='run_campaign2.py')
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
                      requested_budget=_known.requested_budget, auth_record_path=_known.auth_record, runner_id='run_campaign2.py')
            _found=True; break
    if not _found:
        raise SystemExit('{"ok":false,"error":"execution_boundary_not_found_fail_closed"}')

    main(Path('.').resolve())
