#!/usr/bin/env python3
"""Recompute SO2 power input from C4 raw validation-gain data (no conclusions imported)."""
from __future__ import annotations
import json, math, statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
C4 = ROOT / "experiments/c4_second_order_confirmatory/results.json"

def main() -> None:
    rows = json.loads(C4.read_text())["rows"]
    by = {}
    for label in ("selected_improver", "frozen_g0", "random_policy", "no_change"):
        by[label] = {r["episode"]: r["val_gain"] for r in rows if r["label"] == label}
    pairs = [
        ("selected-frozen", "selected_improver", "frozen_g0"),
        ("selected-random", "selected_improver", "random_policy"),
        ("selected-no_change", "selected_improver", "no_change"),
    ]
    stats = []
    for name, a, b in pairs:
        d = [by[a][i] - by[b][i] for i in sorted(by[a])]
        stats.append({"comparison": name, "n": len(d), "mean": statistics.mean(d), "sd": statistics.stdev(d)})
    sd = max(s["sd"] for s in stats)
    alpha = 0.05 / 3
    z_alpha = statistics.NormalDist().inv_cdf(1 - alpha / 2)
    z_power = statistics.NormalDist().inv_cdf(0.80)
    mde = 0.05
    n = math.ceil(((z_alpha + z_power) * sd / mde) ** 2)
    print(json.dumps({"c4_pairs": stats, "conservative_sd": sd, "alpha_holm_first": alpha,
                      "z_alpha": z_alpha, "z_power": z_power, "mde": mde, "n_required": n}, indent=2))

if __name__ == "__main__":
    main()
