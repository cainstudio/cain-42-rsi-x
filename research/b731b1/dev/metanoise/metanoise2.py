"""In-sample vs validated discovery yield in the RSI-X harness (b731b1; development measurement; harness code unmodified).
Per episode (fresh salt) and policy: run the harness's evaluate_policy (its second-order metric 'improvement' is
in-sample: best dev score - incumbent dev score on the SAME tasks and seed used for selection). Then measure the
mechanism it returned and the baseline incumbent on INDEPENDENT held-out tasks (split 'valhold', 4/domain) and seeds
101-105: validated yield = quality(best) - quality(baseline). Paired by episode across policies."""
import json, statistics, sys, time
sys.path.insert(0, ".")
from improver.evaluation_engine.evaluator import evaluate_policy, evaluate_mechanism, make_task_suite
N = int(sys.argv[1]); TAG = sys.argv[2] if len(sys.argv) > 2 else "B731B1-METANOISE2"
DISC = [7, 8]; VSEEDS = [101, 102, 103, 104, 105]
BASE = {"id": "baseline", "strategy": "epsilon_greedy", "epsilon": 0.3, "ucb_c": 1.0, "prior": 0.5, "warmup": 1, "kind": "param"}
pols = {g: json.load(open(f"{g}.json"))["policy"] for g in ("G0", "G5", "G9")}
t0 = time.time(); ins = {g: [] for g in pols}; val = {g: [] for g in pols}; adopted_nonbase = {g: 0 for g in pols}
for e in range(N):
    salt = f"{TAG}-{e}"
    hold = make_task_suite(salt, "valhold", 4, budget=16)
    qb = evaluate_mechanism(BASE, hold, VSEEDS)["mean_quality"]
    for g, p in pols.items():
        r = evaluate_policy(p, salt, dev_per_domain=3, seeds=DISC)
        ins[g].append(r["improvement"])
        if r["best_mechanism"].get("id") != "baseline": adopted_nonbase[g] += 1
        val[g].append(evaluate_mechanism(r["best_mechanism"], hold, VSEEDS)["mean_quality"] - qb)
def ci(d):
    m = statistics.fmean(d); se = statistics.stdev(d) / len(d) ** 0.5
    return {"mean": round(m, 5), "ci95": [round(m - 1.96 * se, 5), round(m + 1.96 * se, 5)], "sd": round(statistics.stdev(d), 5)}
out = {"N": N, "tag": TAG, "secs": round(time.time() - t0, 1),
       "in_sample_yield": {g: ci(v) for g, v in ins.items()}, "validated_yield": {g: ci(v) for g, v in val.items()},
       "in_sample_diff_vs_G0": {g: ci([a - b for a, b in zip(ins[g], ins["G0"])]) for g in pols if g != "G0"},
       "validated_diff_vs_G0": {g: ci([a - b for a, b in zip(val[g], val["G0"])]) for g in pols if g != "G0"},
       "corr_in_sample_vs_validated": {g: round(statistics.correlation(ins[g], val[g]), 3) for g in pols},
       "episodes_returning_nonbaseline": adopted_nonbase, "per_episode": {"in_sample": ins, "validated": val}}
json.dump(out, open(f"metanoise2_{TAG}_N{N}.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "per_episode"}, indent=1))
