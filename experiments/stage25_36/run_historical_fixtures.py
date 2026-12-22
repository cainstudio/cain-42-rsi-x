#!/usr/bin/env python3
"""Run the Stage 25 fixture suite against the governance code it was written for, in a temporary copy."""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
with tempfile.TemporaryDirectory() as td:
    t = Path(td)
    shutil.copytree(HERE / "pre_fix/governance", t / "governance")
    for rel in ("experiments/stage25/run_verifier_fixture_suite.py", "verification/independent_governance_verifier.py"):
        (t / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / rel, t / rel)
    raise SystemExit(subprocess.run([sys.executable, "-B", "experiments/stage25/run_verifier_fixture_suite.py"], cwd=t).returncode)
