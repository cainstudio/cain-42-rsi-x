#!/usr/bin/env python3
"""Small preregistered pilot: improver-policy yield comparison (G0 vs G10 policy).

Primary endpoint: holdout mean normalized quality of the mechanism selected by each policy
after an equal-budget candidate search, averaged over episodes. This is a second-order-STYLE
proxy (policy yield), NOT proof of higher-order RSI.
"""
from __future__ import annotations
import json, hashlib, random, sys, os, platform, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from improver.evaluation_engine.evaluator import make_task_suite, solve_task  # noqa
from improver.candidate_generation.generator import generate_candidates  # noqa

def mean(xs): return sum(xs)/len(xs) if xs else 0.0
def sha256_bytes(b: bytes): return hashlib.sha256(b).hexdigest()
def paired_bootstrap_ci(deltas, n=5000, seed=999):
    rng=random.Random(seed); m=len(deltas); stats=[]
    for _ in range(n): stats.append(mean([deltas[rng.randrange(m)] for _ in range(m)]))
    stats.sort(); return {"mean":mean(deltas),"ci95_lo":stats[int(0.025*n)],"ci95_hi":stats[int(0.975*n)],"n":m,"bootstrap_n":n,"bootstrap_seed":seed}

def eval_mech(mech, tasks, seed):
    return mean([solve_task(t, mech, seed)["normalized"] for t in tasks])

def run_episode(policy, incumbent, dev_tasks, holdout_tasks, rng, discovery_budget, eval_seed):
    # generate candidates under policy
    cands = generate_candidates(incumbent, rng, discovery_budget, policy, adaptive=None)
    # include incumbent
    all_cands = [incumbent] + cands
    # evaluate on dev (selection split)
    scored = []
    for c in all_cands:
        dev_score = eval_mech(c, dev_tasks, eval_seed)
        scored.append((dev_score, c))
    scored.sort(key=lambda x: x[0], reverse=True)
    best_dev, best = scored[0]
    # holdout evaluation (untouched by selection)
    holdout_score = eval_mech(best, holdout_tasks, eval_seed + 100000)
    return {"selected_id": best.get("id"), "selected_origin": best.get("origin","incumbent"), "selected_dev": best_dev, "selected_holdout": holdout_score, "n_candidates": len(all_cands)}

def main():
    pre = {
        "title": "Pilot: improver-policy yield comparison (G0 vs G10 policy)",
        "date_utc": "2026-12-20",
        "type": "second_order_style_policy_yield_pilot",
        "primary_question": "Does G10 policy yield a better selected mechanism than G0 policy under equal candidate-search budget on fresh sealed holdout?",
        "primary_endpoint": "selected_mechanism_holdout_mean_normalized_quality",
        "not_a_claim_of": ["higher-order RSI proof","AGI","independent external replication","sustained compounding"],
        "policies": ["generations/G0/policy_after.json","generations/G10/policy_after.json"],
        "incumbent": "generations/G0/mechanism.json",
        "episodes": 8,
        "episode_seeds": [1001,1002,1003,1004,1005,1006,1007,1008],
        "discovery_budget": 12,
        "dev_suite": {"salt":"pilot_policy_dev_2026_12_20","split":"dev","per_domain":10,"budget":16},
        "holdout_suite": {"salt":"pilot_policy_holdout_2026_12_20","split":"holdout_sealed","per_domain":15,"budget":16},
        "analysis": {"bootstrap_ci95": "paired over episodes, 5000 resamples, seed 999"},
        "limitations": ["Small pilot (8 episodes), simplified (no invention engine/adaptive bandit state), synthetic family only.", "Not proof of higher-order RSI."]
    }
    Path(__file__).parent.joinpath("policy_yield_preregistration.json").write_text(json.dumps(pre, indent=2))
    policy_g0 = json.loads((ROOT/'generations/G0/policy_after.json').read_text())
    policy_g10 = json.loads((ROOT/'generations/G10/policy_after.json').read_text())
    incumbent = json.loads((ROOT/'generations/G0/mechanism.json').read_text())
    dev_tasks = make_task_suite(pre['dev_suite']['salt'], pre['dev_suite']['split'], pre['dev_suite']['per_domain'], pre['dev_suite']['budget'])
    holdout_tasks = make_task_suite(pre['holdout_suite']['salt'], pre['holdout_suite']['split'], pre['holdout_suite']['per_domain'], pre['holdout_suite']['budget'])

    rows=[]
    for ep_seed in pre['episode_seeds']:
        # same dev/holdout tasks, same episode seed base; policies get independent rngs but same seed for fairness
        r0 = run_episode(policy_g0, incumbent, dev_tasks, holdout_tasks, random.Random(ep_seed), pre['discovery_budget'], ep_seed)
        r10 = run_episode(policy_g10, incumbent, dev_tasks, holdout_tasks, random.Random(ep_seed+5000), pre['discovery_budget'], ep_seed)
        # note: candidate generation RNG differs by offset? that would be unfair. use same RNG seed for generation.
        # Fix: use same seed for generation stream
        pass
    # rerun properly with same generation seed
    rows=[]
    for ep_seed in pre['episode_seeds']:
        r0 = run_episode(policy_g0, incumbent, dev_tasks, holdout_tasks, random.Random(ep_seed), pre['discovery_budget'], ep_seed)
        r10 = run_episode(policy_g10, incumbent, dev_tasks, holdout_tasks, random.Random(ep_seed), pre['discovery_budget'], ep_seed)
        rows.append({"episode_seed": ep_seed, "g0": r0, "g10": r10, "delta_g10_minus_g0": r10['selected_holdout']-r0['selected_holdout']})

    deltas=[r['delta_g10_minus_g0'] for r in rows]
    ci=paired_bootstrap_ci(deltas)
    verdict = "INCONCLUSIVE"
    if ci['ci95_lo'] > 0: verdict = "SUPPORTED_FOR_PILOT_ONLY"
    elif ci['ci95_hi'] < 0: verdict = "NOT_SUPPORTED"
    out = {
        "preregistration": pre,
        "environment": {"python": sys.version, "platform": platform.platform(), "timestamp_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())},
        "episodes": rows,
        "g0_mean_holdout": mean([r['g0']['selected_holdout'] for r in rows]),
        "g10_mean_holdout": mean([r['g10']['selected_holdout'] for r in rows]),
        "comparison": ci,
        "decision": {"verdict": verdict, "interpretation": "Small second-order-style policy-yield pilot on synthetic family. NOT proof of higher-order RSI. NOT independent replication."}
    }
    Path(__file__).parent.joinpath("policy_yield_result.json").write_text(json.dumps(out, indent=2))
    print(json.dumps({"verdict": verdict, "g0_mean": out['g0_mean_holdout'], "g10_mean": out['g10_mean_holdout'], "delta": ci}, indent=2))

if __name__=='__main__':
    raise SystemExit(main())
