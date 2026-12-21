#!/usr/bin/env python3
"""Stage 14 diagnostic D14-A (EXPLORATORY): plateau analysis from the published Stage 13 records only (no compute).
Usage: python3 -I plateau14_records.py EVIDENCE_RUN_DIR OUT_JSON"""
import json
import sys
from collections import defaultdict
from pathlib import Path

RUN = Path(sys.argv[1]); OUT = Path(sys.argv[2])
P = json.loads((RUN / "prereg_frozen.json").read_text()); RES = json.loads((RUN / "RESULTS.json").read_text())
PB = P["phase_b"]; G = PB["G"]; NR = P["replicates"]
cyc = RES["cycles_phase_b"]          # per "arm|rep": per-generation successful-cycle classification
out = {"source": str(RUN), "exploratory": True}


def recs(arm, r):
    d = RUN / "lineages" / "phase_b" / arm / f"rep{r}"
    return [json.loads((d / f"G{g}.json").read_text())["record"] for g in range(G)]


ALL = {(a, r): recs(a, r) for a in PB["arms"] for r in range(NR)}

# 1. Retain probability by generation, and conditional on retains so far (exhaustion signature)
by_g = defaultdict(lambda: [0, 0]); by_prior = defaultdict(lambda: [0, 0]); by_arm_prior = defaultdict(lambda: [0, 0])
first_retain_gen = defaultdict(list)
for (a, r), rs in ALL.items():
    k = 0
    for g, rec in enumerate(rs):
        by_g[g][0] += rec["retained"]; by_g[g][1] += 1
        key = min(k, 2)
        by_prior[key][0] += rec["retained"]; by_prior[key][1] += 1
        by_arm_prior[f"{a}|{key}"][0] += rec["retained"]; by_arm_prior[f"{a}|{key}"][1] += 1
        if rec["retained"]:
            if k == 0:
                first_retain_gen[a].append(g)
            k += 1
out["retain_rate_by_generation"] = {g: round(v[0] / v[1], 4) for g, v in sorted(by_g.items())}
out["retain_rate_by_prior_retains"] = {f"{k}{'+' if k == 2 else ''}": {"rate": round(v[0] / v[1], 4), "n_gens": v[1]} for k, v in sorted(by_prior.items())}
out["retain_rate_by_arm_and_prior_retains"] = {k: {"rate": round(v[0] / v[1], 4), "n_gens": v[1]} for k, v in sorted(by_arm_prior.items())}
out["first_retain_generation_mean_by_arm"] = {a: round(sum(v) / len(v), 3) for a, v in first_retain_gen.items()}

# 2. Gate: margins of best finalist in rejected generations; retained effect sizes
rej_best, ret_eff, near = [], [], 0
for rs in ALL.values():
    for rec in rs:
        best = max(rec["gates"], key=lambda x: x["lower_bound"])
        if rec["retained"]:
            ret_eff.append(next(x["val_mean_task_diff"] for x in rec["gates"] if x["retained"]))
        else:
            rej_best.append((best["val_mean_task_diff"], best["lower_bound"]))
            near += best["lower_bound"] > -0.01


def q(xs, p):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(p * len(xs)))]


out["gate"] = {
    "n_generations": sum(len(v) for v in ALL.values()),
    "n_retained": len(ret_eff), "n_rejected": len(rej_best),
    "retained_val_effect_median": q(ret_eff, 0.5), "retained_val_effect_p10_p90": [q(ret_eff, 0.1), q(ret_eff, 0.9)],
    "rejected_best_val_effect_median": q([x[0] for x in rej_best], 0.5),
    "rejected_with_positive_val_effect": sum(1 for x in rej_best if x[0] > 0),
    "rejected_near_miss_lb_gt_-0.01": near,
}

# 3. Clone rejection (pre-evaluation, costs no oracle runs) by arm and generation
cl = defaultdict(list); clg = defaultdict(list)
for (a, r), rs in ALL.items():
    for g, rec in enumerate(rs):
        cl[a].append(rec["process_diag"]["clone_rejection_rate"]); clg[g].append(rec["process_diag"]["clone_rejection_rate"])
out["clone_rejection_rate_mean_by_arm"] = {a: round(sum(v) / len(v), 4) for a, v in cl.items()}
out["clone_rejection_rate_mean_by_generation"] = {g: round(sum(v) / len(v), 4) for g, v in sorted(clg.items())}
out["compute_accounting_note"] = ("compute_runs per generation is fixed at 1648 = (1+24)*24 screen + (1+6)*64 refine + (1+2)*200 val. "
                                  "Clone rejection happens before evaluation on synthetic probes (core12.behavior_sig), so rejected clones consume no oracle runs.")
out["compute_runs_per_generation_observed"] = sorted({rec["compute_runs"] for rs in ALL.values() for rec in rs})

# 4. Weakness targeting: does the same weakness key repeat after a success?
rep_after = [0, 0]
for rs in ALL.values():
    done = set()
    for rec in rs:
        if done:
            rep_after[1] += 1; rep_after[0] += rec["weakness"]["key"] in done
        if rec["retained"]:
            done.add(rec["weakness"]["key"])
out["weakness_key_already_improved_after_first_success"] = {"gens": rep_after[1], "targeting_already_improved_key": rep_after[0]}

# 5. Library: size and use per arm
lib = defaultdict(list)
for (a, r), rs in ALL.items():
    lib[a].append(rs[-1]["library_size"])
out["final_library_size_mean_by_arm"] = {a: round(sum(v) / len(v), 2) for a, v in lib.items()}

# 6. Gate calibration raw (G1)
gc = RES["gate_calibration_raw"]
byp = defaultdict(lambda: [0, 0, 0, 0])
for x in gc["null"]:
    b = byp[x["prog"]]; b[0] += 1; b[1] += x["clustered_bonf_retain"]; b[2] += x["clustered_single_retain"]
    b[3] += (x["lb1"] > 0) and (x["lb2"] > 0)
out["G1_null_by_program"] = {p: {"n": v[0], "either_finalist_retained": v[1], "finalist1_retained": v[2], "both": v[3]} for p, v in byp.items()}
lb_null = sorted(max(x["lb1"], x["lb2"]) for x in gc["null"])
out["G1_null_max_lb_quantiles"] = {"p50": q(lb_null, 0.5), "p90": q(lb_null, 0.9), "p95": q(lb_null, 0.95), "p99": q(lb_null, 0.99)}
out["G1_positive_md_lb"] = {"md_median": q([x["mean_diff"] for x in gc["positive"]], 0.5), "lb_median": q([x["lb"] for x in gc["positive"]], 0.5)}

# 7. Successful cycles by arm and inherited-primitive use
F1 = RES["F1_functional_inheritance"]
out["F1_summary"] = {k: F1[k] for k in F1 if not isinstance(F1[k], (list, dict)) or k == "thresholds"}
out["F1_reference_detail_keys"] = [k for k in F1 if isinstance(F1[k], (list, dict)) and k != "thresholds"]
OUT.write_text(json.dumps(out, indent=1, sort_keys=True, default=str) + "\n")
print(json.dumps(out, indent=1, default=str)[:6000])
