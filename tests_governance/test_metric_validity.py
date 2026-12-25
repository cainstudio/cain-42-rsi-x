"""Stage 20.36/M1 metric validity tests (small, deterministic, no campaign)."""
from __future__ import annotations
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from improver.self_modification.self_modify import DEFAULT_POLICY
from improver.evaluation_engine.evaluator import evaluate_policy, evaluate_policy_validated
import copy

def run():
    results = []
    def rec(name, ok, evidence=""):
        results.append({"test": name, "passed": ok, "evidence": evidence})
        print(("PASS" if ok else "FAIL") + " " + name + ("" if ok else f" :: {evidence}"))

    policy = copy.deepcopy(DEFAULT_POLICY)
    policy["id"] = "policy_g0_test"
    policy["discovery_budget"] = 6
    policy["invention_quota"] = 1
    policy["eval_budget"] = 8

    r = evaluate_policy_validated(policy, salt="mettest", dev_per_domain=2, seeds=[7], holdout_per_domain=2, holdout_seeds=[101,102])
    required = ["in_sample_improvement","validated_yield","validated_baseline","validated_best_score","holdout_suite","selection_seeds","holdout_seeds","best_mechanism","discovery_budget"]
    missing = [k for k in required if k not in r]
    rec("has_required_fields", len(missing)==0, f"missing={missing}")
    rec("holdout_disjoint_from_selection", r["holdout_suite"] != "dev" and r["holdout_seeds"] != r["selection_seeds"], f"holdout_suite={r['holdout_suite']} holdout_seeds={r['holdout_seeds']} sel={r['selection_seeds']}")
    rec("validated_yield_consistent", abs((r["validated_best_score"] - r["validated_baseline"]) - r["validated_yield"]) < 1e-12, str(r["validated_yield"]))
    rec("discovery_budget_respected", r["evals"] <= 6, f"evals={r['evals']}")

    # determinism
    r2 = evaluate_policy_validated(policy, salt="mettest", dev_per_domain=2, seeds=[7], holdout_per_domain=2, holdout_seeds=[101,102])
    rec("deterministic", r["validated_yield"] == r2["validated_yield"] and r["in_sample_improvement"] == r2["in_sample_improvement"], f"{r['validated_yield']} vs {r2['validated_yield']}")

    # in-sample function still works
    r3 = evaluate_policy(policy, salt="mettest2", dev_per_domain=2, seeds=[7])
    rec("evaluate_policy_still_works", "improvement" in r3 and "best_score" in r3, str(list(r3.keys())[:5]))

    passed = sum(1 for x in results if x["passed"])
    total = len(results)
    summary = {"total": total, "passed": passed, "failed": total-passed, "all_passed": passed==total, "results": results}
    out = ROOT / "tests_governance" / "metric_validity_report.json"
    out.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"Summary: {passed}/{total}")
    return 0 if passed==total else 1

if __name__ == "__main__":
    raise SystemExit(run())
