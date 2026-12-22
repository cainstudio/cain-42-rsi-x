"""Synthetic rows in the campaign's format, to compare verdict programs. No experimental content. usage: synthetic_rows.py OUT.jsonl CASE_SEED"""
import json, random, sys; from pathlib import Path
C = json.loads((Path(__file__).resolve().parents[1] / "prereg.json").read_text()); r = random.Random(int(sys.argv[2])); arms = sorted({q[x] for q in C["contrasts"] for x in "ab"})
lift = r.choice((.004, .008, .015)); eff = {a: r.gauss(.1, .004) for a in arms}; eff["A"] = .09; eff["AA"] = .09 + r.choice((0, 0, .01))
for i in range(1, 9): eff["C" if i == 8 else f"S{i}"] = .09 + lift * min(i, r.choice((5, 8, 8, 8)))
for a, k in (("T0", 1), ("TM", 2), ("TS", 3), ("N0", 4), ("N4", 5), ("N8", 6)): eff[a] = .09 + lift * k * r.choice((1, 1, 1, .5))
sr, sf, se = r.choice((.001, .003, .006)), r.choice((.002, .006)), .02; ra = {(a, k): r.gauss(0, sr) for a in arms for k in range(C["replicates"])}
with open(sys.argv[1], "x") as f:
    for s in C["strata"]:
        for i in range(C["families_per_stratum"]):
            n = f"{s}-{i}"; b = r.gauss(0, .02); f.write(json.dumps({"family": {"name": n, "cls": (1 if i % 2 else 2) if s == "T5_far" else 0}, "stratum": s}) + "\n")
            for a in arms:
                fa = r.gauss(0, sf)
                for k in ([None] if a in C["shared_arms"] else range(C["mechanism_replicates"] if a[2:] in C["mechanisms"] else C["replicates"])):
                    for j in range(C["lineages_per_cell"]): f.write(json.dumps([a, k, n, j, round(b + eff[a] + fa + ra[a, k or 0] + r.gauss(0, se), 10), 3296, 1000, 1, 2, [], "0"]) + "\n")
