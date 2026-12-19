#!/usr/bin/env python3
"""C3: selection reliability + second-order pilot (preregistered).
Writes only under experiments/c3_selection_power/. Does NOT touch G0-G10 artifacts.
"""
from __future__ import annotations
import argparse, json, math, os, random, statistics, sys, hashlib
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from improver.evaluation_engine.evaluator import evaluate_mechanism, evaluate_policy, make_task_suite
from improver.self_modification.self_modify import propose_policy_mutation, DEFAULT_POLICY

def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def stdev(xs): return statistics.pstdev(xs) if len(xs)>1 else 0.0
def ci95(xs):
    if len(xs)<2: return (mean(xs), mean(xs), mean(xs))
    m=mean(xs); s=statistics.stdev(xs); h=1.96*s/math.sqrt(len(xs)); return (m,m-h,m+h)

def ttest_ind(a,b):
    # Welch's t (approx) using normal for df large; report t and p-approx via normal tail
    ma,mb=mean(a),mean(b); va=statistics.pvariance(a) if len(a)>1 else 0.0; vb=statistics.pvariance(b) if len(b)>1 else 0.0
    se=math.sqrt(va/len(a)+vb/len(b)) if len(a)>1 and len(b)>1 else 1e-9
    t=(ma-mb)/se if se else 0.0
    # normal approx p
    p=math.erfc(abs(t)/math.sqrt(2))
    return t,p

def run_c3a(args):
    # Selection reliability: compare inner_selection modes
    modes = ["dev","two_stage","holdout"]
    eval_budget = args.eval_budget
    discovery_budget = args.discovery_budget
    dev_pd = args.dev_per_domain
    val_pd = args.val_per_domain
    episodes = args.episodes
    rows=[]
    for mode in modes:
        for ep in range(episodes):
            policy = dict(DEFAULT_POLICY)
            policy["id"] = f"pol_c3a_{mode}"
            policy["inner_selection"] = mode
            policy["discovery_budget"] = discovery_budget
            policy["eval_budget"] = eval_budget
            policy["invention_quota"] = 2
            policy["accept_margin"] = args.accept_margin
            policy["holdout_margin"] = args.holdout_margin
            # discovery (dev/hold inside) uses salt
            salt = f"c3a_{mode}_{ep}"
            res = evaluate_policy(policy, salt=salt, dev_per_domain=dev_pd, seeds=[0])
            # independent validation: disjoint salt + more seeds
            val_tasks = make_task_suite(f"c3a_val_{ep}", "val", val_pd, budget=eval_budget)
            val_seeds = list(range(args.val_seeds))
            base = {"id":"baseline","strategy":"epsilon_greedy","epsilon":0.3,"ucb_c":1.0,"prior":0.5,"warmup":1,"kind":"param"}
            base_val = evaluate_mechanism(base, val_tasks, val_seeds)["mean_quality"]
            best_val = evaluate_mechanism(res["best_mechanism"], val_tasks, val_seeds)["mean_quality"]
            rows.append({
                "mode": mode, "episode": ep, "salt": salt,
                "dev_improvement_reported": res["improvement"],
                "accepted_count": res["accepted"],
                "evals": res["evals"],
                "baseline_val": base_val,
                "best_val": best_val,
                "realized_val_gain": best_val - base_val,
                "false_accept": (best_val < base_val - 1e-9),
                "inner_selection": res.get("inner_selection"),
            })
    # aggregate
    agg={}
    for mode in modes:
        rs=[r for r in rows if r["mode"]==mode]
        gains=[r["realized_val_gain"] for r in rs]
        devs=[r["dev_improvement_reported"] for r in rs]
        agg[mode]={
            "n": len(rs),
            "realized_val_gain_mean": mean(gains),
            "realized_val_gain_ci95": ci95(gains),
            "reported_dev_improvement_mean": mean(devs),
            "false_accept_rate": mean([1.0 if r["false_accept"] else 0.0 for r in rs]),
            "mean_accepted_count": mean([r["accepted_count"] for r in rs]),
        }
    return {"rows": rows, "aggregate": agg, "config": vars(args)}

def run_c3b(args):
    # second-order pilot: selected mutated policy vs frozen G0, with controls
    episodes = args.power_episodes
    dev_pd = args.dev_per_domain
    val_pd = args.val_per_domain
    eval_budget = args.eval_budget
    discovery_budget = args.discovery_budget
    # propose a few policy mutations and pick by small dev screen (preregistered)
    rng = random.Random(20261219)
    candidates = propose_policy_mutation(DEFAULT_POLICY, rng, n=args.policy_candidates)
    # force inner_selection variant in some candidates
    for i,c in enumerate(candidates):
        c["inner_selection"] = ["dev","two_stage","holdout"][i % 3]
        c["discovery_budget"] = discovery_budget
        c["eval_budget"] = eval_budget
        c["invention_quota"] = min(c.get("invention_quota",2), 4)
    # screen
    screen=[]
    for c in candidates:
        vals=[evaluate_policy(c, salt=f"c3b_screen_{c['id']}_{k}", dev_per_domain=2, seeds=[0])["improvement"] for k in range(args.screen_episodes)]
        screen.append({"policy":c,"screen_mean":mean(vals),"screen_vals":vals})
    screen.sort(key=lambda x:x["screen_mean"], reverse=True)
    selected = screen[0]["policy"]
    random_control = candidates[-1]
    no_change = dict(DEFAULT_POLICY); no_change["id"]="policy_no_change"; no_change["inner_selection"]="dev"; no_change["discovery_budget"]=discovery_budget; no_change["eval_budget"]=eval_budget
    frozen = dict(DEFAULT_POLICY); frozen["id"]="policy_g0_frozen"; frozen["inner_selection"]="dev"; frozen["discovery_budget"]=discovery_budget; frozen["eval_budget"]=eval_budget

    def eval_pol(pol, ep):
        # yield under policy = improvement reported by evaluate_policy on dev suite (same metric as G0-G10)
        # plus independent validation gain of discovered mechanism
        res = evaluate_policy(pol, salt=f"c3b_{pol['id']}_{ep}", dev_per_domain=dev_pd, seeds=[0])
        val_tasks = make_task_suite(f"c3b_val_{pol['id']}_{ep}", "val", val_pd, budget=eval_budget)
        base = {"id":"baseline","strategy":"epsilon_greedy","epsilon":0.3,"ucb_c":1.0,"prior":0.5,"warmup":1,"kind":"param"}
        base_val = evaluate_mechanism(base, val_tasks, list(range(args.val_seeds)))["mean_quality"]
        best_val = evaluate_mechanism(res["best_mechanism"], val_tasks, list(range(args.val_seeds)))["mean_quality"]
        return {"policy_id":pol["id"],"episode":ep,"yield":res["improvement"],"accepted":res["accepted"],"val_gain":best_val-base_val,"base_val":base_val,"best_val":best_val}

    rows=[]
    for ep in range(episodes):
        for pol,label in [(frozen,"frozen_g0"),(selected,"selected"),(random_control,"random_policy"),(no_change,"no_change")]:
            r=eval_pol(pol,ep); r["label"]=label; rows.append(r)
    def summarize(label):
        ys=[r["yield"] for r in rows if r["label"]==label]
        vs=[r["val_gain"] for r in rows if r["label"]==label]
        return {"n":len(ys),"yield_mean":mean(ys),"yield_ci95":ci95(ys),"val_gain_mean":mean(vs),"val_gain_ci95":ci95(vs)}
    agg={lab:summarize(lab) for lab in ["frozen_g0","selected","random_policy","no_change"]}
    # deltas
    fy=[r["yield"] for r in rows if r["label"]=="frozen_g0"]
    sy=[r["yield"] for r in rows if r["label"]=="selected"]
    ry=[r["yield"] for r in rows if r["label"]=="random_policy"]
    dy=[sy[i]-fy[i] for i in range(len(sy))]
    dr=[sy[i]-ry[i] for i in range(len(sy))]
    t,p=ttest_ind(sy,fy)
    agg["delta_selected_minus_frozen"]={"mean":mean(dy),"ci95":ci95(dy),"t_approx":t,"p_approx_normal":p}
    agg["delta_selected_minus_random"]={"mean":mean(dr),"ci95":ci95(dr)}
    return {"rows":rows,"aggregate":agg,"screening":screen,"selected_policy":selected,"random_policy":random_control,"config":vars(args)}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['c3a','c3b','all'], default='all')
    ap.add_argument('--episodes', type=int, default=12)
    ap.add_argument('--power-episodes', type=int, default=20)
    ap.add_argument('--discovery-budget', type=int, default=24)
    ap.add_argument('--eval-budget', type=int, default=16)
    ap.add_argument('--dev-per-domain', type=int, default=3)
    ap.add_argument('--val-per-domain', type=int, default=3)
    ap.add_argument('--val-seeds', type=int, default=2)
    ap.add_argument('--policy-candidates', type=int, default=6)
    ap.add_argument('--screen-episodes', type=int, default=2)
    ap.add_argument('--accept-margin', type=float, default=0.0)
    ap.add_argument('--holdout-margin', type=float, default=0.0)
    ap.add_argument('--out', default='experiments/c3_selection_power/results.json')
    args=ap.parse_args()
    out={}
    out['meta']={'timestamp':datetime.now(timezone.utc).isoformat(),'git_commit':os.popen('git -C '+str(ROOT)+' rev-parse HEAD').read().strip(),'argv':sys.argv}
    if args.mode in ('c3a','all'): out['c3a']=run_c3a(args)
    if args.mode in ('c3b','all'): out['c3b']=run_c3b(args)
    out_path=ROOT/args.out
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, indent=2))
    print(json.dumps({'out':str(out_path),'c3a':out.get('c3a',{}).get('aggregate'),'c3b':{k:v for k,v in out.get('c3b',{}).get('aggregate',{}).items() if k.startswith('delta') or k in ('frozen_g0','selected','random_policy','no_change')}}, indent=2))

if __name__=='__main__': main()
