#!/usr/bin/env python3
"""Verify and project explicitly allowlisted historic public claims; never authorize release."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = "https://github.com/cainstudio/cain-42-rsi-x"
PUBLIC_COMMIT = "4424ccff351a626d94015f2b65549ab60526c985"
STAGE = "experiments/stage_20/development/stage20_2/stage20_11"
PROFILES = {
    "RSIX-STAGE20-RECOVERY-REVIEW": (
        "FINDINGS.json", "/verdict", "governance_review", "NOT_APPROVED",
        "Stage 20.11 internal recovery-proposal verdict",
        "Internal review only. No external approval, authorization, or recovered observation."),
    "RSIX-STAGE20-REGISTERED-STATUS": ("RECOVERY_PERMISSION_MATRIX.json", "/original_status",
                                      "historical_custody", "INCOMPLETE",
                                      "Original Stage 20 registered study: incomplete",
                                      "Historical coverage only. No scientific qualification or independent external replication."),
    "RSIX-STAGE20-HISTORICAL-FALSE-SUPPORT": ("ADVERSARIAL_RESULTS.json", "/archived_calibration/results/0",
                                            "scientific_limitation", "ADVERSE_RESULT",
                                            "Historical original-rule false-support calibration",
                                            "Scenario-specific simulation result, not a population-wide risk estimate or scientific result about the improver."),
}
FIELDS = {"claim_id", "claim_text", "claim_category", "claim_status", "repository_url", "commit_sha",
          "artifact_path", "artifact_blob_sha", "artifact_sha256", "verification_level", "verification_result",
          "known_limitations", "disclosure_status"}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def unique(pairs):
    result = {}
    for key, value in pairs:
        check(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def invalid_number(value):
    raise ValueError("invalid number: " + value)


def decode(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique, parse_constant=invalid_number)


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def build(registry_bytes, repo, observed_source):
    check(re.fullmatch(r"[a-f0-9]{40}", observed_source) is not None, "expected observed commit SHA")
    registry = decode(registry_bytes)
    check(set(registry) == {"schema_version", "snapshot_id", "presentation_status", "claims"}
          and type(registry["schema_version"]) is int and registry["schema_version"] == 1
          and registry["snapshot_id"] == "rsix-stage20-11-public-review-v1"
          and registry["presentation_status"] == "HISTORICAL_ONLY", "invalid snapshot header")
    check(type(registry["claims"]) is list and len(registry["claims"]) == len(PROFILES), "incomplete claim set")
    issued = []
    seen = set()
    for entry in registry["claims"]:
        check(type(entry) is dict and set(entry) == FIELDS, "invalid claim fields")
        claim_id = entry["claim_id"]
        check(type(claim_id) is str and claim_id in PROFILES and claim_id not in seen, "unknown or duplicate claim")
        seen.add(claim_id)
        name, pointer, category, status, label, limitations = PROFILES[claim_id]
        check(entry["claim_category"] == category and entry["claim_status"] == status
              and entry["repository_url"] == REPO and entry["commit_sha"] == PUBLIC_COMMIT
              and entry["artifact_path"] == f"{STAGE}/{name}" and entry["disclosure_status"] == "PUBLIC"
              and entry["verification_level"] in ("L0", "L1", "L2"), "source, status or level not allowed")
        check(entry["claim_text"] == label and entry["known_limitations"] == limitations,
              "unreviewed claim label or limitation")
        result = entry["verification_result"]
        check(type(result) is dict and set(result) == {"pointer", "expected"}
              and result["pointer"] == pointer, "claim evidence binding invalid")
        address = f"{PUBLIC_COMMIT}:{entry['artifact_path']}"
        blob = git(repo, "rev-parse", address).decode().strip()
        raw = git(repo, "cat-file", "blob", address)
        check(blob == entry["artifact_blob_sha"]
              and hashlib.sha256(raw).hexdigest() == entry["artifact_sha256"], "evidence digest mismatch")
        actual = decode(raw)
        for token in pointer[1:].split("/"):
            actual = actual[int(token)] if isinstance(actual, list) else actual[token]
        check(canonical(actual) == canonical(result["expected"]), "claim value differs from evidence")
        issued.append({**entry, "evidence_url": f"{REPO}/blob/{PUBLIC_COMMIT}/{entry['artifact_path']}"})
    return {"schema_version": 1, "snapshot_id": registry["snapshot_id"], "claim_registry_sha256":
            hashlib.sha256(registry_bytes).hexdigest(), "validation": "VERIFIED_PINNED_ARTIFACTS",
            "source_commit": PUBLIC_COMMIT, "observed_source_commit": observed_source,
            "source_state": "MATCH" if observed_source == PUBLIC_COMMIT else "STALE",
            "presentation_status": "HISTORICAL_ONLY", "production_release_authorized": False, "claims": issued}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--observed-source", required=True, help="independently observed commit of the named public review ref")
    parser.add_argument("--registry", type=Path, default=HERE / "CLAIM_REGISTRY.json")
    parser.add_argument("--require-current", action="store_true")
    args = parser.parse_args()
    try:
        result = build(args.registry.read_bytes(), args.repo, args.observed_source)
        check(not args.require_current or result["source_state"] == "MATCH", "source ref changed")
    except (ValueError, KeyError, TypeError, IndexError, OSError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"snapshot blocked: {exc}\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
