#!/usr/bin/env python3
"""Would an exam in two steps find more real improvements than today's, for the same compute and the same error rate? A calculation, not an experiment.

It draws candidates whose true value is known and lets three exam designs judge them. Two things come from stored results: the noise of one search
pair (recorded governed run) and how much candidates differ in true value (108 exams of explore-recursion.json, noise subtracted).
Assumed: normal noise, normal true values. It changes no rule: today's exam `paired_gate.v4` stays in force.

    python3 -B exam_design.py        (writes exam_design.json, some seconds)
"""
import gzip, json, math, random, statistics as S
from pathlib import Path
HERE = Path(__file__).resolve().parent
N, TRIES, ALPHA, PROPOSING = S.NormalDist(), 40000, .05, 1944      # a generation: 1944 searches to propose, then one exam; a pair is 2 searches


def stored():
    bodies = [json.loads(r["receipt_json"]) for r in json.loads(gzip.decompress((HERE / "meta-run-ledger.json.gz").read_bytes()))["receipts"]]; sds = []
    for g in sorted({b["generation"] for b in bodies}):
        a, b = ({r["uid"]: r["quality"] for r in x["result"]["rows"]} for x in bodies if x["generation"] == g); sds.append(S.stdev(a[u] - b[u] for u in a))
    exams = [s["exam_difference"] for r in json.loads((HERE / "explore-recursion.json").read_text())["rows"] for s in r["steps"] if s["exam_difference"] is not None]
    sd = math.sqrt(S.fmean(x * x for x in sds)); return sd, S.fmean(exams), math.sqrt(max(S.variance(exams) - sd * sd / 180, 1e-8)), len(exams)


def one(n):
    """Fixed size, judged once."""
    def exam(true, z, sd, r): return r.gauss(true, sd / math.sqrt(n)) - z * sd / math.sqrt(n) > 0, n
    return exam


def two(first, total, go):
    """A first look can only end the exam, never pass it. So the final test on all searches keeps its error rate whatever `go` is."""
    def exam(true, z, sd, r):
        a = r.gauss(true, sd / math.sqrt(first))
        if a < go * sd / math.sqrt(first): return False, first
        rest = total - first; m = (a * first + r.gauss(true, sd / math.sqrt(rest)) * rest) / total; return m - z * sd / math.sqrt(total) > 0, total
    return exam


def judge(exam, truth, sd, seed, attempt=1):
    r = random.Random(seed); z = N.inv_cdf(1 - ALPHA / (attempt * (attempt + 1))); passed = used = gain = bad = 0
    for _ in range(TRIES):
        t = truth(r); ok, n = exam(t, z, sd, r); passed += ok; used += n; gain += t * ok; bad += ok and t <= 0
    return {"adopted": passed / TRIES, "pairs": used / TRIES, "gain_per_exam": gain / TRIES, "adopted_without_real_gain": bad / max(passed, 1)}


if __name__ == "__main__":
    sd, mean, spread, n = stored(); designs = {"today: 180": one(180), "one step of 90": one(90), "one step of 720": one(720), "two steps: 90, then up to 360": two(90, 360, 0.5), "two steps: 180, then up to 540": two(180, 540, 0.5)}
    typical = lambda r: r.gauss(mean, spread); size = {k: round(judge(e, typical, sd, 1)["pairs"]) for k, e in designs.items()}
    for k in [k for k in designs if k.startswith("two")]: designs[f"one step of {size[k]}, same compute as '{k}'"] = one(size[k])
    out = {"from_stored_results": {"sd_of_one_pair": round(sd, 5), "exams": n, "average_true_value": round(mean, 5), "spread_of_true_values": round(spread, 5)}, "tries": TRIES, "designs": {}}
    for k, e in designs.items():
        row = {"no_gain": judge(e, lambda r: 0.0, sd, 2), **{f"gain_{g}": judge(e, lambda r, g=g: g, sd, 3) for g in (.003, .005, .0075)}, "typical_candidates": judge(e, typical, sd, 4), "typical_candidates_third_attempt": judge(e, typical, sd, 5, 3)}
        t = row["typical_candidates"]; t["gain_per_1000_searches"] = 1000 * t["gain_per_exam"] / (PROPOSING + 2 * t["pairs"]); out["designs"][k] = {a: {b: round(c, 5) for b, c in v.items()} for a, v in row.items()}
        print(f"{k:62} false alarm {row['no_gain']['adopted']:.3f} | finds .003 {row['gain_0.003']['adopted']:.2f}  .005 {row['gain_0.005']['adopted']:.2f}  .0075 {row['gain_0.0075']['adopted']:.2f} | typical: pairs {t['pairs']:.0f}  gain per exam {t['gain_per_exam']:.5f}  per 1000 searches of the whole generation {t['gain_per_1000_searches']:.5f}")
    print(out["from_stored_results"]); (HERE / "exam_design.json").write_text(json.dumps(out, indent=1) + "\n")
