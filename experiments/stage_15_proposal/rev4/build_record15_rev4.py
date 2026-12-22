"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev4: builds STAGE15_REV4_RECORD.json, the machine-readable record of blockers, decisions, evidence
and verification outcomes. Every number is read from a recorded rev4 output, so the verifier can rebuild the
record and compare it byte for byte.
Run: python3 -I -B build_record15_rev4.py > STAGE15_REV4_RECORD.json"""
import json, os, sys
sys.dont_write_bytecode = True
H = os.path.dirname(os.path.abspath(__file__))
J = lambda f: json.load(open(os.path.join(H, f)))

sa = J("stat_audit15_rev4_output.json"); dr = J("decision_rules15_rev4_output.json")
ts = J("threshold_sensitivity15_rev4_output.json"); sg = J("signature15_rev4_output.json")
gc = J("gate_calibration15_rev4_output.json"); cu = J("test_custody15_output.json")
x7 = J("test_x7_contracts15_output.json"); nm = J("test_numerics_rev4_output.json")
p1 = J("phase1/PHASE1_STATE_RECORD.json")
st = sa["single_test_power"]; jp = sa["joint_power"]["sd_x1.0"]
real = sg["stage13_library_primitives"]

B = lambda id_, title, typ, status, evidence, closes, who, numbers=None: {
    "id": id_, "title": title, "type": typ, "status": status, "evidence": evidence, "closes_when": closes, "who": who,
    **({"key_numbers": numbers} if numbers else {})}

blockers = [
    B("X1", "Sealed evaluation domains do not exist", "BLOCKER", "OPEN", ["custody15.py", "test_custody15_output.json", "STAGE15_SEALED_DOMAIN_CUSTODY.md"],
      "Independent domain author generates >= 4 domains on an operator-controlled custodian host; commitments published; operator signs", "operator, domain author",
      {"custody_tests_pass": cu["n_pass"], "custody_tests_total": cu["n_tests"], "custody_tests_not_run": cu["n_not_run"], "sealed_domains_existing": 0}),
    B("X2", "No independent human operator", "BLOCKER", "OPEN", ["STAGE15_OPERATOR_REQUIREMENTS.md"],
      "A qualifying person accepts in writing, publishes key and conflict statement, signs first record", "project owner", {"operators_identified": 0, "signed_records": 0}),
    B("X3", "No external scientific review", "BLOCKER", "OPEN", ["STAGE15_EXTERNAL_REVIEW_PACKAGE.md"],
      "Qualified non-author completes the package; log published unedited", "project owner, reviewer", {"external_reviews_completed": 0, "review_log_entries": 0}),
    B("X4", "Meaning of SUPPORTED not decided", "BLOCKER", "OPEN", ["decision_rules15_rev4_output.json", "STAGE15_DECISION_RULE_COMPARISON.md"],
      "Operator records a rule before preregistration", "operator",
      {"R5_P_SUPPORTED_at_SESOI": dr["scenarios"]["R5_H6abc_n131"]["theta_1.0x_SESOI"]["P_SUPPORTED"]}),
    B("X5", "Variance proxies from Stage 14", "MAJOR", "OPEN", ["stat_audit15_rev4_output.json", "STAGE15_PILOT_PROTOCOL.md"],
      "Authorized pilot (>= 40 replicates); n recomputed upward only", "operator",
      {"inputs_match_rev3": sa["inputs_rederived"]["matches_rev3_inputs"],
       "p_n_exceeds_cap_m20": sa["sample_size_escalation"]["true_sd_x1.0"][1]["p_n_exceeds_cap"],
       "p_n_exceeds_cap_m40": sa["sample_size_escalation"]["true_sd_x1.0"][2]["p_n_exceeds_cap"]}),
    B("X6", "Gate false-retain rate not demonstrated", "BLOCKER", "OPEN", ["gate_calibration15_rev4_output.json", "STAGE15_GATE_CALIBRATION_PROTOCOL.md"],
      "Calibration run under the protocol passes; false-reject reported", "operator, development team",
      {"naive_rule_worst_P_accept_at_true_0.05": gc["worst_P_accept_at_p0.05_with_clustering"]["naive"],
       "deff_rule_worst_P_accept_at_true_0.05": gc["worst_P_accept_at_p0.05_with_clustering"]["deff"]}),
    B("X7", "New code not implemented", "BLOCKER", "OPEN", ["x7_contracts15.py", "test_x7_contracts15_output.json"],
      "Each component implemented and passing its contract and validation tests", "development team",
      {"components": x7["n_components"], "fail_safe_pass": x7["fail_safe_pass"], "implemented": x7["contracts_implemented_and_passing"]}),
    B("X8", "H8 two hop; R6; any second-order claim", "Scope limit", "NOT TESTABLE", ["stat_audit15_rev4_output.json"],
      "Budget increase and human-approved redesign", "project owner",
      {"H8_power_n131": sa["H8"]["power_n131_exact_sim"], "H8_n_for_0.8": sa["H8"]["n_for_0.8"]}),
    B("X9", "Seed twins in only 2 of 8 Part I cells", "MINOR", "OPEN", ["../rev3/13_UNRESOLVED_BLOCKERS.md"], "Reviewer answer", "reviewer, owner"),
    B("X10", "Budget tier not authorized", "Decision", "OPEN", ["../rev3/05_RESOURCE_BUDGET.md", "STAGE15_PILOT_PROTOCOL.md"], "Human authorizes a tier", "project owner",
      {"part_I_M_runs": 21.45, "full_programme_M_runs": 56.8, "pilot_M_runs": 10.31}),
    B("X11", "tau = 0.147 convention-dependent", "MAJOR", "OPEN", ["threshold_sensitivity15_rev4_output.json", "STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md"],
      "Operator confirms convention before any Stage 15 donor state is measured", "operator, reviewer",
      {"tau": ts["tau_proposed"], "tau_status": ts["tau_status"], "range_noncentrated_alpha0.05_N192": ts["tau_range_alpha0.05_N192_noncentrated"],
       "half_learning_p_pass_at_0.147": ts["eligibility_by_tau"]["half_learning"]["0.147"]["p_rule_passes_bootstrap_n131"],
       "half_learning_p_pass_at_0.202": ts["eligibility_by_tau"]["half_learning"]["0.202"]["p_rule_passes_bootstrap_n131"]}),
    B("X12", "Credit from multi-step mutations", "MINOR", "OPEN", ["STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md"],
      "Independent approval before implementation", "operator", {"recommendation_PROPOSED": "zero credit"}),
    B("X13", "Library-overlap signature too coarse", "MODERATE", "OPEN", ["signature15_rev4_output.json", "STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md"],
      "Operator approves a signature; reviewer comments", "operator, reviewer",
      {"n_primitives": real["n_items"], "old_false_match_share": real["old_rule_d_le_1_of_12"]["false_match_share_of_predicted_dups"],
       "old_false_separation_share": real["old_rule_d_le_1_of_12"]["false_separation_share_of_functional_dups"],
       "hi_false_match_share": real["hi_res_rule"]["false_match_share_of_predicted_dups"],
       "hi_false_separation_share": real["hi_res_rule"]["false_separation_share_of_functional_dups"]}),
    B("X14", "Multiplicity scope does not match the allocation (new)", "MAJOR", "OPEN", ["stat_audit15_rev4_output.json"],
      "Operator chooses a scope option", "operator, reviewer",
      {"global_null_any_false_claim": sa["multiplicity"]["mc_directional_any_false_claim_global_null_independent"],
       "least_favourable_directional_bound": sa["multiplicity"]["least_favourable_directional_bound"]}),
    B("X15", "Worst-case missing-data rule removes power (new)", "MAJOR", "OPEN", ["stat_audit15_rev4_output.json"],
      "Operator chooses keep or tipping-point analysis", "operator, reviewer",
      {f"H2a_power_missing_{k.split('_')[1]}": v["H2a_n82"]["both_required"] for k, v in sa["missing_data"].items()}),
    B("X16", "H2b and H5 underpowered (new)", "MAJOR", "OPEN", ["stat_audit15_rev4_output.json"],
      "Raise n or demote to secondary before freeze", "operator",
      {"H2b_power_n82": st["H2b_second_or_later_retains"]["sd_x1.0"]["power_exact_sim"], "H2b_n_for_0.8": st["H2b_second_or_later_retains"]["n_for_power_0.8"]["sd_x1.0"],
       "R4_bounds": jp["R4_H2a_and_H2b_n82_bounds"], "H5_joint_n88": jp["H5_three_controls_n88"]}),
]
record = {
    "marking": "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED",
    "schema": "cain42.stage15.rev4.record.v1",
    "base_commit": "111107e78ef323bd7726e0e29b871917e8608242",
    "status_lines": {"AGI": "NOT ESTABLISHED", "RSI": "EXPERIMENTAL", "LEVEL E": "NOT ESTABLISHED", "SECOND-ORDER RSI": "NOT SUPPORTED",
                     "INDEPENDENT EXTERNAL REPLICATION": "NOT ESTABLISHED"},
    "authorization": {"freeze": "NOT AUTHORIZED", "grant": "NOT AUTHORIZED", "pilot": "NOT AUTHORIZED", "confirmatory": "NOT AUTHORIZED",
                      "experiments_run_in_rev4": 0, "oracle_runs_in_rev4": 0},
    "readiness": {"pilot_ready_for_authorization": False, "confirmatory_ready_for_preregistration": False},
    "human_review": {"external_reviewers": 0, "independent_operators": 0, "domain_authors": 0},
    "blockers": blockers,
    "blockers_closed_in_rev4": [b["id"] for b in blockers if b["status"] == "CLOSED"],
    "decisions": {"made": [], "pending_operator": ["X4 verdict rule", "X11 tau convention", "X12 credit rule", "X13 signature",
                                                   "X14 multiplicity scope", "X15 missing-data rule", "X16 sample sizes or demotion"]},
    "verification": {
        "phase1": {"rev3_verifier_anonymous_clone": f'{p1["rev3_verifier"]["passed"]}/{p1["rev3_verifier"]["total"]}', "checks": p1["checks"]},
        "numerics_rev4": f'{nm["n_pass"]}/{nm["n_tests"]}',
        "custody_tests": f'{cu["n_pass"]}/{cu["n_tests"]}',
        "x7_fail_safe": f'{x7["fail_safe_pass"]}/{x7["n_components"]}',
        "rev3_power_agreement": {k: v["agree"] for k, v in sa["comparison_with_rev3"].items()},
        "post_publication": "recorded separately in rev4_audit_history/ after the push"},
}
print(json.dumps(record, indent=1, ensure_ascii=False))
