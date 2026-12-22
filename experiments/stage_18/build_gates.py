#!/usr/bin/env python3
"""Evaluates the 17 Stage 18 advancement gates from the evidence files (deterministic). Writes STAGE18_GATES.json/.md.
Criteria were fixed in this file before evaluation; a gate needing an outside party can never be PASSED by this script."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
MARK = "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED"
ST = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED"


def J(p):
    p = os.path.join(ROOT, p)
    return json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else None


base = J("experiments/stage_18/baseline/STAGE18_BASELINE_RECORD.json")
wf = J("experiments/stage_18/workflow_approval/WORKFLOW_SCENARIO_RESULTS.json")
f1 = J("experiments/stage_18/remediation/F1_rso1_rule_check_output.json")
ra, rb = J("experiments/stage_18/hda_reproduction/replay_run_A.json"), J("experiments/stage_18/hda_reproduction/replay_run_B.json")
reg = J("experiments/stage_18/remediation/REMEDIATION_REGISTER.json")
ta = J("experiments/stage_18/remediation/F3_TERMINOLOGY_AUDIT.json")
co = J("independent_audit/registry/corrections/stage13_freeze_manifest_correction.json")
cl = J("independent_audit/registry/claims.json")
ho = J("experiments/stage_18/hostile/HOSTILE_RESULTS.json")
bm = J("experiments/stage_18/benchmark/BENCHMARK_3_RUNS.json")
rv = J("experiments/stage_18/review/CANDIDATE_REGISTER.json")
resp = J("experiments/stage_18/review/REVIEWER_RESPONSES.json")
proto = os.path.isfile(os.path.join(ROOT, "experiments/stage_18/reproduction_protocol/INDEPENDENT_REPRODUCTION_PROTOCOL.md"))
pkg = os.path.isfile(os.path.join(ROOT, "experiments/stage_18/review/REVIEW_PACKAGE.md"))
disp = {f["id"]: f["disposition"] for f in (reg or {}).get("findings", [])}
ups = [c for c in (cl or {}).get("claims", []) if c.get("stage18_level_change", {}).get("to") == "L2" and c["stage18_level_change"]["from"] == "L1"]


def P(ok):
    return "PASSED" if ok else "OPEN"


G = [
    ("G01", "Timestamped baseline saved before any change", False, P(bool(base and base["files"])), "baseline/STAGE18_BASELINE_RECORD.json"),
    ("G02", "Single workflow-approval manifest, no embedded constants, all scenarios as expected under three validators", False,
     P(bool(wf) and wf["passed"] == wf["total"] >= 18), "workflow_approval/WORKFLOW_SCENARIO_RESULTS.json; verify18 constant search"),
    ("G03", "F1: RSI-SO-1 disposition follows the preregistered rule (rule unchanged)", False, P(bool(f1) and f1["stage18_disposition"] == "NOT SUPPORTED"), "remediation/F1_*"),
    ("G04", "F2: frozen-seed replay regenerates all published rows from two fresh clones", False,
     P(bool(ra and rb) and ra["result"] == rb["result"] == "IDENTICAL"), "hda_reproduction/replay_run_A/B.json (not independent)"),
    ("G05", "F2: HDA repository reproduction instructions corrected in that repository", True, "BLOCKED", "needs the HDA repository owner's written authorization; patch prepared"),
    ("G06", "F3: terminology register complete with proposed corrections", False, P(bool(ta) and ta["total"] == len(ta["rows"])), "remediation/F3_TERMINOLOGY_AUDIT.json"),
    ("G07", "F3: public wording corrected on main, HDA and mission READMEs", True, "BLOCKED", "needs the owner's explicit authorization for each repository"),
    ("G08", "F4: supplemental Stage 13 manifest record verified; original preserved", False, P(bool(co) and "RESOLVED" in disp.get("F4", "")), "registry/corrections; kit C03"),
    ("G09", "F5: L1->L2 only where raw-data recalculation succeeded (kit C21)", False, P(len(ups) == 5 and all("C21" in c["independent_checks"] for c in ups)), "registry/claims.json; kit C21"),
    ("G10", "Auditor hardening suite passes; historical 15/15 negative controls kept", False, P(bool(ho) and ho["passed"] == ho["total"] >= 13), "hostile/HOSTILE_RESULTS.json"),
    ("G11", "Outsider benchmark: 3 fresh anonymous runs from GitHub with identical results", False,
     P(bool(bm) and bm["runs"] == 3 and bm["identical_results"]) if bm else "PENDING", "benchmark/BENCHMARK_3_RUNS.json (run after publication)"),
    ("G12", "Independent reproduction protocol published", False, P(proto), "reproduction_protocol/INDEPENDENT_REPRODUCTION_PROTOCOL.md"),
    ("G13", "Review package published; candidate register, contact log and responses empty", False,
     P(pkg and bool(rv) and rv["candidates"] == [] and rv["contacts"] == [] and bool(resp) and resp["responses"] == []), "review/"),
    ("G14", "An organisationally independent reviewer is recruited", True, "BLOCKED", "NO INDEPENDENT REVIEWER RECRUITED. Contacting anyone needs explicit authorization"),
    ("G15", "Any claim independently reproduced (L3)", True, "OPEN", "needs an independent party; none exists"),
    ("G16", "Any claim independently replicated (L4)", True, "OPEN", "NO INDEPENDENT EXTERNAL REPLICATION COMPLETED."),
    ("G17", "Public status unchanged; no claim above L2; no AGI/RSI/Level E/second-order upgrade", False,
     P(bool(cl) and all(c["level_v2"] in ("L1", "L2") for c in cl["claims"])), "registry; verify18 status checks"),
]
gates = [{"id": i, "gate": t, "needs_outside_party": o, "status": s if not (o and s == "PASSED") else "OPEN", "evidence": e} for i, t, o, s, e in G]
counts = {k: sum(g["status"] == k for g in gates) for k in ("PASSED", "PENDING", "OPEN", "BLOCKED")}
advance = all(g["status"] == "PASSED" for g in gates)
out = {"marking": MARK, "status_line": ST, "gates": gates, "counts": counts,
       "stage_advancement": "NOT ADVANCED: gates needing outside parties or authorization are not passed" if not advance else "all gates passed"}
json.dump(out, open(os.path.join(HERE, "STAGE18_GATES.json"), "w"), indent=1, ensure_ascii=False)
L = ["# Stage 18 advancement gates", "", MARK, "", ST, "", "Generated by `build_gates.py` from the evidence files. " + out["stage_advancement"] + ".", "",
     "Counts: " + ", ".join(f"{k} {v}" for k, v in counts.items()) + ".", "", "| Gate | Needs outside party | Status | Evidence |", "|---|---|---|---|"]
L += [f"| {g['id']} {g['gate']} | {'yes' if g['needs_outside_party'] else 'no'} | **{g['status']}** | {g['evidence']} |" for g in gates]
open(os.path.join(HERE, "STAGE18_GATES.md"), "w").write("\n".join(L) + "\n")
print("ok", counts)
