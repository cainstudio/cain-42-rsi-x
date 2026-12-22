"""Closure matrix in five words, derived mechanically from the closure report. No status can be typed in by hand.
usage: matrix20.py CLOSURE.json RESULTS.json CHECKS.json OUT_PREFIX
VERIFIED: every registered condition of the criterion passed (internal evidence). PARTIAL: some did, or the effect is real but below the smallest effect of interest.
FAILED: tested, not met. OPEN: not tested or not evaluable yet. NOT TESTABLE: cannot be answered by this design."""
import json, sys; from pathlib import Path
def word(d, names):
    s = [str(d.get(n, "NOT EVALUABLE")) for n in names]
    if all(x == "SUPPORTED" for x in s): return "VERIFIED"
    if any(x.startswith("SUPPORTED") for x in s): return "PARTIAL"
    return "OPEN" if any(x == "NOT EVALUABLE" for x in s) else "FAILED"
def grade(x): return {"SUPPORTED": "VERIFIED", "PARTIALLY SUPPORTED": "PARTIAL", "NOT SUPPORTED": "FAILED", "PASS": "VERIFIED", "FAIL": "FAILED", "QUALIFIED": "VERIFIED", "NOT QUALIFIED": "FAILED", "PARTIAL": "PARTIAL"}.get(str(x), "VERIFIED" if str(x).startswith("SUPPORTED (INTERNAL") else "FAILED" if x == "NOT ESTABLISHED" else "OPEN")
def matrix(Z, R, K):
    a_ = R["contrasts"]["NULL AA-A"].get("ci99"); d = R["decisions"] if a_ and a_[0] <= 0 <= a_[1] else {n: "NOT SUPPORTED (A/A control not quiet)" for n in R["decisions"]}; v = Z["verdicts"]; t = Z["transitions"]; yes = lambda x: "VERIFIED" if x else "FAILED"; M = []
    add = lambda c, s, e: M.append({"criterion": c, "status": s, "owner_class": {"VERIFIED": "PASS", "PARTIAL": "PARTIAL", "FAILED": "FAIL", "OPEN": "NOT TESTED", "NOT TESTABLE": "BLOCKED"}[s], "evidence": e})
    add("Statistical qualification", grade(v["statistical_qualification"]), "results/qualification/QUALIFICATION_MATRIX.json")
    add("Limitation recorded before each test", yes(K["limitation_recorded_before_experiment"]), "training ledgers")
    add("Frozen protocol followed", yes(K["protocol_followed"]), "checks: protocol_followed")
    add("Invention by the engine", grade(v["invention"]), "ABL library, ABL scrambled, novelty rule in two implementations")
    add("Better than G0 (P1)", word(d, ["P1"]), "P1"); add("Better than compute-matched B (P2)", word(d, ["P2"]), "P2"); add("Better than the tuned fixed baselines H, H2, H3", word(d, ["C-H", "C-H2", "C-H3"]), "C-H, C-H2, C-H3")
    add("Causal contribution of inherited edits", grade(v["causal_attribution"]), "ABL tests"); add("Causal inheritance across generations", grade(v["functional_inheritance"]), "ABL and G tests")
    for n in [x for x in d if x.startswith("MECH ")]: add("Mechanism: " + n[5:], word(d, [n]), n)
    add("Second-order improvement (P3 and its conditions)", "VERIFIED" if v["second_order_improvement"].startswith("SUPPORTED") else "FAILED" if d.get("P3") != "NOT EVALUABLE" else "OPEN", "P1, P2, C-H, P3, 4% minimum, C-FD")
    add("Better than a hand-set fixed controller", word(d, ["C-FT"]), "C-FT"); add("Final improver makes better improvers than the halfway one", word(d, ["TS-TM"]), "TS-TM"); add("Halfway improver makes better improvers than G0", word(d, ["TM-T0"]), "TM-T0"); add("From an evolved improver, halfway improver makes a better next one than G0", word(d, ["N4-N0"]), "N4-N0"); add("From an evolved improver, final improver makes a better next one than the halfway one", word(d, ["N8-N4"]), "N8-N4")
    add("Sustained compounding", "VERIFIED" if v["sustained_compounding"].startswith("SUPPORTED") else "FAILED", "QUARTER 1-4, TM-T0, TS-TM, N4-N0, N8-N4, P1, P2, C-H, C-H2, C-H3"); add("Repeated cycle", grade(v["repeated_cycle"]), "LATE, later generations, TM-T0, TS-TM, N4-N0, N8-N4")
    add("Held-out transfer, shifted synthetic families", grade(v["generalization"]), "T2, T3, T4"); add("Held-out transfer, different synthetic problems", grade(v["transfer"]), "T5"); add("Real-world transfer", "NOT TESTABLE", "no real-world tasks in this design")
    add("Recalculation by a second implementation", grade(v["independent_recalculation"]), "recalc shards"); add("Re-execution from seeds", grade(v["re_execution"]), "reproduce19.py"); add("Evidence integrity", grade(v["evidence_integrity"]), "hash chains")
    add("Independent external replication", "OPEN", "needs an unrelated party; 0 received"); add("Priority review for any 'first' claim", "OPEN", "not done; no such claim is made")
    need = [m for m in M if not m["criterion"].startswith(("Mechanism: ", "Priority review", "Real-world"))]; left = [m["criterion"] for m in need if m["status"] != "VERIFIED"]; ext = "Independent external replication"          # single mechanisms may fail without breaking the loop; the owner requires external replication for full closure (2026-12-22)
    full = "CLOSED" if Z["overall"] == "INTERNAL CRITERIA MET" and not left else "INTERNAL CRITERIA MET, AWAITING EXTERNAL REPLICATION" if Z["overall"] == "INTERNAL CRITERIA MET" and left == [ext] else "NOT CLOSED"
    return {"full_closure": full, "unmet_for_full_closure": left, "internal_loop_verdict": Z["overall"], "transitions_met": sum(t.values()), "transitions_total": len(t), "missing_transitions": Z["missing_transitions"], "matrix": M, "public_status": Z["public_status_unchanged"]}
if __name__ == "__main__":
    z = matrix(*(json.loads(Path(p).read_text()) for p in sys.argv[1:4])); Path(sys.argv[4] + ".json").write_text(json.dumps(z, indent=1))
    L = ["# Closure matrix", "", f"RSI-X loop: **{z['full_closure']}**", "", f"Internal loop verdict: {z['internal_loop_verdict']}, {z['transitions_met']} of {z['transitions_total']} transitions met. Computed by `matrix20.py`; internal evidence only.", "", "Unmet for full closure: " + ("; ".join(z["unmet_for_full_closure"]) or "none"), "", "| Criterion | Status | Evidence |", "|---|---|---|"] + [f"| {m['criterion']} | {m['status']} | {m['evidence']} |" for m in z["matrix"]] + [""] + ["- " + s for s in z["public_status"]]
    Path(sys.argv[4] + ".md").write_text("\n".join(L) + "\n"); print("\n".join(L))
