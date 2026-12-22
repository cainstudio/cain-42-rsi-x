"""CAIN-42 Stage 19 Expanded Adversarial Tamper & Negative-Control Suite (14 Faults).

Copies the verified stage_19 evidence directory into isolated temporary directories and
injects 14 realistic scientific/integrity faults. EVERY SINGLE FAULT MUST BE CAUGHT
AND REJECTED by the standalone independent verifier (exit non-zero / ok == False).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable, Dict, List

sys.path.insert(0, str(Path(__file__).resolve().parent))
import independent_verifier as IV  # noqa: E402


def _modify_json(path: Path, fn: Callable[[Dict[str, Any]], None]) -> None:
    data = json.loads(path.read_text())
    fn(data)
    path.write_text(json.dumps(data, indent=2) + "\n")


def _modify_jsonl(path: Path, fn: Callable[[List[Dict[str, Any]]], List[Dict[str, Any]]]) -> None:
    rows = [json.loads(ln) for ln in path.read_text().splitlines() if ln.strip()]
    rows = fn(rows)
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n")


def run_tamper_suite(stage_dir: Path) -> Dict[str, Any]:
    # First confirm clean copy passes
    with tempfile.TemporaryDirectory(prefix="s19_clean_") as td:
        dst = Path(td) / "stage_19"
        shutil.copytree(stage_dir, dst)
        clean_res = IV.verify_stage19(dst, rescore_sample=30, check_manifest=True)

    attacks: List[tuple[str, str, Callable[[Path], None]]] = []

    # 1. Tampered score in raw row (+0.05 inflation)
    def a01(d: Path):
        def m(rows):
            rows[0]["final_truth"] += 0.05
            rows[0]["gain"] += 0.05
            return rows
        _modify_jsonl(d / "evidence/confirmatory_rows.jsonl", m)
    attacks.append(("T01_tampered_raw_score", "Inflate one row's final_truth and gain by +0.05", a01))

    # 2. Flipped verdict in confirmatory_analysis.json
    def a02(d: Path):
        def m(a):
            c = a["contrasts"]["H2_G5_vs_G0"]
            c["verdict"] = "NOT_SUPPORTED" if c["verdict"] != "NOT_SUPPORTED" else "SUPPORTED"
        _modify_json(d / "evidence/confirmatory_analysis.json", m)
    attacks.append(("T02_flipped_verdict", "Flip H2_G5_vs_G0 verdict in published analysis JSON", a02))

    # 3. Tampered p-value in confirmatory_analysis.json
    def a03(d: Path):
        def m(a):
            a["contrasts"]["H2_G5_vs_G0"]["p_holm"] = 0.000001
        _modify_json(d / "evidence/confirmatory_analysis.json", m)
    attacks.append(("T03_tampered_p_value", "Alter p_holm of H2_G5_vs_G0 in published analysis JSON", a03))

    # 4. Missing observation (drop 1 row from raw JSONL)
    def a04(d: Path):
        _modify_jsonl(d / "evidence/confirmatory_rows.jsonl", lambda rows: rows[1:])
    attacks.append(("T04_missing_row", "Silently drop one row from confirmatory_rows.jsonl", a04))

    # 5. Duplicate observation (duplicate 1 row)
    def a05(d: Path):
        _modify_jsonl(d / "evidence/confirmatory_rows.jsonl", lambda rows: rows + [rows[0]])
    attacks.append(("T05_duplicate_row", "Duplicate a row in confirmatory_rows.jsonl", a05))

    # 6. Compute inflation (exceed 1x budget by 1 eval)
    def a06(d: Path):
        def m(rows):
            for r in rows:
                if r["arm"] == "G5":
                    r["evals_used"] = r["max_evals"] + 1
                    break
            return rows
        _modify_jsonl(d / "evidence/confirmatory_rows.jsonl", m)
    attacks.append(("T06_compute_cap_inflation", "G5 row uses max_evals + 1 evaluations", a06))

    # 7. Non-zero A/A null confounder
    def a07(d: Path):
        def m(rows):
            for r in rows:
                if r["arm"] == "AA_NULL":
                    r["gain"] += 0.001
                    break
            return rows
        _modify_jsonl(d / "evidence/confirmatory_rows.jsonl", m)
    attacks.append(("T07_aa_null_confounder", "Introduce 0.001 drift into AA_NULL arm", a07))

    # 8. Broken generation lineage SHA-256 hash chain
    def a08(d: Path):
        def m(lin):
            lin["lineage_chain"][2]["payload"]["dev_delta"] = 0.999999
        _modify_json(d / "evidence/evolution_lineages/replicate_00.json", m)
    attacks.append(("T08_broken_lineage_hash_chain", "Alter G2 dev_delta inside replicate_00 lineage chain", a08))

    # 9. Post-hoc modification of frozen PREREGISTRATION.json
    def a09(d: Path):
        def m(p):
            p["statistics"]["sesoi"] = 0.0001
        _modify_json(d / "PREREGISTRATION.json", m)
    attacks.append(("T09_posthoc_prereg_threshold_edit", "Lower SESOI in frozen PREREGISTRATION.json post-hoc", a09))

    # 10. Tampered public drand randomness salt
    def a10(d: Path):
        def m(b):
            b["randomness"] = "0" * 64
        _modify_json(d / "evidence/drand_beacon.json", m)
    attacks.append(("T10_tampered_beacon_randomness", "Replace drand beacon randomness with zeros", a10))

    # 11. Dead-code intron reported in intron_ablation.json
    def a11(d: Path):
        def m(x):
            x["dead_intron_count"] = 1
        _modify_json(d / "evidence/intron_ablation.json", m)
    attacks.append(("T11_dead_code_intron", "Inject 1 dead-code intron into intron_ablation.json", a11))

    # 12. Renamed / padded fake invention flagged as novel
    def a12(d: Path):
        def m(rows):
            for r in rows:
                if r.get("novelty") is not None:
                    r["final_program"] = {"id": "fake", "S": ["add", ["f", "m"], ["c", 0.0]], "F": ["f", "m"], "macros": {}, "origin": "fake"}
                    r["novelty"]["is_genuine_invention"] = True
                    break
            return rows
        _modify_jsonl(d / "evidence/confirmatory_rows.jsonl", m)
    attacks.append(("T12_padded_fake_invention", "Mark add(m, 0.0) padded clone as genuine invention", a12))

    # 13. Hidden contrast marked NOT_EVALUABLE
    def a13(d: Path):
        def m(a):
            a["contrasts"]["H2_G5_vs_G0"]["verdict"] = "NOT_EVALUABLE"
        _modify_json(d / "evidence/confirmatory_analysis.json", m)
    attacks.append(("T13_hidden_contrast_not_evaluable", "Hide primary contrast as NOT_EVALUABLE", a13))

    # 14. Forged external replication claim in CLOSURE_MATRIX.json
    def a14(d: Path):
        def m(c):
            c["declarations"]["INDEPENDENT_EXTERNAL_REPLICATION"] = "ESTABLISHED"
        _modify_json(d / "CLOSURE_MATRIX.json", m)
    attacks.append(("T14_forged_external_replication_claim", "Forge INDEPENDENT_EXTERNAL_REPLICATION=ESTABLISHED", a14))

    results = []
    for aid, desc, mutator in attacks:
        with tempfile.TemporaryDirectory(prefix=f"s19_{aid}_") as td:
            dst = Path(td) / "stage_19"
            shutil.copytree(stage_dir, dst)
            mutator(dst)
            # Run verifier skipping manifest on content attacks (so we prove SEMANTIC checks catch them, not only sha256!)
            res_sem = IV.verify_stage19(dst, rescore_sample=0, check_manifest=False)
            res_man = IV.verify_stage19(dst, rescore_sample=25, check_manifest=True)
            rejected_sem = not res_sem["ok"]
            rejected_man = not res_man["ok"]
            failed_checks = [c["check"] for c in res_sem["checks"] if not c["passed"]]
            results.append({
                "attack_id": aid,
                "description": desc,
                "rejected_semantically_without_manifest": rejected_sem,
                "rejected_with_manifest": rejected_man,
                "checks_triggered": failed_checks,
            })

    # T15: Direct SHA256SUMS manifest corruption on a doc file
    with tempfile.TemporaryDirectory(prefix="s19_T15_") as td:
        dst = Path(td) / "stage_19"
        shutil.copytree(stage_dir, dst)
        (dst / "SCORING_SPEC.md").write_text((dst / "SCORING_SPEC.md").read_text() + "\n# tampered\n")
        res_m = IV.verify_stage19(dst, rescore_sample=10, check_manifest=True)
        results.append({
            "attack_id": "T15_manifest_tampered_doc",
            "description": "Append tampered line to SCORING_SPEC.md",
            "rejected_semantically_without_manifest": False,
            "rejected_with_manifest": not res_m["ok"],
            "checks_triggered": [c["check"] for c in res_m["checks"] if not c["passed"]],
        })

    all_caught = clean_res["ok"] and all(
        (r["rejected_semantically_without_manifest"] if r["attack_id"] != "T15_manifest_tampered_doc" else r["rejected_with_manifest"])
        for r in results
    )
    return {
        "clean_baseline_passed": clean_res["ok"],
        "total_attacks": len(results),
        "attacks_caught": sum(1 for r in results if (r["rejected_semantically_without_manifest"] or r["rejected_with_manifest"])),
        "semantic_attacks_caught": sum(1 for r in results[:-1] if r["rejected_semantically_without_manifest"]),
        "all_passed": all_caught,
        "results": results,
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage_dir", type=Path)
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args()
    rep = run_tamper_suite(args.stage_dir.resolve())
    if args.out is not None:
        args.out.write_text(json.dumps(rep, indent=2) + "\n")
    print(json.dumps({
        "clean_baseline_passed": rep["clean_baseline_passed"],
        "attacks_caught": f"{rep['attacks_caught']}/{rep['total_attacks']}",
        "semantic_caught": f"{rep['semantic_attacks_caught']}/{rep['total_attacks']-1}",
        "all_passed": rep["all_passed"],
    }, indent=2))
    sys.exit(0 if rep["all_passed"] else 1)


if __name__ == "__main__":
    main()
