#!/usr/bin/env python3
"""Render REPORT.md from Stage 13 RESULTS.json + VERIFY13 + reconciliation (formatting only; no analysis changes).
python3 -I make_report13.py RUN_DIR OUT_MD"""
import json, sys
from pathlib import Path
run, out = Path(sys.argv[1]), Path(sys.argv[2])
R = json.loads((run / "RESULTS.json").read_text()); V = json.loads((run / "VERIFY13_fresh_clone.json").read_text())
K = json.loads((run / "POST_RUN_RECONCILIATION.json").read_text()); P = json.loads((run / "prereg_frozen.json").read_text())
f = lambda x, n=4: f"{x:+.{n}f}"  # noqa: E731
m, p1, sec, r1, f1, g1, acc, d = R["meta"], R["P1_primary"], R["secondary_holm"], R["R1_repeatability"], R["F1_functional_inheritance"], R["G1_gate_calibration"], R["acceptance_criteria"], R["descriptive_phase_b"]
verified = V["verdict"] == "PASS"
L = []; w = L.append
w("# Stage 13 confirmatory results: does inheriting improvement knowledge raise the rate of later improvement cycles?\n")
w("**AGI: NOT ESTABLISHED · FULL RSI CLOSURE: NOT ESTABLISHED · REPEATABLE SECOND-ORDER RSI: NOT ESTABLISHED**\n")
w(f"Preregistered verdict: `repeatable_second_order_rsi_established = {str(R['repeatable_second_order_rsi_established']).lower()}`.")
w(f"The independent verifier, run from a fresh anonymous clone, gives **{V['verdict']} {sum(c['ok'] for c in V['checks'])}/{V['n_checks']}**. That result confirms the integrity of the run and the recomputation of the numbers, not a positive finding.\n")
w("## Run\n")
w(f"- Freeze commit `{m['git_head']}`; clean tree checked before any output was created.")
w(f"- Prereg SHA-256 `{m['prereg_sha256']}`; Ed25519 grant `{m['grant_id']}`.")
w(f"- Start {m['start']}, end {m['end']}.")
w(f"- **Interrupted at {m['resume']['interrupted_at_utc']}** and resumed at {m['resume']['resume_started']} from the hash-chained checkpoints (resume code `{m['resume']['resume_git_head'][:7]}`, published before the resume). Nothing was re-executed. Disclosure: `recovery/DEVIATION_D1_INTERRUPTION_RECOVERY.md`.")
w(f"- {K['planned']['lineages']} lineages and {K['planned']['generations']} generations planned; {K['checkpoints_on_disk']} checkpoints = {K['ledger_commits']} ledger commits, {K['checkpoint_ledger_mismatches']} mismatches.")
w(f"- Oracle runs: {K['oracle_runs_in_ledger']:,} ledgered, against a grant maximum of {K['grant_limits']['max_oracle_runs']:,}.")
w(f"- Equal compute per lineage: Phase A {R['equal_compute']['phase_a_runs_per_lineage']}, Phase B {R['equal_compute']['phase_b_runs_per_lineage']}.")
w(f"- Untouched tests: {K['untouched_test_entries']} programs × 5 suites.")
w(f"- Unledgered-compute disclosure: {K['unledgered_compute_disclosure']['phase_b_runs_checkpointed_but_unledgered_at_interruption']:,} runs were checkpointed but not yet ledgered at the interruption; all were ledgered after the resume. Up to {K['unledgered_compute_disclosure']['lost_in_flight_oracle_runs_upper_bound']:,} runs from in-flight generations were lost and appear in no ledger.\n")
w("## Primary hypothesis (P1, α = 0.05, one-sided paired bootstrap, 10,000 resamples)\n")
w("| Comparison | Mean diff (cycles/lineage) | 95% lower bound | p | MESI | Verdict |\n|---|---|---|---|---|---|")
w(f"| A full inheritance vs D no inheritance (adaptive) | {f(p1['mean_diff'])} | {f(p1['lb95'])} | {p1['p']:.4f} | {P['analysis']['mesi_cycles']} | **{'SUPPORTED' if p1['supported'] else 'NOT SUPPORTED'}** |\n")
w("## Secondary hypotheses (Holm–Bonferroni, family α = 0.05)\n")
w("| Hypothesis | Endpoint | Mean diff | 95% lower bound | p | Holm threshold | Verdict |\n|---|---|---|---|---|---|---|")
for k, v in sec.items():
    w(f"| {k} | {v['endpoint']} | {f(v['mean_diff'])} | {f(v['lb95'])} | {v['p']:.4f} | {v['holm_threshold']:.4f} | {'SUPPORTED' if v['supported'] else 'NOT SUPPORTED'} |")
w("\n## Threshold criteria\n")
w(f"- **R1 repeatability (A):** {r1['k_lineages_ge2_successful_cycles']}/{r1['n']} lineages had ≥ 2 successful cycles, a rate of {r1['rate']:.3f} (Clopper–Pearson 95% [{r1['cp95'][0]:.3f}, {r1['cp95'][1]:.3f}]). Required: rate ≥ {r1['thresholds']['min_rate']} and lower bound ≥ {r1['thresholds']['min_cp95_lower']}. → **{'SUPPORTED' if r1['supported'] else 'NOT SUPPORTED'}**")
w(f"- **F1 functional inheritance (A + C):** {f1['functional']}/{f1['inherited_primitive_references_in_successful_cycles']} inherited-primitive references were functional ({f1['functional_rate']:.3f}); {f1['beneficial']} were beneficial. Required: ≥ 0.80 functional and ≥ 10 references. → **{'SUPPORTED' if f1['supported'] else 'NOT SUPPORTED'}**")
w(f"- **G1 Phase B gate calibration:** {g1['clustered_bonf_false_retains']}/{g1['n_null']} false retains, a rate of {g1['clustered_bonf_rate']:.3f} (95% CI {g1['clustered_bonf_ci95']}, upper {g1['clustered_bonf_upper95']}). Positive-control power {g1['positive_power']:.3f}. Required: rate ≤ 0.05 and upper ≤ 0.085. → **{g1['verdict']}**")
w(f"- **K1 governance and continuity:** **{R['K1_governance_continuity']['verdict']}**\n")
w("## Acceptance criteria (all must hold)\n")
w("| # | Criterion | Result |\n|---|---|---|")
for k, v in acc.items():
    if k.startswith("8_"): v = f"{V['verdict']} {sum(c['ok'] for c in V['checks'])}/{V['n_checks']} (VERIFY13_fresh_clone.json)"; ok = verified
    else: ok = v
    w(f"| {k.split('_')[0]} | {k[2:]} | {'PASS' if ok is True else ('FAIL' if ok is False else v)}{'' if isinstance(v, bool) else ''} |")
w(f"\n**{sum(1 for k, v in acc.items() if v is True) + (1 if verified else 0)}/9 criteria pass. Repeatable second-order RSI is NOT established.** Each failing criterion is reported as unproven.\n")
w("## Complete distribution of successful cycles (Phase B, 32 paired lineages per condition, 8 generations)\n")
w("| Condition | 0 | 1 | 2 | 3+ | Mean | Successful cycles | Retained generations | Rejected generations | Retained but failing the definition | Cycles using an inherited primitive | Runs per successful cycle | Final unseen-test mean |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|")
for a, v in d.items():
    ds = v["distribution_successful_cycles"]; rf = v["retained_but_failed_definition"]
    w(f"| {v['letter']} {a} | {ds['0']} | {ds['1']} | {ds['2']} | {ds['3+']} | {v['mean_successful_cycles']:.3f} | {sum(v['successful_cycles_per_rep'])} | {v['retained_cycles_total']} | {v['rejected_generations']} | {sum(rf.values())} {rf} | {v['successful_cycles_using_inherited_primitive']} | {v['compute_runs_per_successful_cycle']:.0f} | {v['final_unseen_test_mean']:.4f} |")
da = R["descriptive_phase_a"]["S12"]["distribution_successful_cycles"]
w(f"\nPhase A (32 S12 donor lineages): 0 cycles {da['0']}, 1 cycle {da['1']}, 2 cycles {da['2']}, 3+ cycles {da['3+']}.\n")
w("## Exploratory (not preregistered; no correction; cannot support claims)\n")
for k, v in R["exploratory"].items():
    if k in ("exploratory_only", "raw_retained_cycles_per_arm_stage12_metric"): continue
    w(f"- `{k}`: {json.dumps(v)}")
w("\n## Interpretation (not part of the preregistered analysis)\n")
w("1. **No inheritance effect on the cycle rate.**")
w("   - Full inheritance (A), process memory only (B), no inheritance (D) and the scrambled placebo (F) each produced 38 successful cycles in 32 lineages, with different per-lineage distributions.")
w("   - Library only with a frozen process (C) produced the most, 44, but S3 is not significant after correction.")
w("2. **The plateau persists.** About 70% of lineages in every condition complete exactly one successful cycle in 8 generations. This is consistent with the exploratory exhaustion diagnosis (`diagnostics/DIAGNOSIS.md`).")
w("3. **Within-lineage process adaptation shows no effect again (S4),** replicating Stage 12.")
w("4. **F1 passes, but the placebo weakens what F1 means.**")
w("   - Inherited primitives are used causally: ablating them changes untouched-test scores.")
w("   - Yet the scrambled placebo's non-validated primitives also appear in 12 successful cycles, and 12/16 of its primitive references are functional.")
w("   - So \"functionally used\" does not mean \"valuable validated knowledge\".")
w("5. **The Phase B gate is not calibrated to the preregistered level (G1).** Some retained cycles may be false positives; the untouched-test confirmation inside the cycle definition limits, but does not remove, that risk.")
w("6. **What did work is first-order:** final incumbents beat the best fixed baseline on unseen-domain untouched tests (S6). That is task improvement, not RSI.\n")
w("## Not claimed regardless of outcome\n")
w(", ".join(P["not_claimed_regardless_of_outcome"]) + ".\n")
w("## Independent verifier checks\n")
for c in V["checks"]:
    w(f"- {'PASS' if c['ok'] else 'FAIL'}: {c['check']}")
out.write_text("\n".join(L) + "\n"); print("wrote", out)
