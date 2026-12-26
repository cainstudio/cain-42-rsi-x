#!/usr/bin/env python3
"""After a reviewed change of a listed file: write its new hash into the lists, and the lists' own hash into the two files that pin it. Prints what changed."""
import hashlib, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sha = lambda n: hashlib.sha256((ROOT / n).read_bytes()).hexdigest()
SUMS, WIDE, PINS = "verification/SHA256SUMS.txt", "EVIDENCE_MANIFEST.sha256", ("quick_verify.sh", ".github/workflows/release-evidence.yml", ".github/workflows/stage20-36-2-authorization.yml", "verification/test_verify_release.py")
NEW = [*sorted(p.relative_to(ROOT).as_posix() for d in ("governance", "improver/governance") for p in (ROOT / d).rglob("*") if p.is_file() and "__pycache__" not in p.parts),
       *(f"scripts/{n}.py" for n in ("campaign_run", "campaign_witness", "check_execution_paths", "list_execution_paths", "sign_campaign", "test_the_tests", "update_allowed_checks", "update_pins")), "verification/campaign_receipt_verifier.py", "verification/experiment_manifest.py", "verification/name_invariance.py"]


def refresh(name, new=()):
    rows = [line.split(None, 1) for line in (ROOT / name).read_text().splitlines()]; listed = {n.strip(): h for h, n in rows}
    for n in [*listed, *(n for n in new if n not in listed)]:
        if listed.get(n) != sha(n): print("changed" if n in listed else "added", n)
    (ROOT / name).write_text("".join(f"{sha(n)}  {n}\n" for n in [*listed, *(n for n in new if n not in listed)]))


before = sha(SUMS); refresh(SUMS, NEW); after = sha(SUMS)
for f in PINS:
    if (ROOT / f).exists():
        text = (ROOT / f).read_text()
        if text.count(before) != 1: sys.exit(f"{f} does not pin the list as it was")
        (ROOT / f).write_text(text.replace(before, after))
refresh(WIDE)
