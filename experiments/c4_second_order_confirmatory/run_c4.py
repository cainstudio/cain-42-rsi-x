#!/usr/bin/env python3
"""C4 confirmatory second-order test (preregistered).

IMPORTANT: Run only from a committed revision. This script writes results under
experiments/c4_second_order_confirmatory/ and does not modify G0-G10 artifacts.
"""
from __future__ import annotations
import argparse, json, math, os, random, statistics, sys
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from improver.evaluation_engine.evaluator import evaluate_mechanism, evaluate_policy, make_task_suite
from improver.self_modification.self_modify import propose_policy_mutation, DEFAULT_POLICY

BASE_MECH = {"id":"baseline","strategy":"epsilon_greedy","epsilon":0.3,"ucb_c":1.0,"prior":0.5,"warmup":1,"kind":"param"}

def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def sd(xs): return statistics.stdev(xs) if len(xs) > 1 else 0.0

def bootstrap_ci(xs, n=5000, alpha=0.05, seed=0):
    rng=random.Random(seed)
    if not xs: return (0.0,0.0,0.0)
    means=[]
    for _ in range(n):
        samp=[xs[rng.randrange(len(xs))] for _ in range(len(xs))]
        means.append(mean(samp))
    means.sort()
    lo=means[int((alpha/2)*n)]
    hi=means[int((1-alpha/2)*n)-1]
    return (mean(xs), lo, hi)

def permutation_paired_p(a,b,n=10000,seed=0):
    # paired sign-flip permutation test for mean(a-b) > 0
    rng=random.Random(seed)
    diffs=[a[i]-b[i] for i in range(len(a))]
    obs=mean(diffs)
    cnt=0
    for _ in range(n):
        s=0.0
        for d in diffs:
            s += d if rng.random()<0.5 else -d
        if (s/len(diffs)) >= obs-1e-12: cnt+=1
    return cnt/n

def paired_t_p(a,b):
    diffs=[a[i]-b[i] for i in range(len(a))]
    m=mean(diffs); s=sd(diffs)
    se=s/math.sqrt(len(diffs)) if len(diffs)>1 else 1e-9
    t=m/se if se else 0.0
    # normal approx two-sided
    p_two = math.erfc(abs(t)/math.sqrt(2))
    return t,p_two

def cap_policy(p, discovery_budget, eval_budget, max_invention_quota=4):
    p=dict(p)
    p["discovery_budget"]=discovery_budget
    p["eval_budget"]=eval_budget
    p["invention_quota"]=min(int(p.get("invention_quota",2)), max_invention_quota, discovery_budget)
    return p

def screen_policies(args):
    rng=random.Random(20261219)
    cands=propose_policy_mutation(DEFAULT_POLICY, rng, n=args.screen_candidates)
    out=[]
    for i,c in enumerate(cands):
        c=cap_policy(c, args.discovery_budget, args.eval_budget)
        c["inner_selection"]=c.get("inner_selection","dev")
        vals=[]
        for k in range(args.screen_episodes):
            vals.append(evaluate_policy(c, salt=f"c4_screen_{c['id']}_{k}", dev_per_domain=args.dev_per_domain, seeds=[0])["improvement"])
        out.append({"policy":c, "screen_mean":mean(vals), "screen_vals":vals})
    out.sort(key=lambda x:x["screen_mean"], reverse=True)
    return out

def eval_one(policy, label, ep, args, discovery_budget=None):
    pol=cap_policy(policy, discovery_budget or args.discovery_budget, args.eval_budget)
    res=evaluate_policy(pol, salt=f"c4_confirm_{label}_{ep}", dev_per_domain=args.dev_per_domain, seeds=[0])
    val_tasks=make_task_suite(f"c4_val_{ep}", "val", args.val_per_domain, budget=args.eval_budget)
    base_val=evaluate_mechanism(BASE_MECH, val_tasks, list(range(args.val_seeds)))["mean_quality"]
    best_val=evaluate_mechanism(res["best_mechanism"], val_tasks, list(range(args.val_seeds)))["mean_quality"]
    return {
        "label":label, "episode":ep, "policy_id":pol.get("id"), "discovery_budget":pol.get("discovery_budget"),
        "eval_budget":pol.get("eval_budget"), "inner_selection":pol.get("inner_selection","dev"),
        "yield":res["improvement"], "accepted":res["accepted"], "evals":res["evals"],
        "base_val":base_val, "best_val":best_val, "val_gain":best_val-base_val,
    }

def summarize(rows, label):
    ys=[r["yield"] for r in rows if r["label"]==label]
    vs=[r["val_gain"] for r in rows if r["label"]==label]
    return {"n":len(ys), "yield_mean":mean(ys), "yield_sd":sd(ys), "yield_ci95_boot":bootstrap_ci(ys), "val_gain_mean":mean(vs), "val_gain_sd":sd(vs), "val_gain_ci95_boot":bootstrap_ci(vs)}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--episodes', type=int, default=30)
    ap.add_argument('--screen-candidates', type=int, default=8)
    ap.add_argument('--screen-episodes', type=int, default=3)
    ap.add_argument('--discovery-budget', type=int, default=24)
    ap.add_argument('--eval-budget', type=int, default=16)
    ap.add_argument('--dev-per-domain', type=int, default=3)
    ap.add_argument('--val-per-domain', type=int, default=3)
    ap.add_argument('--val-seeds', type=int, default=2)
    ap.add_argument('--out', default='experiments/c4_second_order_confirmatory/results.json')
    args=ap.parse_args()
    if args.episodes < 25:
        print('ERROR: preregistration requires >=25 paired episodes', file=sys.stderr); sys.exit(2)

    screen=screen_policies(args)
    selected=screen[0]["policy"]
    # random policy: fixed pick from same candidate set excluding selected (deterministic)
    random_policy=screen[-1]["policy"]
    frozen=dict(DEFAULT_POLICY); frozen["id"]="policy_g0_frozen"; frozen["inner_selection"]="dev"
    no_change=dict(DEFAULT_POLICY); no_change["id"]="policy_no_change"; no_change["inner_selection"]="dev"
    extra=dict(DEFAULT_POLICY); extra["id"]="policy_g0_extra_compute"; extra["inner_selection"]="dev"

    rows=[]
    for ep in range(args.episodes):
        rows.append(eval_one(frozen,'frozen_g0',ep,args))
        rows.append(eval_one(selected,'selected_improver',ep,args))
        rows.append(eval_one(random_policy,'random_policy',ep,args))
        rows.append(eval_one(no_change,'no_change',ep,args))
        rows.append(eval_one(extra,'extra_compute',ep,args, discovery_budget=args.discovery_budget*2))

    labels=['frozen_g0','selected_improver','random_policy','no_change','extra_compute']
    agg={l:summarize(rows,l) for l in labels}
    def series(label): return [r['yield'] for r in rows if r['label']==label]
    fy,sy,ry,ny=series('frozen_g0'),series('selected_improver'),series('random_policy'),series('no_change')
    delta=[sy[i]-fy[i] for i in range(len(sy))]
    t,p_two=paired_t_p(sy,fy)
    p_perm=permutation_paired_p(sy,fy)
    agg['primary_delta_selected_minus_frozen_g0']={'mean':mean(delta),'ci95_boot':bootstrap_ci(delta),'paired_t':t,'p_two_sided_normal_approx':p_two,'p_one_sided_permutation':p_perm}
    agg['delta_selected_minus_random']={'mean':mean([sy[i]-ry[i] for i in range(len(sy))]),'ci95_boot':bootstrap_ci([sy[i]-ry[i] for i in range(len(sy))])}
    agg['delta_selected_minus_no_change']={'mean':mean([sy[i]-ny[i] for i in range(len(sy))]),'ci95_boot':bootstrap_ci([sy[i]-ny[i] for i in range(len(sy))])}
    # decision
    ci=agg['primary_delta_selected_minus_frozen_g0']['ci95_boot']
    supported = (ci[1] > 0.0) and (agg['delta_selected_minus_random']['mean'] > 0.0) and (agg['delta_selected_minus_no_change']['mean'] > 0.0)
    agg['decision']={'supported': supported, 'claim':'second-order improver benefit supported (this harness)' if supported else 'INCONCLUSIVE / NOT SUPPORTED'}

    out={'meta':{'timestamp':datetime.now(timezone.utc).isoformat(),'git_commit':os.popen('git -C '+str(ROOT)+' rev-parse HEAD').read().strip(),'argv':sys.argv,'preregistered':'experiments/c4_second_order_confirmatory/PREREGISTRATION.md'},'config':vars(args),'screening':screen,'selected_policy':selected,'random_policy':random_policy,'rows':rows,'aggregate':agg}
    out_path=ROOT/args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2))
    summary_path=out_path.with_name('summary.json')
    summary_path.write_text(json.dumps({'meta':out['meta'],'config':out['config'],'selected_policy_id':selected.get('id'),'aggregate':agg}, indent=2))
    print(json.dumps({'out':str(out_path),'decision':agg['decision'],'primary':agg['primary_delta_selected_minus_frozen_g0']}, indent=2))

if __name__=='__main__': main()
