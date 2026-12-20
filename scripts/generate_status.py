
#!/usr/bin/env python3
"""Generate status.json from actual evidence artifacts (no fabricated values)."""
from __future__ import annotations
# CAMPAIGN 4F.10: fail-closed boundary (no unprotected execution)
import argparse as _ap, importlib.util as _iu
from pathlib import Path as _Path
_pre=_ap.ArgumentParser(add_help=False)
_pre.add_argument('--execution-mode', default='development')
_pre.add_argument('--experiment-id', default='generate_status')
_pre.add_argument('--auth-record', default='')
_pre.add_argument('--prereg', default='')
_pre.add_argument('--config-hash-file', default='')
_pre.add_argument('--requested-budget', type=float, default=0.0)
_known,_rest=_pre.parse_known_args()
_root=_Path(__file__).resolve()
_found=False
for _up in [_root.parent,_root.parent.parent,_root.parent.parent.parent,_root.parent.parent.parent.parent]:
    _cand=_up/'experiments/campaign4f3/execution_boundary.py'
    if _cand.exists():
        _spec=_iu.spec_from_file_location('_eb',str(_cand)); _eb=_iu.module_from_spec(_spec); _spec.loader.exec_module(_eb)
        _eb.guard(mode=_known.execution_mode, experiment_id=_known.experiment_id, prereg_path=_known.prereg, config_path=_known.config_hash_file, requested_budget=_known.requested_budget, auth_record_path=_known.auth_record, runner_id='generate_status.py')
        _found=True; break
if not _found:
    raise SystemExit('{"ok":false,"error":"execution_boundary_not_found_fail_closed"}')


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
    status = {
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
