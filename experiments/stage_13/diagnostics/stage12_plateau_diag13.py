#!/usr/bin/env python3
"""Stage 13 step 2 (EXPLORATORY, not preregistered): why most Stage 12 Phase A lineages did not repeat
improvement cycles. Reads only Stage 12 lineage checkpoints and RESULTS.json (no test salts are generated).

  python3 -I stage12_plateau_diag13.py STAGE12_RUN_DIR OUT.json
"""
import json
import statistics as st
import sys
from collections import Counter
from pathlib import Path

RUN = Path(sys.argv[1])
L = RUN / "lineages"
out = {"exploratory": True, "source": str(RUN.name)}


def load(phase, arm, rep):
    d = L / phase / arm / f"rep{rep}"
    gs = sorted(d.glob("G*.json"), key=lambda p: int(p.stem[1:]))
    return [json.loads(p.read_text()) for p in gs]


def lineage_summary(phase, arm, rep):
    gens = load(phase, arm, rep)
    rows = []
    for c in gens:
        r = c["record"]
        gates = r.get("gates", [])
        best = max(gates, key=lambda g: g["lower_bound"]) if gates else None
        rows.append({"g": r["generation"], "retained": r["retained"], "weakness": r["weakness"]["key"] if r.get("weakness") else None,
                     "mode": r["weakness"]["failure_mode"] if r.get("weakness") else None,
                     "best_lb": best["lower_bound"] if best else None, "best_val_diff": best.get("val_mean_task_diff", best.get("mean_task_diff", best.get("mean_paired_diff"))) if best else None,
                     "best_dev_gain": best.get("dev_gain") if best else None, "clone_rate": (r.get("process_diag") or {}).get("clone_rejection_rate"),
                     "overfit_gap": (r.get("process_diag") or {}).get("dev_val_overfit_gap"),
                     "structural": (r.get("cycle") or {}).get("structural"), "new_weakness": (r.get("cycle") or {}).get("new_weakness")})
    return rows


R = 12
res = {}
for phase, arms in (("phase_a", ["S12", "S12_FROZEN", "S12_NOLIB", "S11_ORIG", "RAND12"]),
                    ("phase_b", ["B_FULL", "B_META_ONLY", "B_LIB_ONLY", "B_NONE_ADAPT", "B_NONE_FROZEN", "B_PLACEBO"])):
    for arm in arms:
        lins = [lineage_summary(phase, arm, r) for r in range(R)]
        cyc = [sum(x["retained"] for x in l) for l in lins]
        gens = [x for l in lins for x in l]
        rej = [x for x in gens if not x["retained"] and x["best_lb"] is not None]
        ret = [x for x in gens if x["retained"]]
        keys_per_lin = [len({x["weakness"] for x in l}) for l in lins]
        repeat_key = sum(1 for l in lins for a, b in zip(l, l[1:]) if a["weakness"] == b["weakness"]) / max(1, sum(len(l) - 1 for l in lins))
        first_half = sum(x["retained"] for l in lins for x in l[: len(l) // 2])
        second_half = sum(x["retained"] for l in lins for x in l[len(l) // 2:])
        res[f"{phase}:{arm}"] = {
            "cycle_distribution": dict(sorted(Counter(min(c, 3) for c in cyc).items())),
            "mean_cycles": st.mean(cyc),
            "retains_first_half_vs_second_half": [first_half, second_half],
            "rejected_generations": len(rej),
            "rejected_with_positive_val_diff": sum(1 for x in rej if (x["best_val_diff"] or 0) > 0),
            "rejected_near_miss_lb_gt_-0.01": sum(1 for x in rej if x["best_lb"] > -0.01),
            "median_best_val_diff_rejected": st.median([x["best_val_diff"] for x in rej if x["best_val_diff"] is not None]) if any(x["best_val_diff"] is not None for x in rej) else None,
            "median_val_diff_retained": st.median([x["best_val_diff"] for x in ret if x["best_val_diff"] is not None]) if any(x["best_val_diff"] is not None for x in ret) else None,
            "median_dev_gain_rejected": st.median([x["best_dev_gain"] for x in rej if x["best_dev_gain"] is not None]) if any(x["best_dev_gain"] is not None for x in rej) else None,
            "mean_clone_rate": st.mean([x["clone_rate"] for x in gens if x["clone_rate"] is not None]) if any(x["clone_rate"] is not None for x in gens) else None,
            "distinct_diagnosed_weaknesses_per_lineage": st.mean(keys_per_lin),
            "consecutive_same_weakness_rate": repeat_key,
            "mode_counts": dict(Counter(x["mode"] for x in gens)),
            "retained_structural": sum(1 for x in ret if x["structural"]), "retained_new_weakness": sum(1 for x in ret if x["new_weakness"]),
            "retained_total": len(ret),
        }
out["by_arm"] = res
# gate power: SD of the task-level val difference implied by the recorded lower bounds is not stored; use the H11 positive control
R12 = json.loads((RUN / "RESULTS.json").read_text())
out["gate_calibration_stage12"] = {k: v for k, v in R12.get("gate_calibration", R12.get("h11", {})).items() if not isinstance(v, list)} if isinstance(R12.get("gate_calibration", R12.get("h11", {})), dict) else None
Path(sys.argv[2]).write_text(json.dumps(out, indent=1) + "\n")
for k, v in res.items():
    print(f"{k:22s} cycles {v['cycle_distribution']} mean {v['mean_cycles']:.2f} | halves {v['retains_first_half_vs_second_half']} | rej {v['rejected_generations']} (+val {v['rejected_with_positive_val_diff']}, near-miss {v['rejected_near_miss_lb_gt_-0.01']}) "
          f"| med val diff rej {v['median_best_val_diff_rejected']} ret {v['median_val_diff_retained']} | clones {v['mean_clone_rate']} | weak/lin {v['distinct_diagnosed_weaknesses_per_lineage']:.1f} rep {v['consecutive_same_weakness_rate']:.2f} | struct {v['retained_structural']}/{v['retained_total']} newwk {v['retained_new_weakness']}")
