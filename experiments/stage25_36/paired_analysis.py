#!/usr/bin/env python3
"""Paired analysis for future studies, and the corrected arithmetic for the Stage 25.33 pilot.

  python3 experiments/stage25_36/paired_analysis.py        # prints the pilot correction

paired() refuses data whose arms were not measured on the same tasks. It counts lineages, not episodes.
"""
from __future__ import annotations

import json
import math
import random
import statistics as st
from pathlib import Path
from typing import Any, Dict, List

PILOT = Path(__file__).resolve().parents[1] / "stage25_33/dev_pilot_results.json"


def paired(rows: List[Dict[str, Any]], a: str, b: str, *, resamples: int = 10000, seed: int = 0) -> Dict[str, Any]:
    """Mean of b minus a. Each row: lineage, arm, task, eval_seed, compute, score. One lineage pair is one observation."""
    cells: Dict[str, Dict[str, Dict[tuple, float]]] = {}
    compute: Dict[str, Dict[str, float]] = {}
    for r in rows:
        if r["score"] is None or not math.isfinite(r["score"]):
            raise ValueError("missing score: record failures as zero credit, never leave them out")
        arm = cells.setdefault(r["lineage"], {}).setdefault(r["arm"], {})
        key = (r["task"], r["eval_seed"])
        if key in arm:
            raise ValueError("the same evaluation appears twice")
        arm[key] = r["score"]
        c = compute.setdefault(r["lineage"], {})
        c[r["arm"]] = c.get(r["arm"], 0) + r["compute"]
    diffs = []
    for lineage in sorted(cells):
        arms = cells[lineage]
        if not {a, b} <= set(arms):
            raise ValueError(f"lineage {lineage} lacks an arm")
        if set(arms[a]) != set(arms[b]):
            raise ValueError(f"lineage {lineage}: arms were not measured on identical tasks")
        if compute[lineage][a] != compute[lineage][b]:
            raise ValueError(f"lineage {lineage}: unequal compute")
        diffs.append(st.fmean(arms[b][k] - arms[a][k] for k in arms[a]))
    if len(diffs) < 2:
        raise ValueError("needs at least two independent lineage pairs")
    rng = random.Random(seed)
    boot = sorted(st.fmean(rng.choices(diffs, k=len(diffs))) for _ in range(resamples))
    return {"n_lineage_pairs": len(diffs), "mean": st.fmean(diffs), "sample_sd": st.stdev(diffs),
            "standard_error": st.stdev(diffs) / math.sqrt(len(diffs)),
            "bootstrap_ci95": [boot[int(0.025 * resamples)], boot[int(0.975 * resamples) - 1]]}


def pilot() -> Dict[str, Any]:
    d = json.loads(PILOT.read_text())
    out = {}
    for name, field in (("confirm", "confirm_mean"), ("holdout", "hold_mean")):
        x = [t["guided"][field] - t["random"][field] for t in d["trials"]]
        out[name] = {"n": len(x), "mean_guided_minus_random": st.fmean(x), "sd_dividing_by_n": st.pstdev(x),
                     "sample_sd_dividing_by_n_minus_1": st.stdev(x), "arms_used_identical_tasks": name == "holdout"}
    return out


if __name__ == "__main__":
    print(json.dumps(pilot(), indent=1))
