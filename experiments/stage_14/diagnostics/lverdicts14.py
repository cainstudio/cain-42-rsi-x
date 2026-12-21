#!/usr/bin/env python3
"""Stage 14: L1-L3 library verdicts from D14L_CF_ANALYSIS.json (EXPLORATORY).
Committed BEFORE any aggregate counterfactual result was seen. Disclosure: two progress-log lines (C_EMPTY replicates 7 and 8,
raw retain counts 3 and 1) had been seen; nothing else.
Operationalises DIAGNOSTIC_ANALYSIS_PLAN.md ("Library question"); does not change it.
  Primary outcome: confirmed retains per lineage ("confirmed"); secondary: confirmed second-or-later cycles ("confirmed_2plus").
  Paired 95% bootstrap CIs from analyze14_cf.py: D1 = C_REPRO - C_SCR, D2 = C_REPRO - C_EMPTY, D3 = C_SCR - C_EMPTY.
  '>'  : CI lower bound > 0.          '<' : CI upper bound < 0.
  '~=' : CI inside [-0.3, +0.3] (the plan's stated resolution limit: 0.3 cycles per lineage).
  'undetermined': CI includes 0 but extends beyond +/-0.3.
  L1 SUPPORTED if D1 > and D2 >; REJECTED if D1 < or D1 ~= or D2 < or D2 ~=; else UNRESOLVED.
  L2 SUPPORTED if D1 ~= and D2 > and D3 >; REJECTED if D2 < or D2 ~= or D3 < or D3 ~= or D1 >; else UNRESOLVED.
  L3 SUPPORTED if D1, D2, D3 all ~=; REJECTED if any of D1, D2, D3 is > or <; else UNRESOLVED.
  'Scrambled placebo must not receive credit merely for being embedded': L2 can only be SUPPORTED by confirmed (independently
  scored) outcomes, never by raw retains or primitive usage.
Usage: python3 -I lverdicts14.py D14L_CF_ANALYSIS.json OUT_JSON"""
import json
import sys
from pathlib import Path

R = json.loads(Path(sys.argv[1]).read_text()); OUT = Path(sys.argv[2]); M = 0.3


def rel(ci):
    lo, hi = ci
    if lo > 0:
        return ">"
    if hi < 0:
        return "<"
    if lo >= -M and hi <= M:
        return "~="
    return "undetermined"


def verdicts(key):
    P = R["paired_differences"]
    d = {n: P[p][key]["ci95"] for n, p in (("D1", "C_REPRO-C_SCR"), ("D2", "C_REPRO-C_EMPTY"), ("D3", "C_SCR-C_EMPTY"))}
    r = {n: rel(c) for n, c in d.items()}
    L1 = "SUPPORTED" if r["D1"] == ">" and r["D2"] == ">" else ("REJECTED" if r["D1"] in ("<", "~=") or r["D2"] in ("<", "~=") else "UNRESOLVED")
    L2 = "SUPPORTED" if r["D1"] == "~=" and r["D2"] == ">" and r["D3"] == ">" else ("REJECTED" if r["D2"] in ("<", "~=") or r["D3"] in ("<", "~=") or r["D1"] == ">" else "UNRESOLVED")
    L3 = "SUPPORTED" if all(v == "~=" for v in r.values()) else ("REJECTED" if any(v in (">", "<") for v in r.values()) else "UNRESOLVED")
    return {"ci95": d, "means": {n: R["paired_differences"][p][key]["mean_diff"] for n, p in (("D1", "C_REPRO-C_SCR"), ("D2", "C_REPRO-C_EMPTY"), ("D3", "C_SCR-C_EMPTY"))},
            "relations": r, "L1": L1, "L2": L2, "L3": L3,
            "n_used": {p: R["paired_differences"][p]["replicates_used"] for p in R["paired_differences"]}}


assert R.get("complete") is True, "L verdicts require the complete 96-lineage dataset"
res = {"exploratory": True, "margin": M, "primary_confirmed_retains": verdicts("confirmed"), "secondary_confirmed_2plus": verdicts("confirmed_2plus")}
OUT.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n")
print(json.dumps({k: {x: res[k][x] for x in ("L1", "L2", "L3", "relations")} for k in ("primary_confirmed_retains", "secondary_confirmed_2plus")}, indent=1))
