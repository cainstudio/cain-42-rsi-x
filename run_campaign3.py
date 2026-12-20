#!/usr/bin/env python3
"""RSI-X Campaign 3: compounding + selection-reliability upgrade (stdlib-only).

Builds on frozen G0-G10. Improvements (declared, tested here):
- Cross-generation inheritance of adaptive-selector stats (decayed) so operator credit compounds.
- Cross-generation elite archive passed to invention v2 (AST mutation/crossover of programs).
- Two-stage finalist selection: all candidates screened on dev; top-K finalists re-ranked on holdout
  with full seeds before adoption (targets dev-overfit bottleneck diagnosed in plateau report).
- Same per-generation discovery/eval budgets as prior campaigns for comparability.

Honesty: synthetic tasks, human-authored grammar/operators/evaluator, no external replication.
AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED.
"""
from __future__ import annotations
import copy, csv, hashlib, json, math, random, statistics, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from improver.evaluation_engine.evaluator import evaluate_mechanism, evaluate_policy, make_task_suite, make_transfer_task_suite, DOMAINS, TRANSFER_DOMAINS, solve_task
from improver.candidate_generation.generator import generate_candidates
from improver.invention_engine.invent import invent_mechanisms_v2
from improver.adaptive_selection.selector import AdaptiveSelector
from improver.self_modification.self_modify import propose_policy_mutation, DEFAULT_POLICY

SALT="RSIX-C3-2026-12-20"
SEEDS=[11,22,33,44,55]
DISC=[7,8]

def baseline_policy():
    p=copy.deepcopy(DEFAULT_POLICY); p['id']='policy_g0'
    p.setdefault('operator_weights',{})['compose_hybrid']=p.get('operator_weights',{}).get('compose_hybrid',0.7)
    return p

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

def load_prior_selector(outdir: Path, gen: int, policy):
    # inherit from previous generation's selector stats if present
    for g in range(gen-1, -1, -1):
        p = outdir/"generations"/f"G{g}"/"selector_stats.json"
        if p.exists():
            try:
                d = jload(p)
                # reconstruct as pseudo-prior: d is {origin:{n,mean_reward,ucb}} format
                counts={}; rewards={}
                for k,v in d.items():
                    if isinstance(v, dict) and 'n' in v:
                        counts[k]=int(v['n']); rewards[k]=float(v['mean_reward'])*int(v['n'])
                return {"counts":counts,"rewards":rewards,"total":sum(counts.values())}
            except Exception:
                return None
    return None

def load_elite_archive(outdir: Path, max_items=12):
    """Collect previously adopted/strong program mechanisms for mutation/crossover."""
    archive=[]
    for gdir in sorted((outdir/"generations").glob("G*")):
        mech_p=gdir/"mechanism.json"
        if mech_p.exists():
            m=jload(mech_p)
            if m.get('kind')=='program' and m.get('code'):
                archive.append(m)
        # also include accepted invented candidates
        cand_p=gdir/"candidates.json"
        inv_dir=gdir/"invented"
        if cand_p.exists() and inv_dir.exists():
            try:
                cands=jload(cand_p)
                for c in cands:
                    if c.get('accepted') and c.get('origin') in ('invention_engine','invention_mutation','invention_crossover'):
                        cid=c.get('candidate_id')
                        ip=inv_dir/f"{cid}.json"; cp=inv_dir/f"{cid}.py"
                        if ip.exists() and cp.exists():
                            rec=jload(ip); rec['code']=cp.read_text(); rec['id']=cid; rec['kind']='program'
                            archive.append(rec)
            except Exception:
                pass
    # dedupe by code hash, keep latest
    seen={}; out=[]
    for m in archive:
        h=hashlib.sha256((m.get('code') or m.get('id','')).encode()).hexdigest()
        seen[h]=m
    for m in seen.values(): out.append(m)
    return out[-max_items:]

def run_generation(gen, parent_mech, parent_policy, outdir: Path):
    gdir=outdir/"generations"/f"G{gen}"; gdir.mkdir(parents=True,exist_ok=True)
    rng=random.Random(hashlib.sha256(f"c3gen{gen}|{SALT}".encode()).hexdigest())
    dev=make_task_suite(f"{SALT}_g{gen}","dev",4, parent_policy.get('eval_budget',16))
    hold=make_task_suite(f"{SALT}_g{gen}","hold",4, parent_policy.get('eval_budget',16))
    selector=AdaptiveSelector(parent_policy)
    prior = load_prior_selector(outdir, gen, parent_policy)
    if prior:
        selector.merge_inherited(prior, decay=0.5)
    elite_archive = load_elite_archive(outdir, max_items=12)

    incumbent=copy.deepcopy(parent_mech)
    inc_dev=evaluate_mechanism(incumbent,dev,DISC)["mean_quality"]
    budget=int(parent_policy['discovery_budget']); inv_quota=int(parent_policy['invention_quota'])
    invented=invent_mechanisms_v2(rng, inv_quota, salt=f"c3g{gen}", archive=elite_archive)
    best=incumbent; best_dev=inc_dev; history=[]; all_candidates=[]
    def _eval_cand(cand):
        nonlocal best,best_dev
        sc=evaluate_mechanism(cand,dev,DISC)["mean_quality"]
        delta=sc-best_dev; accepted=delta>float(parent_policy.get('accept_margin',0.0))
        selector.observe(cand.get('origin','unknown'), delta)
        rec={"candidate_id":cand.get('id'),"origin":cand.get('origin'),"kind":cand.get('kind'),
             "dev_score":sc,"delta_vs_incumbent":delta,"accepted":accepted}
        if cand.get('kind')=='program':
            rec['template']=cand.get('template'); rec['code_sha256']=hashlib.sha256(cand.get('code','').encode()).hexdigest()
        history.append(rec); all_candidates.append((sc,cand))
        if accepted: best,best_dev=cand,sc
    for cand in invented: _eval_cand(cand)
    remaining=max(0,budget-len(invented)); produced=0; batch=max(2,remaining//4) if remaining>0 else 0
    while produced < remaining:
        n=min(batch, remaining-produced)
        for cand in generate_candidates(best,rng,n=n,policy=parent_policy,adaptive=selector): _eval_cand(cand)
        produced+=n

    # Two-stage finalist selection: re-rank top-K on holdout with full seeds
    K=3
    ranked=sorted(all_candidates, key=lambda x:x[0], reverse=True)
    finalists=[c for _,c in ranked[:K]]
    # always include incumbent as reference
    parent_hold=evaluate_mechanism(incumbent,hold,SEEDS)["mean_quality"]
    finalist_scores=[]
    for cand in finalists:
        hs=evaluate_mechanism(cand,hold,SEEDS)["mean_quality"]
        finalist_scores.append({"candidate_id":cand.get('id'),"holdout":hs,"dev":next((s for s,c2 in all_candidates if c2.get('id')==cand.get('id')),None)})
    # pick best by holdout among finalists
    best_final=incumbent; best_hold=parent_hold
    for cand in finalists:
        hs=evaluate_mechanism(cand,hold,SEEDS)["mean_quality"]
        if hs>best_hold:
            best_hold=hs; best_final=cand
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

    adopted_mech = best_final if mechanism_adopted else incumbent
    sealed=make_task_suite(f"{SALT}_sealed","sealed",5,parent_policy.get('eval_budget',16))
    sealed_score=evaluate_mechanism(adopted_mech,sealed,SEEDS)
    parent_sealed=evaluate_mechanism(parent_mech,sealed,SEEDS)
    manifest={"generation":gen,"salt":SALT,"parent_mechanism":parent_mech.get('id'),"adopted_mechanism":adopted_mech.get('id'),
              "mechanism_adopted":mechanism_adopted,"parent_hold_quality":parent_hold,"best_hold_quality":best_hold,
              "dev_incumbent_quality":inc_dev,"dev_best_quality":best_dev,
              "policy_before":policy_before.get('id'),"policy_after":policy_after.get('id'),
              "policy_adopted":policy_adopted,"n_candidates_evaluated":len(history),
              "n_invented":sum(1 for h in history if h['origin']=='invention_engine'),
              "n_mutated":sum(1 for h in history if h['origin'] in ('invention_mutation','invention_crossover')),
              "n_invented_accepted":sum(1 for h in history if h['origin']=='invention_engine' and h['accepted']),
              "n_accepted":sum(1 for h in history if h['accepted']),
              "finalist_recheck":finalist_scores,
              "inherited_selector_prior": bool(prior),
              "elite_archive_size": len(elite_archive),
              "sealed_quality_mean":sealed_score['mean_quality'],"sealed_quality_by_domain":sealed_score['by_domain'],
              "parent_sealed_quality_mean":parent_sealed['mean_quality'],"delta_vs_parent_sealed":sealed_score['mean_quality']-parent_sealed['mean_quality']}
    jdump(gdir/'config.json',{"generation":gen,"policy":policy_after,"mechanism":adopted_mech,"parent_mechanism_id":parent_mech.get('id'),"parent_policy_id":parent_policy.get('id'),"salt":SALT,"campaign":"c3"})
    jdump(gdir/'policy_before.json',policy_before); jdump(gdir/'policy_after.json',policy_after)
    jdump(gdir/'mechanism.json',adopted_mech); jdump(gdir/'candidates.json',history)
    jdump(gdir/'policy_search.json',{"meta":policy_search_meta,"candidates":policy_search})
    jdump(gdir/'evaluation.json',{"sealed":sealed_score,"parent_sealed":parent_sealed,"manifest":manifest})
    jdump(gdir/'selector_stats.json',selector.stats())
    inv_dir=gdir/'invented'; inv_dir.mkdir(exist_ok=True)
    for cand in invented:
        code=cand.get('code'); 
        if code: (inv_dir/f"{cand['id']}.py").write_text(code)
        jdump(inv_dir/f"{cand['id']}.json",{k:v for k,v in cand.items() if k!='code'})
    lineage={"generation":gen,"parent_generation":gen-1,"inherited_mechanism":parent_mech.get('id'),"inherited_policy":parent_policy.get('id'),
             "adopted_mechanism":adopted_mech.get('id'),"adopted_policy":policy_after.get('id'),
             "mechanism_changed":adopted_mech.get('id')!=parent_mech.get('id'),"policy_changed":policy_after.get('id')!=parent_policy.get('id'),
             "inherited_selector_prior":bool(prior),"elite_archive_size":len(elite_archive)}
    jdump(gdir/'lineage.json',lineage)
    return {"manifest":manifest,"mechanism":adopted_mech,"policy":policy_after}


def main(outdir: Path):
    jdump(outdir/'experiments/campaign3/preregistration_campaign3.json',{
        "schema":"rsix.campaign3.prereg.v1","date":"2026-12-20","salt":SALT,
        "purpose":"Test whether cross-generation selector inheritance + program mutation/crossover + two-stage finalist holdout re-ranking breaks the post-G1 plateau under equal budget.",
        "changes_vs_c2":["inherited decayed selector stats across generations","elite program archive passed into invention v2 (AST mutation/crossover)","two-stage finalist selection: top-K dev candidates re-ranked on holdout (full seeds) before adoption"],
        "fixed_budgets":{"discovery_budget_per_generation":24,"eval_budget":16,"meta_policy_candidates":8,"meta_episodes_dev":3,"meta_episodes_hold":3},
        "primary":"G11-G15 sealed mean quality on original sealed suite vs G10 and G0; any adoption beyond G10.",
        "secondary":"second-order confirmatory G0 vs best G10-G15 policy (20 episodes, equal budget); cross-domain transfer SCHED/ROUTE.",
        "decision_rule":"Improvement supported only if sealed delta > 0 with non-overlapping directional evidence and no fabricated claims; second-order supported only if CI lower bound > 0.",
        "honesty":"Synthetic only; no AGI/full RSI claim; human-authored operators/grammar/evaluator."
    })

    g10_cfg=jload(outdir/'generations/G10/config.json')
    mech=g10_cfg['mechanism']; policy=g10_cfg['policy']
    results=[]
    for gen in range(11,16):
        gdir=outdir/"generations"/f"G{gen}"
        if (gdir/"evaluation.json").exists():
            print(f"=== Skipping G{gen} (already exists) ===")
            cfg=jload(gdir/"config.json"); mech=cfg['mechanism']; policy=cfg['policy']
            results.append(jload(gdir/"evaluation.json")['manifest'])
            continue
        print(f"=== Running G{gen} ===")
        r=run_generation(gen,mech,policy,outdir)
        results.append(r['manifest']); mech=r['mechanism']; policy=r['policy']
        m=r['manifest']
        print(f" G{gen}: sealed={m['sealed_quality_mean']:.4f} delta_vs_parent={m['delta_vs_parent_sealed']:+.4f} mech_adopted={m['mechanism_adopted']} policy_adopted={m['policy_adopted']} invented={m['n_invented']} mutated={m['n_mutated']}")

    # sealed comparison on ORIGINAL sealed suite for comparability
    sealed=make_task_suite("RSIX-2026-12-18_sealed","sealed",5,16)
    comp=[]
    for gen in range(0,16):
        gdir=outdir/f'generations/G{gen}'
        if not (gdir/'config.json').exists():
            continue
        cfg=jload(gdir/'config.json')
        per_seed=[]
        for s in SEEDS:
            rows=[solve_task(t,cfg['mechanism'],s) for t in sealed]
            per_seed.append(mean([r['quality'] for r in rows]))
        m,lo,hi=bootstrap_ci(per_seed,seed=gen+300)
        comp.append({"generation":f"G{gen}","mean_quality":m,"ci95_lo":lo,"ci95_hi":hi,"per_seed":per_seed})
    jdump(outdir/'results/statistics/generational_comparison_g0_g15.json',comp)

    # paired G15 vs G10 and G15 vs G0
    def paired(a,b,name_a,name_b):
        ga=next(x for x in comp if x['generation']==name_a)
        gb=next(x for x in comp if x['generation']==name_b)
        diffs=[ga['per_seed'][i]-gb['per_seed'][i] for i in range(len(SEEDS))]
        m,lo,hi,p=paired_bootstrap_ci(diffs,seed=3030)
        return {"a":name_a,"b":name_b,"a_mean":mean(ga['per_seed']),"b_mean":mean(gb['per_seed']),"delta":m,"ci95_lo":lo,"ci95_hi":hi,"p_one_sided":p}
    pairs={"g15_vs_g10":paired('G15','G10','G15','G10'),"g15_vs_g0":paired('G15','G0','G15','G0'),"g10_vs_g0":paired('G10','G0','G10','G0')}

    # second-order confirmatory
    print('=== Second-order confirmatory (20 episodes) ===')
    g0_pol=baseline_policy()
    candidates=[('G0',g0_pol)]
    for gen in range(10,16):
        gp=outdir/f'generations/G{gen}/config.json'
        if gp.exists(): candidates.append((f'G{gen}', jload(gp)['policy']))
    sel_scores={}
    for name,pol in candidates:
        ys=[]
        for k in range(5):
            ys.append(evaluate_policy(pol,f"{SALT}_select_{name}_{k}",dev_per_domain=3,seeds=DISC)['improvement'])
        sel_scores[name]=mean(ys)
    best_name=max(sel_scores,key=lambda n:sel_scores[n]); best_pol=dict(candidates)[best_name]
    g0_y=[]; gx_y=[]
    for k in range(20):
        sy=f"{SALT}_confirm_{k}"
        g0_y.append(evaluate_policy(g0_pol,sy,dev_per_domain=3,seeds=DISC)['improvement'])
        gx_y.append(evaluate_policy(best_pol,sy,dev_per_domain=3,seeds=DISC)['improvement'])
    diffs=[gx_y[i]-g0_y[i] for i in range(len(g0_y))]
    m,lo,hi,p=paired_bootstrap_ci(diffs,seed=4040)
    second={"question":"Does selected post-G10 policy improve mechanism-discovery yield vs frozen G0 under equal compute?","selected_policy":best_name,
            "selection_scores":sel_scores,"n_confirmatory_episodes":20,"discovery_budget_equal":g0_pol['discovery_budget'],
            "g0_mean_yield":mean(g0_y),"selected_mean_yield":mean(gx_y),"delta_mean":m,"ci95_lo":lo,"ci95_hi":hi,"p_one_sided":p,
            "conclusion":"SUPPORTED within synthetic scope" if (lo>0 and m>0) else "INCONCLUSIVE/NOT SUPPORTED in this run"}

    # cross-domain transfer
    print('=== Cross-domain transfer ===')
    transfer_tasks=make_transfer_task_suite(f"{SALT}_xfer3","transfer",8,20)
    xfer=[]
    for row in comp:
        gen=int(row['generation'][1:])
        cfg=jload(outdir/f'generations/G{gen}/config.json')
        xfer.append({"generation":row['generation'],"cross_domain_transfer_mean":evaluate_mechanism(cfg['mechanism'],transfer_tasks,SEEDS)['mean_quality']})

    # report
    lines=["# Campaign 3 Report (Post-G10 Plateau Attack)","","**AGI: NOT ESTABLISHED. FULL RSI: NOT ESTABLISHED.**","",
           "## Changes (real, code-level)",
           "- Cross-generation inheritance of adaptive-selector operator stats (decayed merge).",
           "- Invention v2: AST numeric-constant mutation and statement-block crossover from elite program archive.",
           "- Two-stage finalist selection: top-3 dev candidates re-ranked on holdout with full seeds before adoption.",
           "- Same per-generation budgets as Campaign 2 (discovery=24, eval_budget=16).","",
           "## Sealed performance (original sealed suite, G0-G15)","",
           "| Gen | Mean | 95% CI |","|---|---:|---:|"]
    for c in comp: lines.append(f"| {c['generation']} | {c['mean_quality']:.4f} | [{c['ci95_lo']:.4f}, {c['ci95_hi']:.4f}] |")
    lines+=["",f"G15-G10 delta: {pairs['g15_vs_g10']['delta']:+.4f} CI [{pairs['g15_vs_g10']['ci95_lo']:.4f}, {pairs['g15_vs_g10']['ci95_hi']:.4f}] p={pairs['g15_vs_g10']['p_one_sided']:.4f}",
            f"G15-G0 delta: {pairs['g15_vs_g0']['delta']:+.4f} CI [{pairs['g15_vs_g0']['ci95_lo']:.4f}, {pairs['g15_vs_g0']['ci95_hi']:.4f}] p={pairs['g15_vs_g0']['p_one_sided']:.4f}",
            f"G10-G0 delta: {pairs['g10_vs_g0']['delta']:+.4f} CI [{pairs['g10_vs_g0']['ci95_lo']:.4f}, {pairs['g10_vs_g0']['ci95_hi']:.4f}] p={pairs['g10_vs_g0']['p_one_sided']:.4f}",
            "","## Second-order (confirmatory)","",
            f"- Selected policy: {second['selected_policy']}",
            f"- G0 mean yield: {second['g0_mean_yield']:.4f}",
            f"- Selected mean yield: {second['selected_mean_yield']:.4f}",
            f"- Delta: {second['delta_mean']:+.4f} CI [{second['ci95_lo']:.4f}, {second['ci95_hi']:.4f}] p={second['p_one_sided']:.4f}",
            f"- Conclusion: **{second['conclusion']}**","",
            "## Cross-domain transfer (SCHED/ROUTE)","",
            "| Gen | Mean |","|---|---:|"]
    for r in xfer: lines.append(f"| {r['generation']} | {r['cross_domain_transfer_mean']:.4f} |")
    lines+=["",f"Delta G15-G10: {xfer[-1]['cross_domain_transfer_mean']-next(x['cross_domain_transfer_mean'] for x in xfer if x['generation']=='G10'):+.4f}",
            f"Delta G15-G0: {xfer[-1]['cross_domain_transfer_mean']-xfer[0]['cross_domain_transfer_mean']:+.4f}",
            "","## Limits","- Synthetic tasks only; no external replication.",
            "- Mutation/crossover operators are human-authored (machine applies them).",
            "- Small seeds/budget; claims scoped to this harness."]
    (outdir/'reports/CAMPAIGN3_REPORT.md').write_text('\n'.join(lines)+"\n")
    jdump(outdir/'reports/campaign3_summary.json',{"comparison":comp,"pairs":pairs,"second_order":second,"transfer":xfer,"manifests":results})
    print('DONE campaign3')

if __name__=='__main__':
    # Campaign 4F.3 universal execution boundary (fail-closed for protected modes)
    import argparse as _ap, importlib.util as _iu
    _pre=_ap.ArgumentParser(add_help=False)
    _pre.add_argument('--execution-mode', default='development')
    _pre.add_argument('--experiment-id', default='run_campaign3.py')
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
                      requested_budget=_known.requested_budget, auth_record_path=_known.auth_record, runner_id='run_campaign3.py')
            _found=True; break
    if not _found:
        raise SystemExit('{"ok":false,"error":"execution_boundary_not_found_fail_closed"}')

    main(ROOT)
