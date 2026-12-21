#!/usr/bin/env python3
"""E0: diagnostic of the legacy RSI-X evaluator (improver/evaluation_engine/evaluator.py).
Claim tested: on the original domains (REPAIR/MATH/CAUSAL: 20-32 arms, budget 16), legacy
parameter mechanisms spend the whole budget in warm-up, so the strategy has no effect and the score
is a function of the mechanism *id* (which seeds the noise). Run: python3 -I E0_legacy_degeneracy.py OUT.json"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from improver.evaluation_engine.evaluator import evaluate_mechanism, make_task_suite, make_transfer_task_suite
base = {"strategy": "epsilon_greedy", "epsilon": 0.3, "ucb_c": 1.0, "prior": 0.5, "warmup": 1, "kind": "param"}
variants = [("epsilon_greedy", .3, 1, .5, 1), ("ucb", 0, 2.5, .2, 1), ("thompson", 0, 1, .8, 3), ("successive_halving", .9, .1, 0, 5)]
out = {}
for salt in ("E0-a", "E0-b", "E0-c"):
    T = make_task_suite(salt, "dev", 6, budget=16)
    ev = lambda m, tasks=T: evaluate_mechanism(m, tasks, [7, 8])["mean_quality"]
    same = [ev(dict(base, id="X", strategy=s, epsilon=e, ucb_c=c, prior=p, warmup=w)) for s, e, c, p, w in variants]
    ids = [ev(dict(base, id=f"id{k}")) for k in range(20)]
    TT = make_transfer_task_suite(salt, "dev", 6, budget=20)
    tr = [ev(dict(base, id="X", strategy=s), TT) for s in ("epsilon_greedy", "ucb", "thompson")]
    out[salt] = {"orig_domains_same_id_4_strategies": same, "all_identical": len(set(same)) == 1,
                 "same_mechanism_20_ids": {"min": min(ids), "max": max(ids), "range": max(ids) - min(ids)},
                 "arms": sorted({t.n for t in T}), "budget": 16,
                 "transfer_same_id_3_strategies": tr, "transfer_strategies_differ": len(set(tr)) > 1}
out["verdict"] = ("DEGENERATE_ON_ORIGINAL_DOMAINS" if all(v["all_identical"] for k, v in out.items() if k != "verdict") else "NOT_REPRODUCED")
Path(sys.argv[1]).write_text(json.dumps(out, indent=2) + "\n")
print(out["verdict"], {k: round(v["same_mechanism_20_ids"]["range"], 4) for k, v in out.items() if k != "verdict"})
