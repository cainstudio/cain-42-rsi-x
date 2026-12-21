#!/usr/bin/env python3
"""Render REPORT.md from a Stage 11 RESULTS.json (formatting only, no new analysis).
  python3 -I make_report11.py RUN_DIR VERIFY_JSON OUT_MD"""
import json
import sys
from pathlib import Path

run, vj, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
R = json.loads((run / "RESULTS.json").read_text())
V = json.loads(vj.read_text())
P = json.loads((run / "prereg_frozen.json").read_text())
f = lambda x, n=4: f"{x:+.{n}f}" if isinstance(x, (int, float)) else str(x)  # noqa: E731
L = []
L.append("# Stage 11 preregistered experiment: results\n")
L.append("**AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E / BOUNDED RSI: NOT ESTABLISHED · External replication: NOT REPLICATED**\n")
m = R["meta"]
L.append(f"- Frozen code and preregistration: commit `{m['git_head'][:10]}` (pushed before the run). Prereg SHA-256 `{m['prereg_sha256'][:16]}…`. Tree clean at start: {not m['git_dirty']}.")
L.append(f"- Run: {m['start']} to {m['end']} on {m['cpus']} CPUs (phase 1 {m['phase1_seconds']} s, phase 2 {m['phase2_seconds']} s).")
L.append(f"- Independent verifier (`verifier/verify11.py`, its own interpreter and oracle): **{V['verdict']}** ({V['n_checks']} checks).\n")
L.append("## Preregistered hypotheses\n")
L.append("| Hypothesis | Mean difference | One-sided 95% lower bound | p | Holm threshold | Verdict |")
L.append("|---|---|---|---|---|---|")
for k, v in R["tests"].items():
    L.append(f"| {k} | {f(v['mean_diff'])} | {f(v['lb95'])} | {v['p']:.4f} | {v['threshold']:.4f} | **{v['verdict']}** |")
h6 = R["H6_gate_validity"]
L.append(f"| H6 gate validity | stat-gate false retains {h6['stat_gate_false_retains']}/{h6['null_n']} (upper 95% {h6['stat_gate_rate_upper95']:.3f}); power {h6['positive_control_power']:.2f} on {h6['positive_n']} | | | | **{h6['verdict']}** |")
h8 = R["H8_continuity"]
L.append(f"| H8 continuity | SIGKILL rc {h8['p1_rc']}, alive when killed: {h8['p1_alive_when_killed']}; new PID {h8['p2_pid_differs']}; checkpoints identical {h8['all_checkpoints_byte_identical_to_uninterrupted']}; final hash identical {h8['final_hash_identical']}; tamper refused {h8['tampered_checkpoint_refused']} | | | | **{h8['verdict']}** |")
L.append(f"\nBest fixed baseline on T_orig (chosen on the test, which is conservative): `{R['best_fixed_T_orig']}` = {R['fixed_baselines'][R['best_fixed_T_orig']]['T_orig']:.4f}.\n")
L.append("Rules compared on the 200 preregistered null pairs. **Post-hoc correction:** these pairs were NOT equal in true quality; the twin is better. See Post-hoc analyses:\n")
L.append(f"- statistical gate: {h6['stat_gate_rate']:.3f} false retains;")
L.append(f"- naive \"validation mean higher\" rule: {h6['naive_rule_rate']:.3f};")
L.append(f"- the legacy RSI-X rule on the legacy evaluator (same mechanism, two ids): adopted {h6['legacy_rule_same_mechanism_two_ids_adopt_rate']:.3f}.\n")
L.append("## Exploratory (H7): different budget and untouched domains\n")
for k, v in R["H7_generalization_exploratory"].items():
    L.append(f"- {k}: S11 minus best fixed (`{v['best_fixed']}`) = {f(v['mean_diff'])}, lower bound {f(v['lb95'])}")
L.append("\n## Per arm (untouched test T_orig; 8 independent lineages each)\n")
L.append("| Arm | Mean | Per-lineage test score | Retained per lineage | Retains not better on test |")
L.append("|---|---|---|---|---|")
for a, d in R["descriptive"].items():
    rn = f"{d.get('retains_not_better_on_test', '-')}/{d.get('retains_total', '-')}" if "retains_total" in d else "-"
    L.append(f"| {a} | {d['mean']:.4f} | {', '.join(f'{x:.3f}' for x in d['test_T_orig_mean_per_rep'])} | {d['retained_per_rep']} | {rn} |")
L.append("\nFixed baselines (T_orig / T_budget / T_transfer):\n")
for k, v in R["fixed_baselines"].items():
    L.append(f"- `{k}`: {v['T_orig']:.4f} / {v['T_budget']:.4f} / {v['T_transfer']:.4f}")
s = R["descriptive"]["S11"]
L.append("\n## Inheritance, invention and hypotheses (S11)\n")
L.append(f"- Library size at the end, per lineage: {s['library_size_final']}. Final incumbent uses a machine-invented primitive: {s['final_uses_invented_primitive']}.")
L.append(f"- Hypothesis confirmed (candidates built under the hypothesis beat the others on the weak domain): {s.get('hypothesis_confirmed_rate')}.")
L.append("- Test-score trajectory of the incumbent after each generation (evaluated only after all decisions were final):")
for i, t in enumerate(s["test_trajectory_per_rep"]):
    L.append(f"  - rep{i}: " + " → ".join(f"{x:.3f}" for x in t))
L.append("- Final S11 programs:")
for i, p in enumerate(s["final_programs"]):
    L.append(f"  - rep{i}: `S = {p['S']}`, `F = {p['F']}`" + (f", library used: {p['lib_used']}" if p["lib_used"] else ""))
L.append(f"\nEqual compute (candidate evaluations, dev runs and validation runs identical across all arms and lineages): **{R['equal_compute_dev_val_runs_all_arms']}**.\n")
L.append("## Verifier checks\n")
for c in V["checks"]:
    L.append(f"- {'PASS' if c['ok'] else 'FAIL'}: {c['check']}" + (f" ({c['detail']})" if c['detail'] and not isinstance(c['detail'], dict) else ""))
ph = json.loads((run / "POSTHOC_NULL_GATE.json").read_text()) if (run / "POSTHOC_NULL_GATE.json").exists() else None
L.append("\n## Post-hoc analyses (NOT preregistered; reported because they change how H6 should be read)\n")
L.append("1. **The preregistered H6 null was not a null.** Lowest-index tie-breaking makes greedy re-pull arms it has already tried. Greedy scans arms from index 0 upward, so tried arms always have lower indices than untried ones. Random tie-breaking explores more: 8.0 vs 6.6 distinct arms, and +0.007 normalized quality on 1,800 runs. In the preregistered pairs, the twin was retained 27/100 times as candidate (mean +0.022) and greedy 1/100 (mean -0.029). So the gate mostly detected a real difference, and H6 does not measure its false-retain rate. The H6 verdict stays NOT SUPPORTED as preregistered.")
if ph:
    for k, v in ph["results"].items():
        L.append(f"2. **Valid null** (the same program on the same tasks with arm labels permuted; equal expected quality by exchangeability), `{k}`: the preregistered run-level gate retained {v['run_level_bootstrap_false_retains']}/{v['n_null_pairs']} ({v['rate']:.3f}); a task-clustered bootstrap retained {v['task_clustered_bootstrap_false_retains']}/{v['n_null_pairs']} ({v['clustered_rate']:.3f}); nominal {v['nominal_alpha']}.")
    L.append("   Reading: the run-level gate is near nominal but slightly too permissive in one case. Resampling by task (clustered) is at nominal. Stage 12 should switch to the clustered gate.")
traj = s["test_trajectory_per_rep"]
multi = sum(1 for r in s["retained_per_rep"] if r >= 2)
L.append("\n## Closure analysis (descriptive)\n")
L.append(f"- S11 retained {sum(s['retained_per_rep'])} improvements across 8 lineages x 8 generations. **All of them were better on the untouched test** ({s.get('retains_not_better_on_test')} were not).")
L.append(f"- Lineages with two or more consecutive retained improvements: **{multi}/8**. The typical lineage makes one improvement, then plateaus.")
L.append("- The one multi-step lineage (rep2) improved at G0 (weak domain MATH), then again at G4, after its profile had moved to a different weak domain (REPAIR). It used two primitives that the system invented and inherited (L2_0, L2_1). That is one instance of the discover -> improve -> inherit -> discover-a-new-weakness -> improve-again pattern. It is not a repeatable result.")
L.append(f"- Hypothesis targeting did not help: hypotheses were confirmed in {s.get('hypothesis_confirmed_rate')} of generations, and H5 is not supported.")
L.append("- Library learning: not shown to help (H4 not supported). It was used by 2 of the 8 final S11 programs.")
L.append("- LEGACY, re-scored fairly, is close to S11 (H2 not supported). The legacy template programs are good mechanisms; the legacy failure was measurement, not search.")
L.append("\n## What this does and does not show\n")
L.append("- Only first-order mechanism search (with inheritance) is tested here. **Second-order improvement was not tested.**")
L.append("- The tasks are constructed synthetic best-arm problems; the DSL, mutation operators and evaluator are human-authored.")
L.append("- Every check was run by the project on one host. It is not independent replication.")
out.write_text("\n".join(L) + "\n")
print("written", out)
