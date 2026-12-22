"""Preregistered mapping from results to verdicts. Bound by hash in the grant, so it cannot change after the outcomes are known.
usage: closure19.py RESULTS.json QUALIFICATION_MATRIX.json CHECKS.json OUT_PREFIX
CHECKS.json holds pass/fail of procedures that are not contrasts: recalculation, reproduction, integrity, publication."""
import json, sys; from pathlib import Path
OK = "SUPPORTED"
def verdicts(R, Q, K):
    d = R["decisions"]; c = R["contrasts"]; ok = lambda n: d.get(n) == OK; small = lambda n: str(d.get(n)).startswith("SUPPORTED,")
    grade = lambda full, part: "SUPPORTED" if full else "PARTIALLY SUPPORTED" if part else "NOT SUPPORTED"
    band = ["T:T2_size", "T:T3_budget", "T:T4_reward"]; far = "T:T5_far"; abl = ["ABL " + g for g in ("proposal", "vocab", "alloc", "gate", "rule", "library")]
    ctrl = c["NULL AA-A"]["ci99"][0] <= 0 <= c["NULL AA-A"]["ci99"][1]; steps = [f"G{i}-G{i-1}" for i in range(1, 9)]; later = [s for s in steps[1:] if ok(s) or small(s)]
    v = {}
    v["statistical_qualification"] = Q["verdict"]
    v["first_order_improvement"] = grade(ctrl and c["P1"]["mean_b"] > 0 and K["first_order_g0_gain_ci99_above_0"], False)            # does G0 improve solvers at all, on held-out families
    v["improver_improvement_equal_deployment_compute"] = grade(ok("P1") and ok("C-H") and ctrl, ok("P1") or small("P1"))                                      # C vs G0
    v["invention"] = grade(ok("ABL library") and ok("ABL scrambled") and K["engine_generated_motif_in_final_genomes"], ok("ABL library") or small("ABL library") or ok("ABL rule") or small("ABL rule"))
    v["causal_attribution"] = grade(any(ok(a) for a in abl) and (ok("ABL scrambled") or small("ABL scrambled")), any(ok(a) or small(a) for a in abl))
    v["held_out_performance"] = grade(ok("P1") and ctrl, small("P1"))
    v["generalization"] = grade(all(ok(b) for b in band), any(ok(b) or small(b) for b in band))          # shifted size, budget and reward structure
    v["transfer"] = grade(ok(far), small(far))                                                                # different problems: bin packing, job dispatch
    v["functional_inheritance"] = grade(any(ok(a) for a in abl) and bool(later), any(ok(a) or small(a) for a in abl))              # an inherited component matters in the last generation AND a later generation adds to it
    p3 = ok("P3") and c["P3"].get("diff", 0) >= .04 * c["P1"]["mean_b"] and ok("C-FD")          # also at least 4% of G0's mean gain, and better than a randomly drifting controller
    v["second_order_scope"] = "not applicable" if not p3 else "beats a hand-tuned fixed improver" if ok("C-FT") else "tuned itself past its own starting point, NOT past a hand-tuned fixed improver"
    v["transplant_test"] = d.get("TS-T0"); v["original_budget_check"] = d.get("Cx4-Ex4")          # secondary: they cannot rescue a failed P3
    v["second_order_improvement"] = "SUPPORTED (INTERNAL, NOT EXTERNALLY REPLICATED)" if ctrl and ok("P1") and ok("P2") and ok("C-H") and p3 else "NOT ESTABLISHED"          # no partial label: a failed primary criterion stays failed
    v["second_order_primary_test_P3"] = d.get("P3"); v["compute_matching"] = f"MATCHED IN SOLVER RUNS; C uses {R['compute']['C']['ops_per_lineage_relative_to_G0']:.3f} x the node operations of G0, {R['compute']['C']['ops_per_lineage_relative_to_G0'] / R['compute']['E']['ops_per_lineage_relative_to_G0']:.3f} x those of the frozen-control improver"
    v["repeated_cycle"] = grade(ok("LATE") and len(later) >= 1, small("LATE") or bool(later))
    v["independent_recalculation"] = "PASS" if K["recalculation"] else "FAIL"; v["re_execution"] = "PASS" if K["reproduction"] else "FAIL"; v["independent_external_replication"] = "NOT ESTABLISHED"          # constant: nothing inside this project can change it
    v["evidence_integrity"] = "PASS" if K["integrity"] else "FAIL"; v["github_publication"] = "VERIFIED" if K.get("publication") else "PENDING"
    T = {"1 limitation": K["limitation_recorded_before_experiment"], "2 invention": v["invention"] == OK, "3 test (frozen, controlled)": K["protocol_followed"] and ctrl and Q["verdict"] == "QUALIFIED", "4 validated improvement": v["improver_improvement_equal_deployment_compute"] == OK,
         "5 transfer (shifted families and different problems)": v["generalization"] == OK and v["transfer"] == OK, "6 functional inheritance": v["functional_inheritance"] == OK, "7 improved improver beats equal compute without improver search": ok("P2"), "8 improved improver improves improvement better (self vs frozen)": p3, "9 repeat in later generations": v["repeated_cycle"] == OK}
    n = sum(map(bool, T.values())); core = ("3 test (frozen, controlled)", "4 validated improvement", "6 functional inheritance", "8 improved improver improves improvement better (self vs frozen)")
    sound = K["recalculation"] and K["reproduction"] and K["integrity"]          # without these no outcome above NOT CLOSED exists
    overall = "CLOSED" if n == len(T) and sound else "PARTIALLY CLOSED" if sound and all(T[k] for k in core) else "NOT CLOSED"          # a missing essential recursive step cannot be outvoted
    return {"verdicts": v, "transitions": {k: bool(x) for k, x in T.items()}, "missing_transitions": [k for k, x in T.items() if not x], "overall": overall, "public_status_unchanged": ["AGI: NOT ESTABLISHED", "RSI: EXPERIMENTAL", "LEVEL E: NOT ESTABLISHED", "SECOND-ORDER RSI: NOT SUPPORTED", "INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED"]}
if __name__ == "__main__":
    R, Q, K = (json.loads(Path(p).read_text()) for p in sys.argv[1:4]); z = verdicts(R, Q, K); Path(sys.argv[4] + ".json").write_text(json.dumps(z, indent=1))
    L = ["# Stage 19 closure report", "", f"## Overall: **{z['overall']}**", "", "Computed by `closure19.py` from the results; the rules were frozen before any held-out outcome existed.", "", "| Verdict | Result |", "|---|---|"] + [f"| {k.replace('_', ' ')} | {x} |" for k, x in z["verdicts"].items()] + ["", "## Loop transitions", "", "| Transition | Demonstrated |", "|---|---|"] + [f"| {k} | {'yes' if x else '**NO**'} |" for k, x in z["transitions"].items()] + ["", "## Public status (unchanged)", ""] + ["- " + s for s in z["public_status_unchanged"]]
    Path(sys.argv[4] + ".md").write_text("\n".join(L) + "\n"); print("\n".join(L))
