"""Meta-evaluation noise in the RSI-X harness (b731b1, development measurement; harness code unmodified).
For policies of G0, G5, G7, G9: discovery yield ('improvement' from evaluate_policy, the harness's own second-order
metric) on N fresh meta-episodes (salts never used by the harness), paired by salt. Then: how often does the
harness's own adoption rule (best of 8 on 3 dev episodes, adopt iff > parent on 3 hold episodes) pick a policy whose
true yield is higher? Estimated by resampling the measured per-episode values."""
import json, random, statistics, sys, time
sys.path.insert(0, ".")
from improver.evaluation_engine.evaluator import evaluate_policy
N = int(sys.argv[1]); DISC = [7, 8]
pols = {g: json.load(open(f"{g}.json"))["policy"] for g in ("G0", "G5", "G7", "G9")}
t0 = time.time(); Y = {g: [] for g in pols}
for e in range(N):
    salt = f"B731B1-METANOISE-{e}"
    for g, p in pols.items():
        Y[g].append(evaluate_policy(p, salt, dev_per_domain=3, seeds=DISC)["improvement"])
out = {"N": N, "secs": round(time.time() - t0, 1), "per_episode": Y, "policies": {g: p.get("id") for g, p in pols.items()}}
def ci(d):
    m = statistics.fmean(d); se = statistics.stdev(d) / len(d) ** 0.5; return [round(m, 5), round(m - 1.96 * se, 5), round(m + 1.96 * se, 5), round(statistics.stdev(d), 5)]
out["mean_sd"] = {g: [round(statistics.fmean(v), 5), round(statistics.stdev(v), 5)] for g, v in Y.items()}
out["paired_vs_G0"] = {g: ci([a - b for a, b in zip(Y[g], Y["G0"])]) for g in Y if g != "G0"}
# 3-episode comparison reliability: P(mean of 3 paired diffs > 0) by resampling episodes
rng = random.Random("b731b1-metanoise")
out["p_3ep_says_better_than_G0"] = {g: round(sum(statistics.fmean(rng.choices([a - b for a, b in zip(Y[g], Y["G0"])], k=3)) > 0 for _ in range(20000)) / 20000, 4) for g in Y if g != "G0"}
json.dump(out, open(f"metanoise_N{N}.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("N", "secs", "mean_sd", "paired_vs_G0", "p_3ep_says_better_than_G0")}, indent=1))
