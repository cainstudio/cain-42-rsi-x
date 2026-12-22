#!/usr/bin/env python3
"""Checks whether evidence of external custody has been supplied. It cannot establish custody.

A program cannot tell who holds a key. The best result is EVIDENCE_PRESENT_HUMAN_REVIEW_REQUIRED.
Usage: python3 -m independent_eval.external_custody [EVIDENCE_DIR]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .common import HEX64, Denied, load_json, verify_record

DEFAULT = Path(__file__).resolve().parents[1] / "experiments/stage25_35/external_custody"
FIELDS = {"custodian_name", "organisation", "relationship_to_project", "public_contact", "dataset_roots",
          "dataset_created_by", "sealed_at_utc", "host_administered_by", "project_members_with_access",
          "witness_operator", "log_head", "log_entries", "statement"}


def assess(folder: Path) -> dict:
    if not (folder / "attestation.json").exists() or not (folder / "custodian.pub").exists():
        return {"status": "NOT_ESTABLISHED", "problems": ["no attestation supplied"]}
    try:
        body = verify_record(load_json(folder / "attestation.json"), "custody_attestation", "external_custodian",
                             {"external_custodian": (folder / "custodian.pub").read_text()})
    except Denied as d:
        return {"status": "NOT_ESTABLISHED", "problems": [d.reason]}
    bad = [f"missing field: {f}" for f in sorted(FIELDS - set(body))]
    if not bad:
        if any("cain" in str(body[f]).lower() for f in ("organisation", "host_administered_by", "witness_operator")):
            bad.append("custodian, host administrator or witness is affiliated with the project")
        if body["project_members_with_access"] != []:
            bad.append("project members have access")
        roots = body["dataset_roots"]
        if not isinstance(roots, dict) or "confirmatory" not in roots or not all(HEX64.match(str(r)) for r in roots.values()):
            bad.append("dataset roots missing or malformed")
    return {"status": "NOT_ESTABLISHED" if bad else "EVIDENCE_PRESENT_HUMAN_REVIEW_REQUIRED", "problems": bad}


if __name__ == "__main__":
    print(json.dumps(assess(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT)))
