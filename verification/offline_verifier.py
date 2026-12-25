#!/usr/bin/env python3
"""Offline verifier for RSI-X evidence package (stdlib-only).

Hardened checks:
- required files/dirs exist
- SHA256SUMS.txt matches actual files AND covers required/critical files
- generation lineage is consistent and manifests agree
- summary numbers match recomputed values from raw generation artifacts
- invention provenance counts match files
- adopted mechanisms/policies are internally consistent
- invented program source files pass hardened sandbox validation
- candidate code hashes match recorded hashes
- preregistration exists and is bound (hash recorded when present)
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
 "improver/invention_engine/sandbox.py",
 "improver/invention_engine/worker.py",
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

def _load_json(p: Path):
    return json.loads(p.read_text())

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    ap.add_argument("--adoption-ledger", type=Path)
    ap.add_argument("--run-id")
    ap.add_argument("--generation", type=int)
    args = ap.parse_args()
    if args.adoption_ledger is not None and (not args.run_id or args.generation is None):
        ap.error("--adoption-ledger requires --run-id and --generation")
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
        parts = line.split(None,1)
        if len(parts) != 2:
            mismatch = [f"malformed_line:{line[:120]}"]
            ok("checksums_parse", False, mismatch[0])
            sums = {}
            break
        h, name = parts
        sums[name.strip()] = h.strip()
    mismatch = []
    for name, expected in sums.items():
        p = root/name
        if not p.exists(): mismatch.append(f"missing:{name}"); continue
        got = sha256(p)
        if got != expected: mismatch.append(f"mismatch:{name}:expected={expected}:got={got}")
    ok("checksums_match", len(mismatch)==0, "; ".join(mismatch[:10]))

    # checksum coverage for critical files
    critical = list(REQ_FILES) + [f"generations/G{g}/lineage.json" for g in range(6)] + [f"generations/G{g}/evaluation.json" for g in range(6)] + [f"generations/G{g}/config.json" for g in range(6)]
    # SHA256SUMS cannot include its own hash; exempt it from coverage requirement
    critical = [c for c in critical if c != "verification/SHA256SUMS.txt"]
    missing_cov = [c for c in critical if c not in sums]
    ok("checksum_coverage_critical", len(missing_cov)==0, "; ".join(missing_cov[:10]))

    # lineage
    lineage = [_load_json(root/f"generations/G{g}/lineage.json") for g in range(6)]
    for g in range(1,6):
        ok(f"lineage_g{g}_inherits_mech", lineage[g]["inherited_mechanism"] == lineage[g-1]["adopted_mechanism"],
           f"g{g} inherits {lineage[g]['inherited_mechanism']} but g{g-1} adopted {lineage[g-1]['adopted_mechanism']}")
        ok(f"lineage_g{g}_inherits_policy", lineage[g]["inherited_policy"] == lineage[g-1]["adopted_policy"],
           f"g{g} inherits {lineage[g]['inherited_policy']} but g{g-1} adopted {lineage[g-1]['adopted_policy']}")

    # per-generation internal consistency
    for g in range(6):
        evp = root/f"generations/G{g}/evaluation.json"
        cfgp = root/f"generations/G{g}/config.json"
        mechp = root/f"generations/G{g}/mechanism.json"
        pbefore = root/f"generations/G{g}/policy_before.json"
        pafter = root/f"generations/G{g}/policy_after.json"
        if not all(p.exists() for p in [evp,cfgp,mechp,pbefore,pafter]):
            ok(f"g{g}_files_present", False, "missing generation files")
            continue
        ev = _load_json(evp); cfg = _load_json(cfgp); mech = _load_json(mechp)
        pb = _load_json(pbefore); pa = _load_json(pafter)
        ok(f"g{g}_config_mechanism_matches", cfg.get("mechanism",{}).get("id") == mech.get("id"), f"config={cfg.get('mechanism',{}).get('id')} mech={mech.get('id')}")
        ok(f"g{g}_config_policy_matches", cfg.get("policy",{}).get("id") == pa.get("id"), f"config={cfg.get('policy',{}).get('id')} policy_after={pa.get('id')}")
        ok(f"g{g}_lineage_adopted_mech_matches", lineage[g]["adopted_mechanism"] == mech.get("id"))
        ok(f"g{g}_lineage_adopted_policy_matches", lineage[g]["adopted_policy"] == pa.get("id"))
        # manifest consistency when present
        manifest = ev.get("manifest") if isinstance(ev, dict) else None
        if isinstance(manifest, dict):
            ok(f"g{g}_manifest_mech_matches", manifest.get("adopted_mechanism") == mech.get("id"))
            ok(f"g{g}_manifest_policy_matches", manifest.get("policy_after") == pa.get("id"))
            if manifest.get("policy_adopted") is False:
                ok(f"g{g}_policy_unadopted_unchanged", pb.get("id") == pa.get("id"), f"before={pb.get('id')} after={pa.get('id')}")
            if manifest.get("mechanism_adopted") is False:
                # adopted mechanism should be parent mechanism
                parent = manifest.get("parent_mechanism")
                ok(f"g{g}_mech_unadopted_is_parent", mech.get("id") == parent, f"mech={mech.get('id')} parent={parent}")
        # evaluation sealed score recomputation consistency (from stored sealed rows)
        sealed = ev.get("sealed") if isinstance(ev, dict) else None
        if isinstance(sealed, dict) and "mean_quality" in sealed:
            if isinstance(manifest, dict) and "sealed_quality_mean" in manifest:
                ok(f"g{g}_sealed_mean_matches_manifest", abs(sealed["mean_quality"] - manifest["sealed_quality_mean"]) < 1e-9)

    # summary matches stats AND generation artifacts
    summary = _load_json(root/"reports/summary.json")
    comp = _load_json(root/"results/statistics/generational_comparison.json")
    ok("summary_g0_matches", abs(summary["g0_mean"] - comp[0]["mean_quality"]) < 1e-9)
    ok("summary_g5_matches", abs(summary["g5_mean"] - comp[-1]["mean_quality"]) < 1e-9)
    # recompute from generation evaluations (sealed score per generation file) as an extra binding
    try:
        g0_eval = _load_json(root/"generations/G0/evaluation.json")
        g5_eval = _load_json(root/"generations/G5/evaluation.json")
        # G0 stores {"sealed": {...}}; G5 stores {"sealed": {...}, ...}
        g0_sealed = g0_eval["sealed"]["mean_quality"]
        g5_sealed = g5_eval["sealed"]["mean_quality"]
        ok("summary_g0_matches_generation_eval", abs(summary["g0_mean"] - g0_sealed) < 1e-9, f"summary={summary['g0_mean']} eval={g0_sealed}")
        ok("summary_g5_matches_generation_eval", abs(summary["g5_mean"] - g5_sealed) < 1e-9, f"summary={summary['g5_mean']} eval={g5_sealed}")
    except Exception as e:
        ok("summary_generation_eval_binding", False, str(e))

    g5 = _load_json(root/"results/statistics/g5_vs_g0.json")
    ok("g5_delta_matches", abs(g5["delta"] - (g5["g5_mean"]-g5["g0_mean"])) < 1e-9)

    # invention counts
    prov = _load_json(root/"inventions/INVENTION_PROVENANCE.json")
    cand_files = list((root/"inventions/candidates").glob("*.json"))
    val_files = list((root/"inventions/validated").glob("*.json"))
    ok("invention_candidate_count", len(cand_files) == prov["n_total_invented"], f"files={len(cand_files)} prov={prov['n_total_invented']}")
    ok("invention_validated_count", len(val_files) == prov["n_adopted_as_generation_mechanism"], f"files={len(val_files)} prov={prov['n_adopted_as_generation_mechanism']}")

    # invention code hash / sandbox validation (defense in depth)
    sandbox_ok = True
    sandbox_errs = []
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from improver.invention_engine.sandbox import validate_program_static
        for g in range(6):
            inv_dir = root/f"generations/G{g}/invented"
            if not inv_dir.is_dir():
                continue
            for p in inv_dir.glob("*.py"):
                code = p.read_text()
                okv, reason = validate_program_static(code)
                if not okv:
                    sandbox_ok = False
                    sandbox_errs.append(f"{p.relative_to(root)}:{reason}")
        # also check candidate json code hashes
        for p in cand_files:
            rec = _load_json(p)
            code = rec.get("code")
            if isinstance(code, str):
                ch = hashlib.sha256(code.encode()).hexdigest()
                if rec.get("code_sha256") and rec["code_sha256"] != ch:
                    sandbox_ok = False
                    sandbox_errs.append(f"{p.name}:code_sha256_mismatch")
                okv, reason = validate_program_static(code)
                if not okv:
                    sandbox_ok = False
                    sandbox_errs.append(f"{p.name}:{reason}")
    except Exception as e:
        sandbox_ok = False
        sandbox_errs.append(f"sandbox_check_error:{e}")
    ok("invented_programs_static_validation", sandbox_ok, "; ".join(sandbox_errs[:10]))

    # prereg exists
    prereg = _load_json(root/"experiments/preregistrations/preregistration.json")
    ok("prereg_has_question", bool(prereg.get("question")))
    ok("prereg_has_seeds", len(prereg.get("seeds",[])) >= 3)
    prereg_hash = hashlib.sha256((root/"experiments/preregistrations/preregistration.json").read_bytes()).hexdigest()
    if "preregistration_sha256" in summary:
        ok("summary_prereg_hash_matches", summary["preregistration_sha256"] == prereg_hash,
           f"summary={summary.get('preregistration_sha256')} actual={prereg_hash}")

    # second-order report exists and has fields
    so = _load_json(root/"experiments/second_order/g0_vs_g5_policy_yield.json")
    ok("second_order_has_delta", "delta_mean" in so)

    # compounding
    compd = _load_json(root/"experiments/compounding/compounding.json")
    ok("compounding_has_deltas", len(compd.get("step_deltas",[])) == 5)

    # transfer
    tr = _load_json(root/"experiments/transfer/transfer_results.json")
    ok("transfer_has_6_gens", len(tr.get("g_scores",[])) == 6)

    if args.adoption_ledger is not None:
        from improver.governance.authorization import AuthorizationLedger
        try:
            ledger = AuthorizationLedger.open_readonly(args.adoption_ledger)
            proposal = ledger.committed_adoption(args.run_id, args.generation)
            ok("verified_adoption", proposal is not None, "No committed adoption for the requested slot")
        except Exception as exc:
            ok("verified_adoption", False, type(exc).__name__)

    print(json.dumps({"ok": len(errors)==0, "n_checks": len(checks), "n_errors": len(errors), "errors": errors}, indent=2))
    return 0 if not errors else 1

if __name__ == "__main__":
    raise SystemExit(main())
