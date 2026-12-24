#!/usr/bin/env python3
"""Verify review consistency, and optionally the original Git and calibration anchors."""

import argparse
import hashlib
import io
import json
import math
import re
import subprocess
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASELINE = "cba20d2807f0ac1c020a20348f62a2b042b802aa"
STAGE = "experiments/stage_20/development/stage20_2"
PROPOSAL = f"{STAGE}/stage20_10/AMENDMENT_PROPOSAL.md"


def need(condition, message):
    if not condition:
        raise ValueError(message)


def read(name):
    return json.loads((ROOT / name).read_bytes())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def check_proposal(raw, proposal):
    need(sha(raw) == proposal["sha256"] and len(raw) == proposal["bytes"], "proposal bytes changed")


def original(repo, snapshot, matrix):
    proposal = snapshot["proposal"]
    need(snapshot["commit"] == BASELINE and proposal["path"] == PROPOSAL, "wrong review baseline")
    need(git(repo, "rev-parse", f"{BASELINE}^{{tree}}").decode().strip() == snapshot["git_tree"],
         "baseline tree changed")
    blob = git(repo, "rev-parse", f"{BASELINE}:{PROPOSAL}").decode().strip()
    need(blob == proposal["git_blob"], "proposal blob changed")
    check_proposal(git(repo, "cat-file", "blob", blob), proposal)
    log = git(repo, "log", "--format=%H%x09%aI%x09%an", BASELINE, "--follow", "--", PROPOSAL)
    need([line.split("\t") for line in log.decode().splitlines()] == [[
        snapshot["creation_commit"], snapshot["creation_author_time"], snapshot["creation_git_author"]
    ]] and snapshot["subsequent_modifications_at_review"] == 0, "proposal history changed")
    sources = {}
    for path, expected in snapshot["dependencies"].items():
        need(re.fullmatch(r"[a-zA-Z0-9_./-]+", path) and ".." not in Path(path).parts,
             "invalid source reference")
        raw = git(repo, "show", f"{BASELINE}:{STAGE}/{path}")
        need(sha(raw) == expected, f"source pin mismatch: {path}")
        sources[path] = raw
    witness = json.loads(sources["stage20_10/SCORING_AND_RECOVERY.json"])
    for actual, expected in zip(witness["queue"]["interrupted_searches"], matrix["attempts"], strict=True):
        need((actual["block"], actual["group"], actual["arm"], actual["classification"],
              actual["validated_cycles"], actual["last_verified_lineages_used"], actual["pending_batch"],
              actual["uncommitted_paired_batch_ids"]) ==
             (expected["block"], expected["stage"], expected["arm"], expected["classification"],
              expected["last_verified_cycles"], expected["lineages_used"], expected["pending_batch"],
              expected["uncommitted_paired_batches"]), "recovery matrix does not match archival prefix")
    status = matrix["original_status"]
    q = witness["queue"]
    need(status["completed_searches"] == q["sealed_completed_searches"]
         and status["registered_searches"] == q["registered_searches"]
         and status["complete_blocks"] == len(q["sealed_complete_blocks"])
         and status["registered_blocks"] == q["registered_blocks"], "study counts changed")
    historical = witness["historical_calibration"]
    with tarfile.open(fileobj=io.BytesIO(sources["second_complete_block/evidence.tar.gz"]), mode="r:gz") as t:
        def cases(name):
            member = t.getmember(f"evidence/{name}")
            need(member.isfile(), "calibration member is not a regular file")
            raw = t.extractfile(member).read()
            need(sha(raw) == historical["source_sha256"][name], "calibration digest mismatch")
            return json.loads(raw)["cases"]
        null = max(cases("NULL_SIMULATION_RESULTS.json"),
                   key=lambda r: r["supported_any"]["count"] / r["supported_any"]["n"])
        power = [r["guarded_supported_any"] for r in cases("POSITIVE_CONTROL_RESULTS.json")
                 if r["true_effect_before_selection"] == .0035]
    need(null["scenario"] == "same_data_selection" and len(power) == 2, "calibration designs differ")
    from scipy.stats import beta
    results = [null["supported_any"], *power]
    committed = read("ADVERSARIAL_RESULTS.json")["archived_calibration"]["results"]
    for row, expected in zip(results, committed, strict=True):
        k, n = row["count"], row["n"]
        ci = [0 if not k else float(beta.ppf(.025, k, n - k + 1)),
              1 if k == n else float(beta.ppf(.975, k + 1, n - k))]
        need((k, n) == (expected["count"], expected["trials"])
             and math.isclose(k / n, row["rate"])
             and all(math.isclose(a, b, rel_tol=1e-8, abs_tol=1e-12)
                     for a, b in zip(ci, expected["exact_95_interval"], strict=True)),
             "calibration counts or exact intervals differ")
    return {"git_baseline_verified": BASELINE, "proposal_blob": blob,
            "calibration_counts_and_exact_intervals": "verified against pinned archive"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-repo", type=Path, help="local custody repository containing the pinned Git object")
    args = parser.parse_args()
    snapshot, matrix = read("PROPOSAL_SNAPSHOT.json"), read("RECOVERY_PERMISSION_MATRIX.json")
    findings, adversarial = read("FINDINGS.json"), read("ADVERSARIAL_RESULTS.json")
    need(findings["verdict"] == "FAIL" and len({f["id"] for f in findings["findings"]}) == len(findings["findings"]),
         "malformed review verdict or duplicate finding")
    need({f["severity"] for f in findings["findings"]} == {"CRITICAL", "MAJOR", "MINOR"}, "missing severity")
    need(matrix["future_registration"] is None and all(x["classification"] == "C" for x in matrix["attempts"]),
         "review package misstates recovery authorization")
    q = matrix["original_status"]
    need(q["registered_searches"] == q["completed_searches"] + q["interrupted"] + q["not_started"]
         and q["interrupted"] == len(matrix["attempts"]), "inconsistent search totals")
    need(all(c["finding"] in {f["id"] for f in findings["findings"]} for c in adversarial["review_challenges"]),
         "challenge not bound to a finding")
    need(snapshot["proposal"]["path"] == PROPOSAL, "unexpected proposal location")
    check_proposal((ROOT.parent / "stage20_10" / "AMENDMENT_PROPOSAL.md").read_bytes(),
                   snapshot["proposal"])
    report = {"verdict": findings["verdict"], "scope": findings["scope"], "original_status": q,
              "checkout_proposal_sha256": snapshot["proposal"]["sha256"]}
    if args.baseline_repo:
        report.update(original(args.baseline_repo, snapshot, matrix))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
