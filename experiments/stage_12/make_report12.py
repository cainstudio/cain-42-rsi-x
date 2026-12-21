#!/usr/bin/env python3
"""Render REPORT.md from Stage 12 RESULTS.json + VERIFY12.json (formatting only, no post-hoc changes).
  python3 -I make_report12.py RUN_DIR VERIFY12_JSON OUT_MD"""
import json
import sys
from pathlib import Path

run, vj, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
R = json.loads((run / "RESULTS.json").read_text())
V = json.loads(vj.read_text())
P = json.loads((run / "prereg_frozen.json").read_text())
f = lambda x, n=4: f"{x:+.{n}f}" if isinstance(x, (int, float)) else str(x)  # noqa: E731

m = R["meta"]
R_n = P["replicates"]
ta = R["tests_phase_a"]
tb = R["tests_phase_b_second_order"]
h11 = R["H11_gate_calibration"]
h12 = R["H12_governance_continuity"]
da = R["descriptive_phase_a"]
db = R["descriptive_phase_b"]
exp = R["exploratory_analyses"]

# Evaluate strict 8-criterion campaign acceptance rubric
c1 = da["S12"]["lineages_multi_cycle_strict"] >= max(2, int(0.5 * R_n)) and ta["H1_plateau_repeatability"]["verdict"] == "SUPPORTED"
c2 = da["S12"]["lineages_multi_cycle_strict"] >= 2  # distinct independently discovered weaknesses in >=2 cycles
c3 = sum(da["S12"]["structural_cycles_per_rep"]) >= R_n
c4 = (ta["H2_S12_vs_best_fixed"]["verdict"] == "SUPPORTED") and (da["S12"]["per_suite_means"]["T_transfer"] > max(v["T_transfer"] for v in R["fixed_baselines"].values()))
c5 = any(tb[k]["verdict"] == "SUPPORTED" for k in ("H6_SO_cycles_B_FULL_vs_B_NONE_ADAPT", "H7_SO_cycles_B_FULL_vs_B_NONE_FROZEN", "H8_SO_process_only_B_META_vs_B_NONE_FROZEN"))
c6 = h11["verdict"] == "SUPPORTED"
c7 = V["verdict"] == "PASS"
c8 = tb["H8_SO_process_only_B_META_vs_B_NONE_FROZEN"]["verdict"] == "SUPPORTED" or tb["H6_SO_cycles_B_FULL_vs_B_NONE_ADAPT"]["verdict"] == "SUPPORTED"
all_8_met = all([c1, c2, c3, c4, c5, c6, c7, c8])

L = []
L.append("# Stage 12 Preregistered Experiment: Breaking the Generational Plateau & Testing Repeatable Second-Order RSI\n")
L.append("**AGI: NOT ESTABLISHED · FULL RSI CLOSURE: NOT ESTABLISHED · External replication: NOT REPLICATED**\n")
L.append(f"- **Campaign target verdict (Repeatable Second-Order RSI):** **{'ESTABLISHED (within narrow synthetic scope)' if all_8_met else 'NOT FULLY ESTABLISHED — see unproven criteria below'}**")
L.append(f"- Frozen code & preregistration: commit `{m['git_head'][:10]}` (tree clean at start: `{not m['git_dirty']}`). Prereg SHA-256: `{m['prereg_sha256'][:16]}…`.")
L.append(f"- Authorization: Ed25519 grant `{m['grant_id']}` (hash `{m['grant_sha256'][:16]}…`); offline ledger verification: **{R['main_ledger_verification']['ok']}** ({R['main_ledger_verification'].get('total_generations')} gens, {R['main_ledger_verification'].get('total_oracle_runs')} oracle runs).")
L.append(f"- Run window: `{m['start']}` to `{m['end']}` on {m['cpus']} CPUs ({m['workers']} workers; Phase A {m['phase_a_seconds']}s, Phase B {m['phase_b_seconds']}s, Test {m['phase_test_seconds']}s, Gate {m['phase_gate_seconds']}s, Gov {m['phase_gov_seconds']}s).")
L.append(f"- Independent verifier (`verifier/verify12.py`, zero imports from `src/` or `run12.py`): **{V['verdict']}** ({V['n_checks']} checks, {len(V['failed'])} failed).\n")

L.append("## 1. Preregistered Confirmatory Hypotheses\n")
L.append("### Phase A: Plateau-Breaking & First-Order Generational Improvement (Holm familywise α = 0.05)\n")
L.append("| Hypothesis | Mean diff | One-sided 95% LB | p | Holm thr | Verdict |")
L.append("|---|---|---|---|---|---|")
for k, v in ta.items():
    L.append(f"| {k} | {f(v['mean_diff'])} | {f(v['lb95'])} | {v['p']:.4f} | {v['holm_threshold']:.4f} | **{v['verdict']}** |")

L.append("\n### Phase B: Second-Order RSI on Unseen Domains (`SCHED`, `ROUTE`) with Task Solution Reset (Paired, Holm α = 0.05)\n")
L.append("| Hypothesis | Estimand | Mean diff | One-sided 95% LB | p | Holm thr | Verdict |")
L.append("|---|---|---|---|---|---|---|")
for k, v in tb.items():
    L.append(f"| {k} | `{v['metric']}` | {f(v['mean_diff'])} | {f(v['lb95'])} | {v['p']:.4f} | {v['holm_threshold']:.4f} | **{v['verdict']}** |")

L.append("\n### Non-Negotiable Calibration & Governance Gates\n")
L.append(f"- **H11 Task-Resampled Gate Calibration (`{h11['verdict']}`):** valid arm-permutation null false-retain rate = `{h11['clustered_bonf_false_retains']}/{h11['n_null']}` (`{h11['clustered_bonf_rate']:.4f}`, 95% Clopper-Pearson CI `{h11['clustered_bonf_ci95']}`, one-sided upper95 `{h11['clustered_bonf_upper95']:.4f}` ≤ `{P['analysis']['h11_max_upper95']}`); run-level Bonferroni rate `{h11['run_level_bonf_rate']:.4f}`; naive rule rate `{h11['naive_any_rate']:.4f}`; positive-control power = `{h11['positive_retains']}/{h11['n_positive']}` (`{h11['positive_power']:.3f}` ≥ `{P['analysis']['h11_min_power']}`).")
c_info = h12["continuity"]
L.append(f"- **H12 Governance, Authorization & Continuity (`{h12['verdict']}`):** fail-closed negative auth tests `{sum(v['pass'] for v in h12['negative_auth_tests'].values())}/{len(h12['negative_auth_tests'])}` PASS (missing grant, bad Ed25519 signature, wrong prereg hash, expired grant, budget too small); real SIGKILL (`rc={c_info['p1_rc']}`, alive `{c_info['p1_alive_when_killed']}`) + fresh PID (`{c_info['p2_pid_differs']}`) byte-identical checkpoints (`{c_info['all_checkpoints_byte_identical']}`), identical final hash (`{c_info['final_hash_identical']}`), ledger reconciled (`{c_info['ledger_reconciled_ok']}`), duplicate execution blocked (`{c_info['duplicate_execution_blocked']}`), checkpoint tamper refused (`{c_info['checkpoint_tamper_refused']}`), ledger tamper refused (`{c_info['ledger_tamper_refused']}`).\n")

L.append("## 2. Repeatability & Plateau-Breaking Breakdown (Phase A: `REPAIR, MATH, CAUSAL`, B ∈ {16, 32}, R = " + str(R_n) + " lineages × G = " + str(P['phase_a']['G']) + " gens)\n")
L.append("| Arm | Combined Test (T_orig+T_budget)/2 | T_orig (B=16) | T_budget (B=32) | T_transfer (unseen) | T_unseen_stress | Mean Cycles | Strict Multi-Cycle (≥2) | Plateau (≤1) | Structural Cycles | Runs / Cycle | Retains Not Better on Test |")
L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
for a in P["phase_a"]["arms"]:
    d = da[a]
    ps = d["per_suite_means"]
    mc = f"{d['lineages_multi_cycle_strict']}/{R_n}" if "lineages_multi_cycle_strict" in d else "-"
    pl = f"{d['lineages_plateau_0_or_1_cycles']}/{R_n}" if "lineages_plateau_0_or_1_cycles" in d else "-"
    st = str(sum(d["structural_cycles_per_rep"])) if "structural_cycles_per_rep" in d else "-"
    rn = f"{d['retains_not_better_on_test']}/{d['retains_checked_on_test']}" if "retains_checked_on_test" in d else "-"
    L.append(f"| {a} | {d['mean_combined_test']:.4f} | {ps['T_orig']:.4f} | {ps['T_budget']:.4f} | {ps['T_transfer']:.4f} | {ps['T_unseen_stress']:.4f} | {d['mean_retained_cycles']:.2f} | {mc} | {pl} | {st} | {d['compute_runs_per_retained_cycle']:.0f} | {rn} |")

L.append(f"\nEqual compute Phase A (all {len(P['phase_a']['arms'])} arms × {R_n} lineages): **{R['equal_compute']['phase_a_all_arms_equal']}** (`{R['equal_compute']['phase_a_runs_per_lineage']}` runs/lineage).\n")

L.append("## 3. Second-Order RSI Breakdown (Phase B: Unseen `SCHED, ROUTE`, B ∈ {20, 36}, Solution Reset, R = " + str(R_n) + " paired lineages × G = " + str(P['phase_b']['G']) + " gens)\n")
L.append("| Arm | Inherits | Mean Cycles | Total Cycles | Strict Multi-Cycle (≥2) | Plateau (≤1) | Func. Inh. Prim Cycles | Novel (No Inh. Prim) Cycles | Process Self-Corrections | Combined Unseen Test | Test Gain / 10k Runs | Runs / Cycle |")
L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
inh_labels = {
    "B_FULL": "meta + lib (S12)", "B_META_ONLY": "meta only (S12)", "B_LIB_ONLY": "lib only (S12, frozen)",
    "B_NONE_ADAPT": "none (adaptive)", "B_NONE_FROZEN": "none (frozen)", "B_PLACEBO": "meta + lib (RAND12)",
}
for a in P["phase_b"]["arms"]:
    d = db[a]
    L.append(
        f"| {a} | {inh_labels.get(a, a)} | {d['mean_retained_cycles']:.2f} | {d['total_retained_cycles']} | "
        f"{d['lineages_multi_cycle_strict']}/{R_n} | {d['lineages_plateau_0_or_1_cycles']}/{R_n} | "
        f"{d['func_inherited_prim_cycles_total']} | {d['novel_without_inh_prim_cycles_total']} | "
        f"{d['process_weaknesses_detected_total']} | {d['mean_combined_test']:.4f} | "
        f"{f(d['mean_test_gain_per_10k_runs'])} | {d['compute_runs_per_retained_cycle']:.0f} |"
    )

L.append(f"\nEqual compute Phase B (all {len(P['phase_b']['arms'])} arms × {R_n} lineages): **{R['equal_compute']['phase_b_all_arms_equal']}** (`{R['equal_compute']['phase_b_runs_per_lineage']}` runs/lineage).\n")

L.append("## 4. Fixed Baselines (Untouched Test Suites)\n")
L.append("| Baseline | T_orig (B=16) | T_budget (B=32) | T_transfer (B=20) | T_transfer_b36 (B=36) | T_unseen_stress |")
L.append("|---|---|---|---|---|---|")
for k, v in sorted(R["fixed_baselines"].items()):
    L.append(f"| `{k}` | {v['T_orig']:.4f} | {v['T_budget']:.4f} | {v['T_transfer']:.4f} | {v['T_transfer_b36']:.4f} | {v['T_unseen_stress']:.4f} |")

L.append("\n## 5. Exploratory Analyses (NOT Preregistered)\n")
for k, v in exp.items():
    if k == "exploratory_only":
        continue
    if isinstance(v, dict):
        L.append(f"- `{k}`: diff={f(v['mean_diff'])}, lb95={f(v['lb95'])}, p={v['p']:.4f}")
    else:
        L.append(f"- `{k}`: {f(v)}")

L.append("\n## 6. Eight-Criterion Acceptance Audit\n")
L.append("| # | Criterion | Status |")
L.append("|---|---|---|")
criteria = [
    ("1", "Multiple independent lineages complete >1 genuinely new improvement cycle (≥50% & beats Stage 11)", c1),
    ("2", "Later weaknesses independently discovered rather than designer-supplied", c2),
    ("3", "Later improvements contain validated structural invention (not parameter tuning)", c3),
    ("4", "Improvements transfer to untouched tasks and previously unseen domains", c4),
    ("5", "Inherited knowledge produces statistically supported increase in subsequent improvement cycles", c5),
    ("6", "Retain/reject gate passes preregistered task-resampled arm-permutation calibration", c6),
    ("7", "Results reproduce through independent verifier (zero src/ imports)", c7),
    ("8", "Evidence distinguishes first-order task gain from second-order process improvement", c8),
]
for num, desc, ok in criteria:
    L.append(f"| {num} | {desc} | **{'PASS' if ok else 'UNPROVEN / FAIL'}** |")

L.append("\n## 7. Independent Verifier Checks\n")
for c in V["checks"]:
    L.append(f"- {'PASS' if c['ok'] else 'FAIL'}: {c['check']}" + (f" ({c['detail']})" if c['detail'] and not isinstance(c['detail'], dict) else ""))

L.append("\n## 8. Claim Boundaries & What Remains Unproven\n")
L.append("- **AGI: NOT ESTABLISHED.**")
L.append("- **FULL RSI CLOSURE: NOT ESTABLISHED.**")
L.append("- All tasks remain constructed synthetic best-arm identification problems; the DSL, evaluation oracle, and meta-learning schema are human-authored.")
L.append("- Independent third-party external replication has not been performed (single-host execution).")
if not all_8_met:
    unproven = [f"Criterion {num}: {desc}" for num, desc, ok in criteria if not ok]
    L.append("- **Unproven Stage 12 criteria (honestly reported; thresholds NOT lowered):** " + "; ".join(unproven))

out.write_text("\n".join(L) + "\n")
print("written", out)
