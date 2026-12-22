"""CAIN-42 Stage 19 DEV-Only Exploratory Pilot & Independent Replicate-Count Power Study.

STRICT ISOLATION: Uses ONLY 'S19-DEV-PILOT-20261222' salt. Never touches confirmatory
or drand-derived held-out salts. Preserves all pilot raw outputs, compute costs, and
independent power justifications BEFORE freezing PREREGISTRATION.json.
"""
from __future__ import annotations

import json
import math
import sys
import time
import tracemalloc
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO_ROOT))

from experiments.stage_19.src.domains19 import evaluate_program, generate_family, make_suite
from experiments.stage_19.src.dsl19 import START_PROGRAM
from experiments.stage_19.src.improver19 import baseline_g0_genome, run_improver_lineage
from experiments.stage_19.src.meta_evolve19 import (
    evolve_replicate,
    make_scrambled_control,
    prepare_dev_meta_suites,
)
from experiments.stage_19.src.novelty19 import classify_genome_novelty, classify_program_novelty
from experiments.stage_19.src.rng19 import Stream64, hkey
from experiments.stage_19.src.stats19 import crossed_t

PILOT_SALT = "S19-DEV-PILOT-20261222"
N_GENS = 5
N_INNER_GENS = 4
GEN_BUDGET = 96
META_EVAL_CAP = 32  # 8 DEV families x 4 candidate-equivalents per meta-gen


def _evolve_one(args):
    rep, dev_packs = args
    t0 = time.perf_counter()
    ev = evolve_replicate(
        replicate=rep,
        dev_packs=dev_packs,
        n_generations=N_GENS,
        n_inner_gens=N_INNER_GENS,
        gen_budget=GEN_BUDGET,
        meta_eval_budget_families=META_EVAL_CAP,
        dev_salt=PILOT_SALT,
        meta_min_gain=0.002,
        meta_alpha=0.15,
    )
    ev["elapsed_s"] = round(time.perf_counter() - t0, 3)
    return ev


def _chi2_lower_quantile(q: float, k: int) -> float:
    """Lower q-quantile of chi-square(k) via bisection on regularized lower gamma."""
    def _gammap(a: float, x: float) -> float:
        h = x * 0.5
        t = (h ** a) * math.exp(-h) / math.gamma(a + 1.0)
        s = t
        n = 1
        while t > 1e-15 * s and n < 500:
            t *= h / (a + n)
            s += t
            n += 1
        return s

    lo, hi = 0.0, max(50.0, float(k) * 5.0)
    a = 0.5 * k
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if _gammap(a, mid) < q:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def _normal_bm(st: Stream64) -> float:
    u1 = max(1e-15, st.uniform())
    u2 = st.uniform()
    return math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)


def power_grid_from_pilot(
    mat: List[List[float]],
    sesoi: float,
    target_F: int = 24,
    alpha_holm: float = 0.05 / 3.0,
    n_sims: int = 1500,
) -> Dict[str, Any]:
    """Two independent replicate-count power calculations (point SD & upper-80% chi2 SD)."""
    R_p = len(mat)
    F_p = len(mat[0])
    row_m = [sum(row) / F_p for row in mat]
    col_m = [sum(mat[r][f] for r in range(R_p)) / R_p for f in range(F_p)]
    grand = sum(row_m) / R_p
    ms_r = F_p * sum((rm - grand) ** 2 for rm in row_m) / (R_p - 1)
    ms_f = R_p * sum((cm - grand) ** 2 for cm in col_m) / (F_p - 1)
    ms_e = sum((mat[r][f] - row_m[r] - col_m[f] + grand) ** 2 for r in range(R_p) for f in range(F_p)) / ((R_p - 1) * (F_p - 1))

    sd_r_pt = math.sqrt(max(1e-8, (ms_r - ms_e) / F_p))
    sd_f_pt = math.sqrt(max(1e-8, (ms_f - ms_e) / R_p))
    sd_e_pt = math.sqrt(max(1e-8, ms_e))

    # Conservative upper 80% confidence bound on replicate variance component
    k_r = R_p - 1
    ms_r_u80 = ms_r * k_r / _chi2_lower_quantile(0.20, k_r)
    sd_r_u80 = math.sqrt(max(1e-8, (ms_r_u80 - ms_e) / F_p))

    grid = []
    for R_cand in (8, 10, 12, 16, 20):
        for label, sr in (("point", sd_r_pt), ("upper80", sd_r_u80)):
            st = Stream64(hkey("S19-POWER", label, R_cand, target_F))
            hits = 0
            for _ in range(n_sims):
                a = [sr * _normal_bm(st) for _ in range(R_cand)]
                b = [sd_f_pt * _normal_bm(st) for _ in range(target_F)]
                sim_mat = [[sesoi + a[r] + b[f] + sd_e_pt * _normal_bm(st) for f in range(target_F)] for r in range(R_cand)]
                res = crossed_t(sim_mat)
                if res["p_null"] < alpha_holm and res["ci99"][0] > 0.0 and res["diff"] >= sesoi:
                    hits += 1
            grid.append({
                "R": R_cand,
                "F": target_F,
                "sd_mode": label,
                "sd_rep_used": round(sr, 6),
                "sesoi": sesoi,
                "alpha_holm": round(alpha_holm, 6),
                "sims": n_sims,
                "power": round(hits / n_sims, 4),
            })

    ok_u80 = [g["R"] for g in grid if g["sd_mode"] == "upper80" and g["power"] >= 0.80]
    ok_pt = [g["R"] for g in grid if g["sd_mode"] == "point" and g["power"] >= 0.80]
    return {
        "pilot_R": R_p,
        "pilot_F": F_p,
        "pilot_effect": round(grand, 6),
        "sd_rep_point": round(sd_r_pt, 6),
        "sd_rep_upper80": round(sd_r_u80, 6),
        "sd_fam_point": round(sd_f_pt, 6),
        "sd_cell_point": round(sd_e_pt, 6),
        "recommended_R_point": min(ok_pt) if ok_pt else 20,
        "recommended_R_upper80": min(ok_u80) if ok_u80 else 20,
        "grid": grid,
    }


def main() -> None:
    tracemalloc.start()
    t0 = time.perf_counter()

    # 1. Build 8 DEV training families (Domain 0 only)
    dev_fams = [generate_family(PILOT_SALT, "DEV", i) for i in range(8)]
    dev_packs = prepare_dev_meta_suites(dev_fams, screen_n=10, refine_n=10, val_n=12, truth_n=20)

    # 2. Evolve 4 independent pilot replicates G0 -> G5 cleanly (no /dev/shm SemLock dependency)
    R_pilot = 4
    ev_results = [_evolve_one((r, dev_packs)) for r in range(R_pilot)]

    # 3. Evaluate pilot arms on 8 separate DEV-PILOT-EVAL bandit families + 4 DEV-PILOT binpack families
    eval_fams = [generate_family(PILOT_SALT + "-EVAL", "T1_near", i) for i in range(8)]
    eval_packs = prepare_dev_meta_suites(eval_fams, screen_n=10, refine_n=10, val_n=12, truth_n=24)

    bp_fams = [generate_family(PILOT_SALT + "-EVAL", "T5_binpack", i) for i in range(4)]
    bp_packs = prepare_dev_meta_suites(bp_fams, screen_n=10, refine_n=10, val_n=12, truth_n=20)

    arms = ("G0", "AA_NULL", "G2", "G5", "SCRAMBLED_G5", "RANDOM_SEARCH")
    arm_costs = {a: {"evals": 0, "steps": 0, "wall_s": 0.0, "lineages": 0} for a in arms}
    gains_bandit = {a: [[0.0] * len(eval_packs) for _ in range(R_pilot)] for a in arms}
    gains_bp = {a: [[0.0] * len(bp_packs) for _ in range(R_pilot)] for a in arms}

    g0 = baseline_g0_genome()
    novel_count = 0
    total_g5_progs = 0

    for r in range(R_pilot):
        snaps = ev_results[r]["snapshots"]
        arm_genomes = {
            "G0": g0,
            "AA_NULL": g0,
            "G2": snaps[2],
            "G5": snaps[5],
            "SCRAMBLED_G5": make_scrambled_control(snaps[5], hkey(PILOT_SALT, "scr", r)),
            "RANDOM_SEARCH": g0,
        }
        for a in arms:
            gen_obj = arm_genomes[a]
            is_rand = (a == "RANDOM_SEARCH")
            t_a = time.perf_counter()
            for f_idx, pack in enumerate(eval_packs):
                s_key = hkey(PILOT_SALT, "pilot_eval_b", r, f_idx)
                res = run_improver_lineage(
                    gen_obj, pack["screen"], pack["refine"], pack["val"],
                    N_INNER_GENS, GEN_BUDGET, s_key, START_PROGRAM, random_only=is_rand
                )
                fm, _, _ = evaluate_program(res["final_program_obj"], pack["truth"])
                gains_bandit[a][r][f_idx] = fm - pack["s0_truth"]
                arm_costs[a]["evals"] += res["evals_used"]
                arm_costs[a]["steps"] += res["steps_used"]
                arm_costs[a]["lineages"] += 1
                if a == "G5":
                    total_g5_progs += 1
                    nov = classify_program_novelty(res["final_program_obj"])
                    if nov["is_genuine_invention"]:
                        novel_count += 1
            for f_idx, pack in enumerate(bp_packs):
                s_key = hkey(PILOT_SALT, "pilot_eval_bp", r, f_idx)
                res = run_improver_lineage(
                    gen_obj, pack["screen"], pack["refine"], pack["val"],
                    N_INNER_GENS, GEN_BUDGET, s_key, START_PROGRAM, random_only=is_rand
                )
                fm, _, _ = evaluate_program(res["final_program_obj"], pack["truth"])
                gains_bp[a][r][f_idx] = fm - pack["s0_truth"]
                arm_costs[a]["evals"] += res["evals_used"]
                arm_costs[a]["steps"] += res["steps_used"]
                arm_costs[a]["lineages"] += 1
            arm_costs[a]["wall_s"] = round(arm_costs[a]["wall_s"] + (time.perf_counter() - t_a), 3)

    # Check A/A exact zero
    aa_max_diff = max(
        abs(gains_bandit["AA_NULL"][r][f] - gains_bandit["G0"][r][f])
        for r in range(R_pilot) for f in range(len(eval_packs))
    )

    # Contrast matrices
    def sub_mat(a, b, store):
        return [[store[a][r][f] - store[b][r][f] for f in range(len(store[a][0]))] for r in range(R_pilot)]

    c_g5_g0 = crossed_t(sub_mat("G5", "G0", gains_bandit))
    c_g5_g2 = crossed_t(sub_mat("G5", "G2", gains_bandit))
    c_g5_scr = crossed_t(sub_mat("G5", "SCRAMBLED_G5", gains_bandit))
    c_g5_rnd = crossed_t(sub_mat("G5", "RANDOM_SEARCH", gains_bandit))
    c_bp_g5_g0 = crossed_t(sub_mat("G5", "G0", gains_bp))

    # Power analysis for primary contrast G5 - G0 at SESOI=0.015 (and G5 - G2 at SESOI=0.008)
    pwr_primary = power_grid_from_pilot(sub_mat("G5", "G0", gains_bandit), sesoi=0.015, target_F=24, alpha_holm=0.05 / 3.0)
    pwr_comp = power_grid_from_pilot(sub_mat("G5", "G2", gains_bandit), sesoi=0.008, target_F=24, alpha_holm=0.05 / 3.0)

    _, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    elapsed = time.perf_counter() - t0

    lineage_summaries = []
    for ev in ev_results:
        chain = ev["lineage_chain"]
        lineage_summaries.append({
            "replicate": ev["replicate"],
            "elapsed_s": ev["elapsed_s"],
            "retains_across_G1_G5": sum(1 for rec in chain[1:] if rec["payload"]["retained"]),
            "mutations": [rec["payload"]["mutation"] for rec in chain[1:]],
            "g5_novelty": classify_genome_novelty(ev["snapshots"][5], g0),
        })

    out = {
        "note": "DEV-ONLY EXPLORATORY PILOT (NOT CONFIRMATORY EVIDENCE)",
        "pilot_salt": PILOT_SALT,
        "elapsed_s": round(elapsed, 2),
        "peak_memory_mb": round(peak_mem / (1024 * 1024), 2),
        "aa_null_max_abs_diff": aa_max_diff,
        "arm_compute_costs": arm_costs,
        "g5_novel_program_rate": round(novel_count / max(1, total_g5_progs), 4),
        "lineage_summaries": lineage_summaries,
        "pilot_contrasts_bandit": {
            "G5_minus_G0": {"diff": round(c_g5_g0["diff"], 5), "ci95": [round(x, 5) for x in c_g5_g0["ci95"]], "p_null": round(c_g5_g0["p_null"], 6)},
            "G5_minus_G2": {"diff": round(c_g5_g2["diff"], 5), "ci95": [round(x, 5) for x in c_g5_g2["ci95"]], "p_null": round(c_g5_g2["p_null"], 6)},
            "G5_minus_SCRAMBLED": {"diff": round(c_g5_scr["diff"], 5), "ci95": [round(x, 5) for x in c_g5_scr["ci95"]], "p_null": round(c_g5_scr["p_null"], 6)},
            "G5_minus_RANDOM": {"diff": round(c_g5_rnd["diff"], 5), "ci95": [round(x, 5) for x in c_g5_rnd["ci95"]], "p_null": round(c_g5_rnd["p_null"], 6)},
        },
        "pilot_contrast_binpack_transfer": {
            "G5_minus_G0": {"diff": round(c_bp_g5_g0["diff"], 5), "ci95": [round(x, 5) for x in c_bp_g5_g0["ci95"]], "p_null": round(c_bp_g5_g0["p_null"], 6)},
        },
        "power_analysis_primary_G5_vs_G0": pwr_primary,
        "power_analysis_compounding_G5_vs_G2": pwr_comp,
    }
    out_dir = Path(__file__).resolve().parent / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "DEV_PILOT_REPORT.json").write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({
        "elapsed_s": out["elapsed_s"],
        "aa_null_max_abs_diff": aa_max_diff,
        "g5_novel_rate": out["g5_novel_program_rate"],
        "bandit": out["pilot_contrasts_bandit"],
        "binpack": out["pilot_contrast_binpack_transfer"],
        "power_primary_rec_R": {"point": pwr_primary["recommended_R_point"], "upper80": pwr_primary["recommended_R_upper80"], "sd_r_pt": pwr_primary["sd_rep_point"], "sd_r_u80": pwr_primary["sd_rep_upper80"]},
        "power_comp_rec_R": {"point": pwr_comp["recommended_R_point"], "upper80": pwr_comp["recommended_R_upper80"]},
        "lineages": [{"r": x["replicate"], "retains": x["retains_across_G1_G5"], "axes": x["g5_novelty"]["changed_axes"]} for x in lineage_summaries],
    }, indent=2))


if __name__ == "__main__":
    main()
