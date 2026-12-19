#!/usr/bin/env python3
"""SO2: does RSI-X's self-modification produce an improver policy that discovers mechanisms which VALIDATE better,
at equal discovery compute?  (Confirmatory second-order test; session b731b1; see PREREGISTRATION.md.)

Uses the harness code in this repository UNMODIFIED (improver/, imported from the repository root).
Per episode i (salt = f"SO2|{beacon}|{i}"), for each arm, run the harness's evaluate_policy (dev_per_domain=3,
seeds [7, 8]); take the mechanism it returns; measure it and the harness baseline mechanism on INDEPENDENT held-out
tasks (make_task_suite(salt, "so2hold", 4, 16)) with seeds 101-105, never used by evaluate_policy.
  validated_yield = quality(returned mechanism) - quality(baseline mechanism)          (primary metric)
  in_sample_yield = the harness's own 'improvement' (best dev score - incumbent dev score, same data as selection)
Arms:
  G0          frozen G0 policy (generations/G0/config.json)                         discovery budget 24
  G5          policy inherited by G5 (pol_3f247f3d, adopted at G4 by self-modification)   24
  G9          policy inherited by G10 (pol_704f87a5, adopted at G9)                       24
  RANDOM_EDIT a fresh random self-modification of G0 per episode (harness propose_policy_mutation, rng seeded by the
              episode salt), discovery and eval budgets reset to G0's (equal compute)    24
  G0_2X       G0 policy with discovery_budget 48 (additional-compute control)            48
    python3 -I -B research/b731b1/so2/so2.py BEACON_HEX N OUT.json"""
import hashlib, json, os, random, statistics, sys, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, ROOT)
from improver.evaluation_engine.evaluator import evaluate_policy, evaluate_mechanism, make_task_suite
from improver.self_modification.self_modify import propose_policy_mutation

DISC, VSEEDS = [7, 8], [101, 102, 103, 104, 105]
BASE = {"id": "baseline", "strategy": "epsilon_greedy", "epsilon": 0.3, "ucb_c": 1.0, "prior": 0.5, "warmup": 1, "kind": "param"}
ARMS = ("G0", "G5", "G9", "RANDOM_EDIT", "G0_2X")


def pol(g):
    return json.load(open(os.path.join(ROOT, "generations", g, "config.json")))["policy"]


def episode(beacon, i, P):
    salt = f"SO2|{beacon}|{i}"
    hold = make_task_suite(salt, "so2hold", 4, budget=16)
    qb = evaluate_mechanism(BASE, hold, VSEEDS)["mean_quality"]
    rnd = propose_policy_mutation(P["G0"], random.Random(f"{salt}|rand"), n=1)[0]
    rnd["discovery_budget"] = P["G0"]["discovery_budget"]; rnd["eval_budget"] = P["G0"]["eval_budget"]
    arms = {"G0": P["G0"], "G5": P["G5"], "G9": P["G9"], "RANDOM_EDIT": rnd, "G0_2X": {**P["G0"], "id": "policy_g0_2x", "discovery_budget": 48}}
    row = {}
    for a in ARMS:
        r = evaluate_policy(arms[a], salt, dev_per_domain=3, seeds=DISC)
        row[a] = {"validated": evaluate_mechanism(r["best_mechanism"], hold, VSEEDS)["mean_quality"] - qb,
                  "in_sample": r["improvement"], "evals": r["evals"], "returned": r["best_mechanism"].get("id")}
    return row


if __name__ == "__main__":
    beacon, N, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    P = {g: pol(g) for g in ("G0", "G5", "G9")}
    assert P["G5"]["id"] == "pol_3f247f3d" and P["G9"]["id"] == "pol_704f87a5" and P["G0"]["id"] == "policy_g0"
    t0 = time.time(); rows = [episode(beacon, i, P) for i in range(N)]
    code = {p: hashlib.sha256(open(os.path.join(ROOT, p), "rb").read()).hexdigest() for p in
            ["improver/evaluation_engine/evaluator.py", "improver/self_modification/self_modify.py", "improver/candidate_generation/generator.py",
             "improver/invention_engine/invent.py", "improver/adaptive_selection/selector.py", "research/b731b1/so2/so2.py",
             "generations/G0/config.json", "generations/G5/config.json", "generations/G9/config.json"]}
    json.dump({"study": "SO2", "beacon": beacon, "N": N, "secs": round(time.time() - t0, 1), "code_sha256": code, "episodes": rows}, open(out, "w"))
    print("done", N, round(time.time() - t0, 1), "s")
