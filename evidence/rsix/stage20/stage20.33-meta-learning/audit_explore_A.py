#!/usr/bin/env python3
"""Audit of the first campaign (explore-A, exploratory): learn all five lineages again, and recompute every number from the raw rows.

    python3 -B audit_explore_A.py        writes audit-explore-A.json
"""
import json, random, statistics as S, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(HERE.parents[3]))
from analyze import GROUPS
from campaign import P, lineage
from stats import interval, interval_many


def crossed(rs, arms, base, draws=4000):
    """Interval that lets both the lineages and the task variants vary (bootstrap over both at once)."""
    r = random.Random(1); d = [[x[a] - x[base] for a in arms] for x in rs]; out = []
    for _ in range(draws):
        columns = r.choices(range(len(arms)), k=len(arms)); out.append(S.fmean(S.fmean(row[c] for c in columns) for row in r.choices(d, k=len(d))))
    out.sort(); return [round(out[int(draws * .025)], 6), round(out[int(draws * .975) - 1], 6)]


def main():
    stored = json.loads((HERE / "explore-A.json").read_text())["rows"]; rows = json.loads((HERE / "explore-A-test.json").read_text())["rows"]
    with ProcessPoolExecutor(5) as pool:
        again = list(pool.map(lineage, [("scoutA", i, "learn", 8, None) for i in range(5)]))
    same = [json.loads(json.dumps([s["policy"], s["adopted"], s["exam"]])) == [t["policy"], t["adopted"], t["exam"]] for a, b in zip(again, stored) for s, t in zip(a["steps"], b["steps"])]
    out = {"learned_again": {"generations_equal": sum(same), "generations": len(same)}, "independence": "each lineage has its own random stream and its own task variants; no lineage reads another; all start from the same original policy and use the same program",
           "lineages": [{"lineage": x["lineage"], "searches": x["searches"], "task_runs": x["searches"] * P.RUNS, "exams": sum(s["exam"] is not None for s in x["steps"]), "adopted": sum(s["adopted"] for s in x["steps"]),
                         "exam_differences": [s["exam"] and round(s["exam"]["mean_diff"], 5) for s in x["steps"]], "learned_policy": x["policy"]["id"], "parent_sha256": x["policy"]["parent_sha256"]} for x in stored], "groups": {}}
    arms = [f"learn:{i}" for i in range(5)]; controls = ["original", "stage20.33 adaptive", "stage20.33 frozen", "random search", "original x2 compute", "original x4 compute"]
    for title, chosen in GROUPS.items():
        rs = [r for r in rows if chosen(r)]; g = out["groups"][title] = {"variants": len(rs), "original": round(S.fmean(r["original"] for r in rs), 4)}
        for c in controls:
            x = [S.fmean(r[a] - r[c] for r in rs) for a in arms]
            g[f"learned minus {c}"] = {**interval(x), "corrected_for_18_comparisons": [interval_many(x, 18)[k] for k in ("low", "high")], "lineages_and_variants_vary": crossed(rs, arms, c), "lineages_better": sum(v > 0 for v in x)}
        x = [S.fmean(r[a] - r[f"scrambled:{a[-1]}"] for r in rs) for a in arms]; g["learned minus scrambled"] = {**interval(x), "lineages_better": sum(v > 0 for v in x)}
        g["each_lineage_minus_original"] = {a: interval([r[a] - r["original"] for r in rs]) for a in arms}
        g["leaving_one_lineage_out"] = [round(S.fmean(S.fmean(r[a] - r["original"] for r in rs) for a in arms if a != skip), 6) for skip in arms]
        g["by_family"] = {f: round(S.fmean(r[a] - r["original"] for r in rs if r["family"] == f for a in arms), 6) for f in sorted({r["family"] for r in rs})}
        g["share_of_the_gap_to_the_optimum_closed"] = round(S.fmean(S.fmean(r[a] for a in arms) - r["original"] for r in rs) / S.fmean(1 - r["original"] for r in rs), 3)
    (HERE / "audit-explore-A.json").write_text(json.dumps(out, indent=1) + "\n")
    print(out["learned_again"])
    for t, g in out["groups"].items():
        print("==", t, "gap closed", g["share_of_the_gap_to_the_optimum_closed"], "by family", g["by_family"], "leave one out", g["leaving_one_lineage_out"])
        for k, v in g.items():
            if k.startswith("learned minus"):
                print(f"  {k:36} {v['mean']:+.4f} [{v['low']:+.4f}, {v['high']:+.4f}] both vary {v.get('lineages_and_variants_vary')} corrected {v.get('corrected_for_18_comparisons')} {v['lineages_better']}/5")
        print("  each", {a: (i["mean"], i["low"], i["high"]) for a, i in g["each_lineage_minus_original"].items()})


if __name__ == "__main__":
    main()
