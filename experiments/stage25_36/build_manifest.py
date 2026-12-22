#!/usr/bin/env python3
"""Write or --check the Stage 25.36 evidence manifest."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "experiments/stage25_36/STAGE25_36_EVIDENCE_MANIFEST.json"
DIRS = ("experiments/stage25_36", "governance", "independent_eval", "tests")
EXTRA = ["README.md", "experiments/stage25_33/CLAIM_REGISTRY.json", "scripts/verify_claim_registry.py",
         "verification/governance_verifier_v2.py", "improver/evaluation_engine/EVALUATOR_STATUS.json",
         ".github/workflows/evaluation-boundary.yml"]
found = [p for d in DIRS for p in (ROOT / d).rglob("*") if p.is_file() and "__pycache__" not in p.parts and p != OUT]
now = {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in sorted(str(p.relative_to(ROOT)) for p in found) + EXTRA}
if "--check" in sys.argv:
    want = json.loads(OUT.read_text())["files"]
    bad = sorted(k for k in set(now) | set(want) if now.get(k) != want.get(k))
    print(json.dumps({"ok": not bad, "files": len(want), "bad": bad}))
    raise SystemExit(bool(bad))
OUT.write_text(json.dumps({
    "schema": "rsix.stage25_36.evidence_manifest.v1", "starting_commit": "824c73a86bc733559f661e0dd9e2645ec586c64b",
    "note": "A manifest cannot contain its own commit. Hashes show files are unchanged, not that they are right or independent.",
    "files": now}, indent=1) + "\n")
print(len(now), "files")
