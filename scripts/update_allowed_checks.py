#!/usr/bin/env python3
"""Write governance/allowed_checks.json: the only two programs that may calculate without a campaign, by content. Review every change of that file.

    python3 -B scripts/update_allowed_checks.py [--check]      --check only compares and fails if the file is out of date
"""
import hashlib, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sha = lambda n: hashlib.sha256((ROOT / n).read_bytes()).hexdigest(); OUT = ROOT / "governance/allowed_checks.json"
CHECKS = [("verification/reexecute.py", "repeats the published campaign 2 and compares it byte for byte; its program and its starting point are fixed here", ["run_campaign2.py", "run_rsix.py", "generations/G5/config.json", *sorted(p.relative_to(ROOT).as_posix() for p in (ROOT / "improver").rglob("*.py"))], 66135),
          ("verification/name_invariance.py", "rename test on fixed cases", ["governance/rename_cases.json", "run_rsix.py"], 62000)]
text = json.dumps({"schema": "rsix.allowed_checks.v1", "checks": [{"program": p, "why": why, "sha256": sha(p), "needs": {n: sha(n) for n in needs}, "max_task_runs": limit} for p, why, needs, limit in CHECKS]}, indent=1) + "\n"
if "--check" in sys.argv[1:]:
    raise SystemExit(0 if OUT.read_text() == text else "governance/allowed_checks.json is out of date")
OUT.write_text(text)
