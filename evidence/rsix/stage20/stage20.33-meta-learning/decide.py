#!/usr/bin/env python3
"""The decision of the nine-strategy campaign, fixed before any of its data exist.   decide.py TEST.json   |   decide.py power

Two questions, asked in this order. The second is decided only if the first is answered with yes, so no correction is needed between them.
  H1  learned improvers ("full") find better solvers than the original, same compute, held-out families
  H2  learned improvers beat improvers found by blind policy search ("random"), same compute, held-out families     <- decides about learning
Each needs a 95% interval above 0 in BOTH views: over lineages (another learner run) and over task variants (other tasks).
"worthwhile" needs the lower limit of the lineage interval above SESOI. Everything else is secondary and corrected (Bonferroni), whatever it shows.
"""
import json, math, random, statistics as S, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze import GROUPS
from stats import difference, interval, interval_many, show

SESOI = .005          # a quarter of what doubling the compute gave on held-out families in campaign A (+0.0196)


def arms_of(rows, arm):
    return sorted((k for k in rows[0] if k.split(":")[0] == arm and ":" in k), key=lambda k: int(k.split(":")[1]))


def two_views(rows, arm, base):
    """Mean difference, once with lineages as units and once with task variants as units."""
    a, b = arms_of(rows, arm), arms_of(rows, base) or [base]; each = lambda k: S.fmean(r[k] for r in rows)
    lineages = difference([each(k) for k in a], [each(k) for k in b]) if len(b) > 1 else interval([each(k) - each(b[0]) for k in a])
    variants = interval([S.fmean(r[k] for k in a) - S.fmean(r[k] for k in b) for r in rows])
    low = [v["low"] for v in (lineages, variants)]; high = [v["high"] for v in (lineages, variants)]
    known = None not in low
    return {"lineages": lineages, "variants": variants, "better": known and min(low) > 0, "worse": known and max(high) < 0, "worthwhile": known and min(low) > 0 and lineages["low"] > SESOI}


def decide(rows, strategies):
    held = [r for r in rows if GROUPS["held-out families"](r)]; h1, h2 = two_views(held, "full", "original"), two_views(held, "full", "random")
    verdict = ("LEARNING BEATS BLIND SEARCH" + (", WORTHWHILE" if h2["worthwhile"] else ", SIZE NOT SHOWN TO BE WORTHWHILE") if h1["better"] and h2["better"] else
               "BETTER THAN THE ORIGINAL, NOT SHOWN BETTER THAN BLIND SEARCH" if h1["better"] else "NOT SHOWN")
    others = [s for s in strategies if s != "random"]; n = len(others) * len(GROUPS); secondary = {}
    for title, chosen in GROUPS.items():
        rs = [r for r in rows if chosen(r)]; each = lambda k: S.fmean(r[k] for r in rs); blind = [each(k) for k in arms_of(rows, "random")]
        secondary[title] = {**{f"{s} minus random": difference([each(k) for k in arms_of(rows, s)], blind, 1 - .05 / n) for s in others},
                            **{f"full minus {c}": interval([each(k) - each(c) for k in arms_of(rows, "full")]) for c in ("original x2 compute", "original x4 compute") if c in rows[0]}}
    return {"H1": h1, "H2": h2, "verdict": verdict, "sesoi": SESOI, "secondary_corrected_for": n, "secondary": secondary}


def power(effect, lineages=20, variants=180, policy_sd=.0035, task_sd=.035, seed=1, runs=400):
    """Share of simulated campaigns that find H2. Spread between lineages and between tasks as in campaign A; a third of the task spread hits both arms differently."""
    r = random.Random(seed); found = 0
    for _ in range(runs):
        a, b = [r.gauss(effect, policy_sd) for _ in range(lineages)], [r.gauss(0, policy_sd) for _ in range(lineages)]
        shared, noise = [r.gauss(0, task_sd / 3) for _ in range(variants)], task_sd / math.sqrt(lineages)
        by_task = interval([S.fmean(a) - S.fmean(b) + s + r.gauss(0, noise) - r.gauss(0, noise) for s in shared])
        shift = S.fmean(shared) + r.gauss(0, noise / math.sqrt(variants)); own = [task_sd / math.sqrt(variants)] * 2
        by_lineage = difference([x + shift + r.gauss(0, own[0]) for x in a], [x + r.gauss(0, own[1]) for x in b])
        found += by_task["low"] > 0 and by_lineage["low"] > 0
    return found / runs


if __name__ == "__main__":
    if sys.argv[1] == "power":
        for n in (10, 20, 30):
            print(n, "lineages:", {e: power(e, n) for e in (0, .0025, .005, .0075)})
    else:
        rows = json.loads(Path(sys.argv[1]).read_text())["rows"]; d = decide(rows, list(dict.fromkeys(k.split(":")[0] for k in rows[0] if ":" in k and k.split(":")[0] not in ("scrambled",) and not k.startswith("after "))))
        print(json.dumps(d, indent=1))
