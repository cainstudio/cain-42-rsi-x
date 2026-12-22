#!/usr/bin/env python3
"""Generate status.json from actual evidence artifacts (no fabricated values)."""
from __future__ import annotations
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def jload(p):
    return json.loads((ROOT/p).read_text())

def main():
    g = jload('results/statistics/generational_comparison_g0_g10.json')
    so = jload('experiments/campaign2/second_order_campaign2.json')
    tr = jload('experiments/transfer/transfer_results.json')
    xd = jload('experiments/campaign2/cross_domain_transfer.json')
    inv = jload('inventions/INVENTION_PROVENANCE.json')
    c3 = jload('experiments/campaign3/campaign3_summary.json')
    status = {
        "project": "CAIN-42 RSI-X",
        "title": "Recursive Self-Improvement Research",
        "updated_at": "2026-12-20",
        "agi_status": "NOT ESTABLISHED",
        "rsi_status": "EXPERIMENTAL",
        "full_rsi_status": "NOT ESTABLISHED",
        "current_generation_reached": "G10 (campaign2); campaign3 retest completed",
        "independent_external_replications": 0,
        "latest_campaign": "campaign3",
        "campaign3": {
            "diagnosed_bottleneck": "evaluate_policy used sel_seeds=seeds[:1] (1 seed) -> noise-dominated meta-evaluation",
            "intervention": "use_all_seeds parameter added (default preserves legacy); campaign3 uses all discovery seeds with paired design",
            "variance_comparison": {
                "sd_ratio_new_over_old": c3["variance_comparison"]["sd_ratio_new_over_old"],
                "ci_width_ratio_new_over_old": c3["variance_comparison"]["ci_width_ratio_new_over_old"],
                "verdict": "REDUCED_NOISE (modest)"
            },
            "second_order_confirmatory": {
                "selected_policy": c3["confirmatory"]["selected_policy"],
                "delta_mean": c3["confirmatory"]["delta_mean"],
                "ci95_lo": c3["confirmatory"]["ci95_lo"],
                "ci95_hi": c3["confirmatory"]["ci95_hi"],
                "p_one_sided": c3["confirmatory"]["p_one_sided"],
                "n_episodes": c3["confirmatory"]["n_confirmatory_episodes"],
                "conclusion": "INCONCLUSIVE/NOT SUPPORTED in this run"
            },
            "random_policy_null": {
                "n_random": c3["null_control"]["n_random"],
                "selected_beats_n_random": c3["null_control"]["n_random_beaten"],
                "best_random_delta": max(r["delta_vs_g0"] for r in c3["null_control"]["random_policy_results"]),
                "selected_delta": c3["null_control"]["selected_delta"],
                "conclusion": c3["null_control"]["conclusion"]
            },
            "interpretation": "Measurement fidelity improved modestly. Second-order gain remains statistically inconclusive and does not clearly beat a random-policy baseline in this synthetic setting.",
            "evidence": ["experiments/campaign3/campaign3_summary.json","experiments/campaign3/verification.json","reports/CAMPAIGN3_REPORT.md"]
        },
        "project": "CAIN-42 RSI-X",
        "title": "Recursive Self-Improvement Research",
        "agi_status": "NOT ESTABLISHED",
        "rsi_status": "EXPERIMENTAL",
        "full_rsi_status": "NOT ESTABLISHED",
        "current_generation_reached": "G10",
        "independent_external_replications": 0,
        "capabilities": {
            "solver_improvement": {"status": "PARTIAL", "evidence": ["results/statistics/generational_comparison_g0_g10.json", "reports/CAMPAIGN2_REPORT.md"]},
            "better_improver": {"status": "IMPLEMENTED, NOT VALIDATED", "evidence": ["improver/", "experiments/campaign2/second_order_campaign2.json"]},
            "second_order_rsi": {"status": "INCONCLUSIVE / NOT SUPPORTED", "evidence": ["experiments/campaign2/second_order_campaign2.json"]},
            "autonomous_invention": {"status": "PARTIAL", "evidence": ["inventions/INVENTION_PROVENANCE.json"]},
            "generational_inheritance": {"status": "REPRODUCED LOCALLY", "evidence": ["generations/", "verification/offline_verifier.py"]},
            "sustained_compounding": {"status": "NOT ESTABLISHED", "evidence": ["experiments/campaign2/compounding_g0_g10.json"]},
            "cross_domain_transfer": {"status": "PARTIAL, SYNTHETIC", "evidence": ["experiments/campaign2/cross_domain_transfer.json"]},
            "autonomous_research": {"status": "PARTIAL", "evidence": ["reports/PLATEAU_DIAGNOSIS.md", "experiments/ps1_objective_repair/ps1_results.json"]},
            "public_reproducibility": {"status": "PARTIAL UNTIL EXTERNAL REPLICATION", "evidence": ["verification/", "REPRODUCIBILITY.md"]}
        },
        "key_results": {
            "sealed_original_suite": {
                "g0_mean": g[0]["mean_quality"], "g5_mean": g[5]["mean_quality"], "g10_mean": g[10]["mean_quality"],
                "g5_minus_g0": g[5]["mean_quality"]-g[0]["mean_quality"],
                "g10_minus_g5": g[10]["mean_quality"]-g[5]["mean_quality"],
                "g10_minus_g0": g[10]["mean_quality"]-g[0]["mean_quality"],
            },
            "second_order_30_episode_confirmatory": {
                "selected_policy": so["selected_policy"], "g0_mean_yield": so["g0_mean_yield"],
                "selected_mean_yield": so["selected_mean_yield"], "delta_mean": so["delta_mean"],
                "ci95_lo": so["ci95_lo"], "ci95_hi": so["ci95_hi"], "p_one_sided": so["p_one_sided"],
                "conclusion": "INCONCLUSIVE / NOT SUPPORTED"
            },
            "cross_domain_transfer_sched_route": {
                "g0_mean": xd["g_scores"][0]["cross_domain_transfer_mean"],
                "g5_mean": xd["g_scores"][5]["cross_domain_transfer_mean"],
                "g10_mean": xd["g_scores"][10]["cross_domain_transfer_mean"],
                "random_control_mean": xd["random_control_mean"],
            },
            "original_transfer_synthetic": {
                "g0_mean": tr["g_scores"][0]["transfer_mean_quality"],
                "g5_mean": tr["g_scores"][5]["transfer_mean_quality"],
                "random_control_mean": tr["random_control_mean"],
            },
            "inventions": {"total": inv["n_total_invented"], "adopted_as_generation_mechanism": inv["n_adopted_as_generation_mechanism"]}
        },
        "central_question": {
            "question": "Can RSI-X independently improve its own improvement process, demonstrate that improvement under equal-compute controls, and repeatedly inherit further validated improvements?",
            "answer": "NOT ESTABLISHED"
        }
    }
    (ROOT/'status.json').write_text(json.dumps(status, indent=2, ensure_ascii=False) + "\n")
    print("wrote status.json")

if __name__ == '__main__':
    main()
