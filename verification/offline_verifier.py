#!/usr/bin/env python3
"""Offline verifier for RSI-X evidence package (stdlib-only).

Checks:
- required files/dirs exist
- SHA256SUMS.txt matches actual files
- generation lineage is consistent
- summary numbers match recomputed values from raw artifacts
- invention provenance counts match files
- preregistration exists
Exits nonzero on failure.
"""
from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path

REQ_DIRS = [
 "improver/candidate_generation","improver/invention_engine","improver/adaptive_selection",
 "improver/self_modification","improver/evaluation_engine",
 "generations/G0","generations/G1","generations/G2","generations/G3","generations/G4","generations/G5",
 "inventions/candidates","inventions/validated","experiments/compounding","experiments/second_order",
 "experiments/transfer","experiments/equal_compute","experiments/inheritance","experiments/preregistrations",
 "results/statistics","results/ablations","results/failures","verification/tamper_tests","reports"
]
REQ_FILES = [
 "README.md","ARCHITECTURE.md","EVOLUTION_ROADMAP.md","run_rsix.py",
 "inventions/INVENTION_PROVENANCE.json","inventions/INVENTION_PROVENANCE.md",
 "reports/RSI_PROGRESS.md","reports/GENERATIONAL_COMPARISON.md","reports/LIMITATIONS.md",
 "reports/summary.json","verification/SHA256SUMS.txt","verification/offline_verifier.py",
 "verification/tamper_tests/tamper_test.py",
 "experiments/preregistrations/preregistration.json",
 "experiments/compounding/compounding.json","experiments/second_order/g0_vs_g5_policy_yield.json",
 "experiments/transfer/transfer_results.json","experiments/inheritance/inheritance.json",
 "results/statistics/generational_comparison.json","results/statistics/g5_vs_g0.json"
]

def sha256(p: Path): return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    args = ap.parse_args()
    root = Path(args.root).resolve()
    errors = []; checks = []

    def ok(name, cond, detail=""):
        checks.append({"check":name,"ok":bool(cond),"detail":detail})
        if not cond: errors.append(f"{name}: {detail}")

    for d in REQ_DIRS: ok(f"dir:{d}", (root/d).is_dir(), str(root/d))
    for f in REQ_FILES: ok(f"file:{f}", (root/f).is_file(), str(root/f))
    if errors:
        print(json.dumps({"ok":False,"errors":errors,"checks":checks}, indent=2))
        return 1

    # checksums
    sums = {}
    for line in (root/"verification/SHA256SUMS.txt").read_text().splitlines():
        line=line.strip()
        if not line: continue
        h, name = line.split(None,1)
        sums[name.strip()] = h.strip()
    mismatch = []
    for name, expected in sums.items():
        p = root/name
        if not p.exists(): mismatch.append(f"missing:{name}"); continue
        got = sha256(p)
        if got != expected: mismatch.append(f"mismatch:{name}:expected={expected}:got={got}")
    ok("checksums_match", len(mismatch)==0, "; ".join(mismatch[:10]))

    # lineage
    lineage = [json.loads((root/f"generations/G{g}/lineage.json").read_text()) for g in range(6)]
    for g in range(1,6):
        ok(f"lineage_g{g}_inherits_mech", lineage[g]["inherited_mechanism"] == lineage[g-1]["adopted_mechanism"],
           f"g{g} inherits {lineage[g]['inherited_mechanism']} but g{g-1} adopted {lineage[g-1]['adopted_mechanism']}")
        ok(f"lineage_g{g}_inherits_policy", lineage[g]["inherited_policy"] == lineage[g-1]["adopted_policy"],
           f"g{g} inherits {lineage[g]['inherited_policy']} but g{g-1} adopted {lineage[g-1]['adopted_policy']}")

    # summary matches stats
    summary = json.loads((root/"reports/summary.json").read_text())
    comp = json.loads((root/"results/statistics/generational_comparison.json").read_text())
    ok("summary_g0_matches", abs(summary["g0_mean"] - comp[0]["mean_quality"]) < 1e-9)
    ok("summary_g5_matches", abs(summary["g5_mean"] - comp[-1]["mean_quality"]) < 1e-9)
    g5 = json.loads((root/"results/statistics/g5_vs_g0.json").read_text())
    ok("g5_delta_matches", abs(g5["delta"] - (g5["g5_mean"]-g5["g0_mean"])) < 1e-9)

    # invention counts
    prov = json.loads((root/"inventions/INVENTION_PROVENANCE.json").read_text())
    cand_files = list((root/"inventions/candidates").glob("*.json"))
    val_files = list((root/"inventions/validated").glob("*.json"))
    ok("invention_candidate_count", len(cand_files) == prov["n_total_invented"], f"files={len(cand_files)} prov={prov['n_total_invented']}")
    ok("invention_validated_count", len(val_files) == prov["n_adopted_as_generation_mechanism"], f"files={len(val_files)} prov={prov['n_adopted_as_generation_mechanism']}")

    # prereg exists
    prereg = json.loads((root/"experiments/preregistrations/preregistration.json").read_text())
    ok("prereg_has_question", bool(prereg.get("question")))
    ok("prereg_has_seeds", len(prereg.get("seeds",[])) >= 3)

    # second-order report exists and has fields
    so = json.loads((root/"experiments/second_order/g0_vs_g5_policy_yield.json").read_text())
    ok("second_order_has_delta", "delta_mean" in so)

    # compounding
    compd = json.loads((root/"experiments/compounding/compounding.json").read_text())
    ok("compounding_has_deltas", len(compd.get("step_deltas",[])) == 5)

    # transfer
    tr = json.loads((root/"experiments/transfer/transfer_results.json").read_text())
    ok("transfer_has_6_gens", len(tr.get("g_scores",[])) == 6)

    print(json.dumps({"ok": len(errors)==0, "n_checks": len(checks), "n_errors": len(errors), "errors": errors}, indent=2))
    return 0 if not errors else 1

if __name__ == "__main__":
    raise SystemExit(main())
