#!/usr/bin/env python3
"""Record the hash of every cited evidence file in the claim registry. Run after results change."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from scripts.verify_claim_registry import cited  # noqa: E402

p = ROOT / "experiments/stage25_33/CLAIM_REGISTRY.json"
reg = json.loads(p.read_text())
reg["evidence_sha256"] = {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in sorted(cited(reg))}
p.write_text(json.dumps(reg, indent=2) + "\n")
print(len(reg["evidence_sha256"]), "hashes")
