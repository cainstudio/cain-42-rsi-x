#!/usr/bin/env python3
"""Write or --check the Stage 25.35 evidence manifest."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "experiments/stage25_35/STAGE25_35_EVIDENCE_MANIFEST.json"
EXTRA = ["README.md", "experiments/stage25_33/CLAIM_REGISTRY.json", "scripts/verify_claim_registry.py",
         ".github/workflows/evaluation-boundary.yml"]


def files():
    found = [p for d in ("experiments/stage25_35", "independent_eval", "tests/independent_eval")
             for p in (ROOT / d).rglob("*") if p.is_file() and "__pycache__" not in p.parts and p != OUT]
    return sorted(str(p.relative_to(ROOT)) for p in found) + EXTRA


now = {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in files()}
if "--check" in sys.argv:
    want = json.loads(OUT.read_text())["files"]
    bad = sorted(k for k in set(now) | set(want) if now.get(k) != want.get(k))
    print(json.dumps({"ok": not bad, "files": len(want), "bad": bad}))
    raise SystemExit(bool(bad))
OUT.write_text(json.dumps({
    "schema": "rsix.stage25_35.evidence_manifest.v1", "parent_commit": subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip(),
    "note": "A manifest cannot contain its own commit. Integrity only: hashes do not show independence.",
    "files": now}, indent=1) + "\n")
print(len(now), "files")
