#!/usr/bin/env python3
"""Follow-up preregistered policy-yield pilot v2 (more episodes). NOT RSI proof."""
from __future__ import annotations
import json, hashlib, random, sys, os, platform, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from improver.evaluation_engine.evaluator import make_task_suite, solve_task  # noqa
from improver.candidate_generation.generator import generate_candidates  # noqa
def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def paired_bootstrap_ci(deltas, n=5000, seed=999):
    rng=random.Random(seed); m=len(deltas); stats=[]
    for _ in range(n): stats.append(mean([deltas[rng.randrange(m)] for _ in range(m)]))
    stats.sort(); return {"mean":mean(deltas),"ci95_lo":stats[int(0.025*n)],"ci95_hi":stats[int(0.975*n)],"n":m,"bootstrap_n":n,"bootstrap_seed":seed}
def eval_mech(mech, tasks, seed):
    return mean([solve_task(t, mech, seed)["normalized"] for t in tasks])
def run_episode(policy, incumbent, dev_tasks, holdout_tasks, rng, discovery_budget, eval_seed):
    cands = generate_candidates(incumbent, rng, discovery_budget, policy, adaptive=None)
    all_cands = [incumbent] + cands
    scored = []
    for c in all_cands:
        scored.append((eval_mech(c, dev_tasks, eval_seed), c))
    scored.sort(key=lambda x: x[0], reverse=True)
    best_dev, best = scored[0]
    holdout_score = eval_mech(best, holdout_tasks, eval_seed + 100000)
    return {"selected_id": best.get("id"), "selected_origin": best.get("origin","incumbent"), "selected_dev": best_dev, "selected_holdout": holdout_score, "n_candidates": len(all_cands)}
def main():
    pre={"title":"Policy-yield pilot v2 (more episodes)","date_utc":"2026-12-20","primary_endpoint":"selected_mechanism_holdout_mean_normalized_quality","episodes":20,"episode_seeds":list(range(2001,2021)),"discovery_budget":12,
         "dev_suite":{"salt":"pilot_policy_dev_v2_2026_12_20","split":"dev","per_domain":10,"budget":16},
         "holdout_suite":{"salt":"pilot_policy_holdout_v2_2026_12_20","split":"holdout_sealed","per_domain":15,"budget":16},
         "not_a_claim_of":["higher-order RSI proof","independent external replication","AGI"]}
    Path(__file__).parent.joinpath("policy_yield_v2_preregistration.json").write_text(json.dumps(pre, indent=2))
    policy_g0=json.loads((ROOT/'generations/G0/policy_after.json').read_text())
    policy_g10=json.loads((ROOT/'generations/G10/policy_after.json').read_text())
    incumbent=json.loads((ROOT/'generations/G0/mechanism.json').read_text())
    dev_tasks=make_task_suite(pre['dev_suite']['salt'], pre['dev_suite']['split'], pre['dev_suite']['per_domain'], pre['dev_suite']['budget'])
    holdout_tasks=make_task_suite(pre['holdout_suite']['salt'], pre['holdout_suite']['split'], pre['holdout_suite']['per_domain'], pre['holdout_suite']['budget'])
    rows=[]
    for ep_seed in pre['episode_seeds']:
        r0=run_episode(policy_g0, incumbent, dev_tasks, holdout_tasks, random.Random(ep_seed), pre['discovery_budget'], ep_seed)
        r10=run_episode(policy_g10, incumbent, dev_tasks, holdout_tasks, random.Random(ep_seed), pre['discovery_budget'], ep_seed)
        rows.append({"episode_seed":ep_seed,"g0_holdout":r0['selected_holdout'],"g10_holdout":r10['selected_holdout'],"delta":r10['selected_holdout']-r0['selected_holdout'],"g0_origin":r0['selected_origin'],"g10_origin":r10['selected_origin']})
    deltas=[r['delta'] for r in rows]
    ci=paired_bootstrap_ci(deltas)
    verdict="INCONCLUSIVE"
    if ci['ci95_lo']>0: verdict="SUPPORTED_FOR_PILOT_ONLY"
    elif ci['ci95_hi']<0: verdict="NOT_SUPPORTED"
    out={"preregistration":pre,"environment":{"python":sys.version,"platform":platform.platform(),"timestamp_utc":time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},"episodes":rows,"g0_mean":mean([r['g0_holdout'] for r in rows]),"g10_mean":mean([r['g10_holdout'] for r in rows]),"comparison":ci,"decision":{"verdict":verdict,"interpretation":"Second-order-style policy-yield pilot v2. NOT higher-order RSI proof. NOT independent replication."}}
    Path(__file__).parent.joinpath("policy_yield_v2_result.json").write_text(json.dumps(out, indent=2))
    print(json.dumps({"verdict":verdict,"g0_mean":out['g0_mean'],"g10_mean":out['g10_mean'],"delta":ci}, indent=2))
if __name__=='__main__': raise SystemExit(main())
