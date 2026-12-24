#!/usr/bin/env python3
"""Verify the explicitly disclosed historical RSI-X dataset catalog."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN = "4424ccff351a626d94015f2b65549ab60526c985"
PATHS = {"rsix-legacy-g1-candidate-decisions": "generations/G1/candidates.json",
         "rsix-legacy-g1-sealed-summary": "generations/G1/evaluation.json"}


def main():
    catalog = json.loads((ROOT / "research/DATASET_CATALOG.json").read_bytes())
    if (catalog["source_commit"] != PIN or catalog["schema_version"] != 1
            or catalog["repository_url"] != "https://github.com/cainstudio/cain-42-rsi-x"
            or set(entry["dataset_id"] for entry in catalog["datasets"]) != set(PATHS)
            or len(catalog["datasets"]) != len(PATHS)):
        raise SystemExit("dataset index mismatch")
    for entry in catalog["datasets"]:
        path = PATHS[entry["dataset_id"]]
        if entry["artifact_path"] != path:
            raise SystemExit("dataset not on disclosure allowlist")
        spec = f"{PIN}:{path}"
        blob = subprocess.check_output(["git", "-C", ROOT, "rev-parse", spec]).decode().strip()
        raw = subprocess.check_output(["git", "-C", ROOT, "cat-file", "blob", spec])
        if blob != entry["blob_sha"] or hashlib.sha256(raw).hexdigest() != entry["sha256"]:
            raise SystemExit("dataset digest mismatch")
        rows = json.loads(raw)
        if isinstance(rows, list) and path.endswith("/candidates.json"):
            if not all(type(r["accepted"]) is bool and type(r["candidate_id"]) is str
                       and -1 <= r["delta_vs_incumbent"] <= 1 and 0 <= r["dev_score"] <= 1 for r in rows):
                raise SystemExit("invalid candidate rows")
            count = len(rows)
        else:
            if set(rows) != {"sealed", "parent_sealed", "manifest"}:
                raise SystemExit("invalid aggregate fields")
            count = 2
        if count != entry["count"]:
            raise SystemExit("dataset count differs from index")
    print("Validated two pinned public historical artifacts; no new observations.")


if __name__ == "__main__":
    main()
