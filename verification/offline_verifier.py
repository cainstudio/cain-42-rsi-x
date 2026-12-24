#!/usr/bin/env python3
"""Offline verifier for RSI-X evidence package (stdlib-only).

Checks:
- required files/dirs exist
- SHA256SUMS.txt matches actual files
- generation lineage is consistent
- summary numbers match recomputed values from raw artifacts
- invention provenance counts match files
- preregistration exists
- parent, policy and mechanism of all eleven generations agree (verify_release.check_generation)
- published statistics follow from the per-seed values
- both campaigns, run again, write the same files (reexecute.py; skip with --no-rerun)
Exits nonzero on failure.

SHA256SUMS.txt is in the same folder as the files it lists, so anyone who changes a file can also change the list. By
itself it only catches accidents. Use --manifest-sha256 with a digest you got elsewhere to tie the files to a release.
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
    ap.add_argument("--no-rerun", action="store_true", help="read files only; reports CONSISTENT, not REPRODUCED")
    ap.add_argument("--manifest-sha256", help="digest of verification/SHA256SUMS.txt from a source you trust")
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

    # lineage: G0..G10, every parent link and adopted snapshot
    sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.dont_write_bytecode = True
    import verify_release as VR
    before = None
    for g in range(VR.GENERATION_COUNT):
        try:
            L = [VR.load_json(root/f"generations/G{g}/{n}.json") for n in VR.SNAPSHOTS]
            VR.check_generation(g, *L, before); before = (L[0], L[2]); ok(f"lineage_g{g}", True)
        except (OSError, ValueError, KeyError, TypeError) as e:
            ok(f"lineage_g{g}", False, str(e)); break

    # published statistics follow from the per-seed values
    near = lambda x, y: isinstance(x, (int, float)) and abs(x - y) < 1e-9
    avg = lambda xs: sum(xs) / len(xs)
    for name in ("generational_comparison.json", "generational_comparison_g0_g10.json"):
        rows = json.loads((root/"results/statistics"/name).read_text())
        ok(f"stats_recomputed:{name}", all(near(r["mean_quality"], avg(r["per_seed"])) and r["ci95_lo"] <= r["mean_quality"] <= r["ci95_hi"] for r in rows))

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

    if args.manifest_sha256:
        ok("manifest_is_the_pinned_one", sha256(root/"verification/SHA256SUMS.txt") == args.manifest_sha256.lower())
    level = "CONSISTENT ONLY: the campaigns were not run again"
    if not args.no_rerun:
        import reexecute
        again = reexecute.reexecute(root)
        ok("campaigns_reproduced", again["ok"], "; ".join(again["errors"][:10]))
        level = "REPRODUCED: both campaigns run again, every file they write is identical" if again["ok"] else "NOT REPRODUCED"
    pin = "PINNED by the digest you gave" if args.manifest_sha256 else "NOT CHECKED: no digest from outside this folder was given"
    print(json.dumps({"ok": len(errors)==0, "level": level, "authenticity": pin, "n_checks": len(checks), "n_errors": len(errors), "errors": errors}, indent=2))
    return 0 if not errors else 1

if __name__ == "__main__":
    raise SystemExit(main())
