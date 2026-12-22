"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 16: build the blocker-to-evidence traceability matrix (JSON + Markdown) from one table.
Usage: python3 -I -B build_traceability16.py   (writes BLOCKER_TRACEABILITY_MATRIX.json and .md next to this file)
Statuses are copied from the verified rev4 record; this script does not decide or change any status."""
import json, os, sys
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
REC = os.path.join(HERE, "../stage_15_proposal/rev4/STAGE15_REV4_RECORD.json")
R4 = "experiments/stage_15_proposal/rev4/"
R5 = "experiments/stage_15_proposal/rev5_handoff/"
EXACT = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED"
GATES = {"G1": "before pilot authorization", "G2": "before preregistration", "G3": "before confirmatory execution", "G∞": "cannot be resolved within the current budget"}
# id: (gate, evidence for status, responsible role, inputs and authorization, acceptance test, consequence if unresolved, code alone?)
T = {
 "X1": ("G3", R4 + "STAGE15_SEALED_DOMAIN_CUSTODY.md §4 (31/31 with a synthetic domain only) and §6 (what would close X1; no real domain generated)",
        "independent domain author + operator (custodian)", "domain author recruited; operator-controlled host; operator authorization to generate",
        "sets A and B exist on the operator host; salted commitments published; custody ledger signatures verify; canary and copy leak scans of the development tree clean; no development process can read the files (OS-UID test)",
        "no transfer claim (R2T, R5) possible; Parts II-T and III cannot run", False),
 "X2": ("G1", R5 + "STAGE15_INDEPENDENT_OPERATOR_DECISION_DOCKET.md (decision log: none identified)",
        "project owner (recruits); the operator", "a qualifying person; conflict statement; key generated off the development system",
        "operator's conflict statement and public key published; a test statement signed by that key verifies; independence accepted in writing",
        "no decision D1–D9 can be made; nothing can be authorized", False),
 "X3": ("G1", R5 + "STAGE15_EXTERNAL_REVIEW_QUESTIONS.md (review record: no external review has taken place)",
        "project owner (recruits); external reviewer", "reviewer recruited (experiments/stage_16_review/reviewer_recruitment/); disclosure form",
        "a written review answering Q1–Q14 from a reviewer whose disclosure the operator accepted, published unedited with the authors' response and the dissent register",
        "operator decisions would be made without independent criticism; the design stays an internal product", False),
 "X4": ("G2", R4 + "STAGE15_DECISION_RULE_COMPARISON.md", "operator (decides), reviewer (Q4 advises)", "external review; operator onboarded",
        "signed D1 record; preregistration text and public wording match the chosen rule", "the meaning of any SUPPORTED verdict is undefined; preregistration cannot be frozen", False),
 "X5": ("G2", R4 + "STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md §1 (SDs re-derived from Stage 14 only)", "operator (authorizes pilot); analysts",
        "authorized pilot (D8), 10.31 M runs", "pilot SDs estimated from ≥ 40 replicates; n recomputed by the frozen rule, upward only; recomputation published",
        "sample sizes rest on proxy variances; actual power unknown", False),
 "X6": ("G2", R4 + "STAGE15_GATE_CALIBRATION_PROTOCOL.md; gate_calibration15_rev4_output.json", "operator (authorizes); analysts",
        "authorized calibration runs (part of pilot budget); X7 null generators",
        "calibration under the protocol: the clustered-null acceptance bound shows false-retain rate ≤ 5% at the prespecified confidence; record published",
        "every retain-based endpoint in Parts I–III is uninterpretable", False),
 "X7": ("G1", R4 + "test_x7_contracts15.py output: fail-safe 12/12, implemented 0/12", "implementers, under separate authorization to write code",
        "authorization to implement (code only, no runs)", "all 12 contract tests pass with real implementations; synthetic-fixture validation; A/A identity on fixtures",
        "pilot cannot run", True),
 "X8": ("G∞", R4 + "STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md §8 (H8 power 0.321; 361 donors for 0.8)", "operator + project owner (budget); reviewer (Q11: validity)",
        "≈ +96 M runs and a redesign approved by operator after review", "a design that the reviewer judges a valid two-hop test, powered ≥ 0.8, authorized and funded",
        "no second-order (R6) claim possible from Stage 15 under any outcome", False),
 "X9": ("G2", R4 + "STAGE15_BLOCKER_REGISTER.md (seed twins in 2 of 8 cells)", "operator (decides), reviewer (Q8)", "decision; optional +1.9 M runs",
        "signed decision either accepting 2-cell twins with stated limitation or authorizing twins in all cells", "A/A noise estimated in only two cells", False),
 "X10": ("G1", R4 + "STAGE15_PILOT_PROTOCOL.md; experiments/stage_15_proposal/rev3/05_RESOURCE_BUDGET.md", "project owner + operator", "budget ceiling",
         "signed budget authorization for the pilot (10.31 M) and, separately, a confirmatory tier", "nothing can run", False),
 "X11": ("G2", R4 + "STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md §1", "operator (decides), reviewer (Q3)", "external review; decided jointly with X12",
         "signed D2 record dated before any Stage 15 donor state is measured", "Part III testability depends on an arbitrary convention", False),
 "X12": ("G2", R4 + "STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md §2", "operator (decides), reviewer (Q3/Q10)", "external review; compute estimate if causal credit",
         "signed D3 record; if causal credit, implemented and validated under X7 rules", "learning may be under-counted, biasing toward 'nothing learned'", False),
 "X13": ("G2", R4 + "STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md §3; signature15_rev4_output.json", "operator (decides), reviewer (Q9)", "external review",
         "signed D4 record; chosen signature's false-match and false-separation rates on the 762 Stage 13 primitives published", "U-vs-V (H4a) comparison confounded", False),
 "X14": ("G2", R4 + "STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md §4", "operator (decides), reviewer (Q6)", "external review; sample-size recomputation if α split",
         "signed D5 record; SAP text and every public claim state the error-control scope actually delivered", "programme-wide error control is overstated", False),
 "X15": ("G1", R4 + "STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md §5", "operator (decides), reviewer (Q7)", "external review",
         "signed D6 record before the pilot; pilot integrity criteria reference it", "small attrition can decide verdicts", False),
 "X16": ("G1", R4 + "STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md §2", "operator (decides), project owner (budget)", "external review; budget",
         "signed D7 record; recomputed power ≥ 0.8 for every remaining confirmatory hypothesis, or hypotheses demoted in the prereg", "R4 and R2T likely inconclusive even if true", False),
}
rec = json.load(open(REC))
status = {b["id"]: b["status"] for b in rec["blockers"]}
names = {b["id"]: b.get("title") or b.get("blocker") or b.get("name", "") for b in rec["blockers"]}
assert set(T) == set(status) == {f"X{i}" for i in range(1, 17)}
rows = [{"id": k, "blocker": names[k], "status": status[k], "status_evidence": v[1], "responsible": v[2], "gate": v[0], "gate_meaning": GATES[v[0]],
         "inputs_and_authorization": v[3], "acceptance_test": v[4], "if_unresolved": v[5], "solvable_by_code_alone": v[6]}
        for k, v in sorted(T.items(), key=lambda kv: int(kv[0][1:]))]
out = {"marking": "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED", "source_record": "experiments/stage_15_proposal/rev4/STAGE15_REV4_RECORD.json @ 884c80c",
       "roadmap": "experiments/stage_15_proposal/rev5_handoff/STAGE15_CORRECTIVE_ACTION_ROADMAP.md @ e96baed", "blockers": rows}
json.dump(out, open(os.path.join(HERE, "BLOCKER_TRACEABILITY_MATRIX.json"), "w"), indent=1, ensure_ascii=False)
md = ["# CAIN-42 Stage 15 blockers: traceability matrix", "", "**REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.**", "", EXACT, "",
      "Status words: **VERIFIED** · **PROPOSED** · **OPEN** · **NOT TESTABLE** · **NOT AUTHORIZED**.", "",
      "Generated by `build_traceability16.py` from the verified rev4 record (`experiments/stage_15_proposal/rev4/STAGE15_REV4_RECORD.json`, commit `884c80c`). "
      "Gates are those of the rev5 roadmap at `e96baed`, unchanged. Statuses are copied, not decided here. Nothing in this matrix is resolved; "
      "the acceptance tests describe what a *future* resolution must show. **Only X7 can be closed by code**, and only after separate authorization to write it.", "",
      "Gates: " + "; ".join(f"**{g}** {m}" for g, m in GATES.items()) + ".", "",
      "| ID | Blocker | Status | Evidence for status | Responsible | Gate | Inputs and authorization | Acceptance test | If unresolved | Code alone? |",
      "|---|---|---|---|---|---|---|---|---|---|"]
for r in rows:
    md.append(f"| {r['id']} | {r['blocker']} | **{r['status']}** | `{r['status_evidence'].split(' ')[0].rstrip(';,')}`{r['status_evidence'].split(' ')[0][len(r['status_evidence'].split(' ')[0].rstrip(';,')):]} {' '.join(r['status_evidence'].split(' ')[1:])} | {r['responsible']} | {r['gate']} | "
              f"{r['inputs_and_authorization']} | {r['acceptance_test']} | {r['if_unresolved']} | {'yes, after authorization' if r['solvable_by_code_alone'] else 'no'} |")
md += ["", "By gate: " + "; ".join(f"{g}: " + ", ".join(r["id"] for r in rows if r["gate"] == g) for g in GATES) + ".", "",
       "**X8 is NOT TESTABLE within the current budget. Stage 15 cannot establish second-order RSI.**", "", EXACT, ""]
open(os.path.join(HERE, "BLOCKER_TRACEABILITY_MATRIX.md"), "w").write("\n".join(md))
print("ok", len(rows))
