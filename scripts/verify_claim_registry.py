#!/usr/bin/env python3
"""Offline claim-registry verifier (stdlib only). Usage: verify_claim_registry.py [--root DIR] [--run]

Checks that every cited file exists and matches its recorded hash. A hash shows a file is unchanged, not that it is right.

Seven evidence levels are kept apart. Documents alone can support only ARCHITECTURE_SPECIFIED.
The last three levels need outside parties, so this program refuses any claim to them.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

LOCAL = ("ARCHITECTURE_SPECIFIED", "PROTOTYPE_IMPLEMENTED", "LOCALLY_TESTED", "ADVERSARIALLY_TESTED")
OUTSIDE = ("INDEPENDENTLY_VERIFIED", "INDEPENDENTLY_REPRODUCED", "EXTERNALLY_REPLICATED")
LOCKED = {  # may change only by editing this file, together with qualifying evidence
    "successor_improver_improvement": "NOT_SUPPORTED", "causal_inheritance": "NOT_ESTABLISHED",
    "repeated_recursion": "NOT_ESTABLISHED", "transfer": "NOT_ESTABLISHED",
    "independent_reproduction": "NOT_ESTABLISHED", "external_replication": "NOT_ESTABLISHED",
    "full_rsi_x_closure": "NOT_ESTABLISHED", "independent_holdout_custody": "NOT_ESTABLISHED",
    "evaluator_independence": "NOT_ESTABLISHED", "external_witness_independence": "NOT_ESTABLISHED",
    "scientific_endpoint_validity": "NOT_ESTABLISHED"}
REQUIRED = ("receipt_replay_protection", "receipt_authenticity", "ledger_truncation_detection", "evaluator_validity",
            "holdout_custody_local")
REMEDIATION = ("vulnerability_identified", "vulnerability_reproduced", "fix_proposed", "fix_authorized",
               "fix_implemented", "fix_adversarially_tested", "fix_independently_reviewed", "fix_independently_reproduced")
CONTROLS = "experiments/stage25_36/GOVERNANCE_CONTROL_RESULTS.json"
README_LINES = ("agi: not established", "rsi: experimental", "rsi-x closure: not established",
                "improver improvement: not supported", "causal inheritance: not established",
                "repeated recursion: not established", "external replication: not established",
                "stage 42: not established")
MATRIX = "experiments/stage25_36/ADVERSARIAL_TEST_MATRIX.json"


def source_hash(root: Path) -> str:
    return hashlib.sha256(b"".join(p.read_bytes() for d in ("independent_eval", "tests/independent_eval")
                                   for p in sorted((root / d).glob("*.*")))).hexdigest()


def governance_hash(root: Path) -> str:
    return hashlib.sha256(b"".join(p.read_bytes() for d in ("governance", "tests/governance")
                                   for p in sorted((root / d).glob("*.py")))).hexdigest()


def cited(reg: dict) -> set:
    """Every file any claim relies on."""
    out = set()
    for c in reg["claims"]:
        out |= {p for p in c.get("required_evidence", [])}
        for group in ("evidence_levels", "remediation"):
            out |= {p for lv in c.get(group, {}).values() for p in lv.get("evidence", [])}
    return out


def check_remediation(root: Path, c: dict, errors: list) -> None:
    steps, cid = c["remediation"], c["id"]
    if tuple(steps) != REMEDIATION:
        errors.append(f"{cid}: remediation must name all eight steps in order")
        return
    for name in REMEDIATION[-2:]:
        if steps[name]["state"] != "NO":
            errors.append(f"{cid}: {name} needs an outside party; it cannot be claimed here")
    for name in REMEDIATION[:-2]:
        if steps[name]["state"] != "NO" and not steps[name].get("evidence"):
            errors.append(f"{cid}: {name} has no evidence")
    if steps["fix_adversarially_tested"]["state"] != "NO":
        r = json.loads((root / CONTROLS).read_text()) if (root / CONTROLS).is_file() else {}
        mine = [x for x in r.get("controls", []) if x["group"] == c.get("control_group")]
        if r.get("source_sha256") != governance_hash(root):
            errors.append(f"{cid}: governance control results were produced by different source code; rerun them")
        if not mine or not all(x["detected"] and x["failing_tests"] for x in mine):
            errors.append(f"{cid}: no effective defence-removal controls for this fix")


def check_levels(root: Path, c: dict, errors: list) -> None:
    levels, cid = c["evidence_levels"], c["id"]
    if set(levels) != set(LOCAL + OUTSIDE):
        errors.append(f"{cid}: evidence_levels must name all seven levels")
        return
    for name in OUTSIDE:
        if levels[name]["state"] != "NO":
            errors.append(f"{cid}: {name} needs outside evidence and human review; it cannot be claimed here")
    lower_missing = False
    for name in LOCAL:
        lv = levels[name]
        state, ev = lv["state"], lv.get("evidence", [])
        if state not in ("YES", "PARTIAL", "NO"):
            errors.append(f"{cid}: {name} has invalid state {state}")
        if state == "NO":
            lower_missing = True
            continue
        if lower_missing:
            errors.append(f"{cid}: {name} claimed above a level that is NO")
        if not ev:
            errors.append(f"{cid}: {name} has no evidence")
        for rel in ev:
            if not (root / rel).is_file() or not (root / rel).stat().st_size:
                errors.append(f"{cid}: {name} evidence missing or empty: {rel}")
        if name == "PROTOTYPE_IMPLEMENTED" and not any(e.endswith(".py") for e in ev):
            errors.append(f"{cid}: {name} needs source code, not only documents")
        if name == "LOCALLY_TESTED" and not any(e.startswith("tests/") and e.endswith(".py") for e in ev):
            errors.append(f"{cid}: {name} needs executable tests")
        if name == "ADVERSARIALLY_TESTED":
            check_adversarial(root, cid, lv, errors)


def check_adversarial(root: Path, cid: str, lv: dict, errors: list) -> None:
    if not lv.get("scenarios"):
        if not lv.get("tests"):
            errors.append(f"{cid}: ADVERSARIALLY_TESTED names no scenario or test")
        return
    if not (root / MATRIX).is_file():
        errors.append(f"{cid}: adversarial results are missing")
        return
    m = json.loads((root / MATRIX).read_text())
    if m["source_sha256"] != source_hash(root):
        errors.append(f"{cid}: adversarial results were produced by different source code; rerun the suite")
    got = {s["id"]: s for s in m["scenarios"]}
    for sid in lv["scenarios"]:
        s = got.get(sid)
        if s is None or s["status"] not in ("PASS", "PARTIAL") or not s["checks"] or not all(x["ok"] for x in s["checks"]):
            errors.append(f"{cid}: scenario {sid} is absent or did not pass")
        elif s["status"] == "PARTIAL" and lv["state"] == "YES":
            errors.append(f"{cid}: scenario {sid} is PARTIAL, so ADVERSARIALLY_TESTED cannot be YES")


def verify(root: Path, run: bool = False) -> dict:
    reg = json.loads((root / "experiments/stage25_33/CLAIM_REGISTRY.json").read_text())
    readme = (root / "README.md").read_text()
    errors, not_run = [], []
    ids = [c["id"] for c in reg["claims"]]
    if len(ids) != len(set(ids)):
        errors.append("duplicate claim ids")
    for cid in (*LOCKED, *REQUIRED):
        if cid not in ids:
            errors.append(f"{cid}: required claim is missing")
    hashes = reg.get("evidence_sha256", {})
    for rel in sorted(cited(reg) | set(hashes)):
        p = root / rel
        if rel not in hashes:
            errors.append(f"no recorded hash for evidence {rel}")
        elif p.is_file() and hashlib.sha256(p.read_bytes()).hexdigest() != hashes[rel]:
            errors.append(f"evidence changed since it was recorded: {rel}")
    m = re.search(r"^## RSI-X GUARDRAILS AND EVIDENCE BOUNDARIES$(.*?)(?=^## )", readme, re.S | re.M)
    section = m.group(1) if m else ""
    rows = {cells[1].strip(): cells[3].strip() for cells in (l.split("|") for l in section.split("\n### ")[0].splitlines())  # the claims table comes first
            if len(cells) >= 6}
    for c in reg["claims"]:
        cid = c["id"]
        for rel in c.get("required_evidence", []):
            if not (root / rel).exists():
                errors.append(f"{cid}: missing evidence {rel}")
        if cid in LOCKED and c["status"] != LOCKED[cid]:
            errors.append(f"{cid}: status {c['status']} is not permitted; expected {LOCKED[cid]}")
        if c["status"] not in ("PARTIAL", "NOT_SUPPORTED", "NOT_ESTABLISHED"):
            errors.append(f"{cid}: status {c['status']} is not permitted without outside verification")
        check_levels(root, c, errors)
        if "remediation" in c:
            check_remediation(root, c, errors)
        elif cid in REQUIRED[:3]:
            errors.append(f"{cid}: remediation steps are missing")
        shown = rows.get(c["readme_label"])
        if shown is None:
            errors.append(f"{cid}: README has no row '{c['readme_label']}'")
        elif not shown.startswith(c["status"].replace("_", " ")):
            errors.append(f"{cid}: README says '{shown}', registry says {c['status']}")
        if run:
            for cmd in c.get("verification_commands", []):
                rc = subprocess.run(cmd, cwd=root, shell=True, capture_output=True).returncode
                if rc == 3:
                    not_run.append(f"{cid}: {cmd}")
                elif rc:
                    errors.append(f"{cid}: command failed ({rc}): {cmd}")
    for label in sorted(set(rows) - {c["readme_label"] for c in reg["claims"]} - {"Claim", "---"}):
        errors.append(f"README row '{label}' is not in the registry")
    for line in README_LINES:
        if line not in section.lower():
            errors.append(f"README guardrails missing: {line}")
    return {"ok": not errors, "errors": errors, "claims_checked": len(ids), "commands_not_run": not_run}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument("--run", action="store_true")
    a = ap.parse_args()
    out = verify(Path(a.root).resolve(), a.run)
    print(json.dumps(out, indent=2))
    raise SystemExit(0 if out["ok"] else 1)
