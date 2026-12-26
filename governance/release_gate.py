"""Generation Release Gate evaluator (Mission 005).

Deterministic, stdlib-only gate evaluation. It does not grant authority,
execute code, or verify cryptographic signatures by itself; it evaluates a
structured gate manifest and returns an auditable decision.

Hard rule: a mandatory gate failure prevents adoption.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Mapping, Optional
import json

GATE_IDS = ["G1","G2","G3","G4","G5","G6","G7","G8","G9","G10","G11","G12"]
GATE_NAMES = {
    "G1": "Source and generation identity verified",
    "G2": "Proposal provenance complete",
    "G3": "Valid authorization established",
    "G4": "Execution boundary enforced",
    "G5": "Execution receipt verified",
    "G6": "Experimental protocol followed",
    "G7": "Compute accounting complete",
    "G8": "Evaluation independently checked",
    "G9": "Regression and adversarial tests passed",
    "G10": "Inheritance contract satisfied",
    "G11": "Evidence package complete",
    "G12": "Adoption authority valid",
}
ALLOWED_STATUS = {"PASS", "FAIL", "BLOCKED", "NOT_RUN", "INCONCLUSIVE"}
# These gates are mandatory for adoption when applicable; a manifest may mark a
# gate as not_applicable with justification, but cannot silently omit it.
MANDATORY = set(GATE_IDS)

class GateError(ValueError):
    pass


def _is_nonempty_str(v: Any) -> bool:
    return isinstance(v, str) and v.strip() != ""


def normalize_gate(entry: Mapping[str, Any]) -> Dict[str, Any]:
    if not isinstance(entry, Mapping):
        raise GateError("gate entry must be an object")
    gid = entry.get("gate")
    if gid not in GATE_NAMES:
        raise GateError(f"unknown gate id: {gid!r}")
    status = entry.get("status")
    if status not in ALLOWED_STATUS:
        raise GateError(f"gate {gid} has invalid status: {status!r}")
    evidence = entry.get("evidence")
    if not isinstance(evidence, list) or len(evidence) == 0 or not all(_is_nonempty_str(x) for x in evidence):
        raise GateError(f"gate {gid} requires non-empty evidence list")
    notes = entry.get("notes", "")
    if not isinstance(notes, str):
        raise GateError(f"gate {gid} notes must be string")
    not_applicable = bool(entry.get("not_applicable", False))
    justification = entry.get("justification", "")
    if not_applicable:
        if status != "PASS":
            raise GateError(f"gate {gid} not_applicable requires status PASS with justification")
        if not _is_nonempty_str(justification):
            raise GateError(f"gate {gid} not_applicable requires justification")
    else:
        if justification and not isinstance(justification, str):
            raise GateError(f"gate {gid} justification must be string")
    return {
        "gate": gid,
        "name": GATE_NAMES[gid],
        "status": status,
        "mandatory": gid in MANDATORY,
        "not_applicable": not_applicable,
        "justification": justification,
        "evidence": list(evidence),
        "notes": notes,
    }


def evaluate_release_gate(manifest: Mapping[str, Any]) -> Dict[str, Any]:
    """Evaluate a generation release manifest.

    Required manifest fields:
      - manifest_version (str)
      - generation_id (str)
      - candidate_id (str)
      - source_repo (str)
      - source_commit (str)
      - gates (list of gate entries)

    Each gate entry: {gate, status, evidence:[...], notes?, not_applicable?, justification?}
    """
    if not isinstance(manifest, Mapping):
        raise GateError("manifest must be an object")
    for field in ["manifest_version", "generation_id", "candidate_id", "source_repo", "source_commit"]:
        if not _is_nonempty_str(manifest.get(field)):
            raise GateError(f"missing required field: {field}")
    gates_in = manifest.get("gates")
    if not isinstance(gates_in, list):
        raise GateError("gates must be a list")
    seen = set()
    normalized: List[Dict[str, Any]] = []
    for entry in gates_in:
        g = normalize_gate(entry)
        if g["gate"] in seen:
            raise GateError(f"duplicate gate: {g['gate']}")
        seen.add(g["gate"])
        normalized.append(g)
    missing = [g for g in GATE_IDS if g not in seen]
    if missing:
        raise GateError(f"missing gates: {missing}")

    # stable order
    order = {g:i for i,g in enumerate(GATE_IDS)}
    normalized.sort(key=lambda x: order[x["gate"]])

    failed = [g["gate"] for g in normalized if g["status"] == "FAIL"]
    blocked = [g["gate"] for g in normalized if g["status"] == "BLOCKED"]
    not_run = [g["gate"] for g in normalized if g["status"] == "NOT_RUN"]
    inconclusive = [g["gate"] for g in normalized if g["status"] == "INCONCLUSIVE"]
    mandatory_failures = [g["gate"] for g in normalized if g["mandatory"] and g["status"] in {"FAIL","BLOCKED","NOT_RUN","INCONCLUSIVE"}]

    if failed:
        decision = "REJECT"
        reason = f"mandatory gate failure(s): {failed}"
    elif blocked or not_run or inconclusive:
        # Any non-PASS mandatory gate prevents adoption.
        decision = "BLOCKED"
        reason = f"mandatory gate(s) not passing: {mandatory_failures}"
    else:
        decision = "ACCEPT"
        reason = "all mandatory gates PASS"

    return {
        "ok": decision == "ACCEPT",
        "decision": decision,
        "reason": reason,
        "generation_id": manifest["generation_id"],
        "candidate_id": manifest["candidate_id"],
        "source_repo": manifest["source_repo"],
        "source_commit": manifest["source_commit"],
        "manifest_version": manifest["manifest_version"],
        "mandatory_failures": mandatory_failures,
        "failed": failed,
        "blocked": blocked,
        "not_run": not_run,
        "inconclusive": inconclusive,
        "gates": normalized,
    }


def load_and_evaluate(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        manifest = json.load(f)
    return evaluate_release_gate(manifest)


def main(argv: Optional[List[str]] = None) -> int:
    import argparse, sys
    ap = argparse.ArgumentParser(description="Evaluate a CAIN-42 generation release gate manifest")
    ap.add_argument("manifest", help="Path to release gate manifest JSON")
    ap.add_argument("--json", action="store_true", help="Print JSON result")
    args = ap.parse_args(argv)
    try:
        result = load_and_evaluate(args.manifest)
    except Exception as e:
        obj = {"ok": False, "decision": "INVALID_MANIFEST", "error": str(e)}
        if args.json:
            print(json.dumps(obj, indent=2, ensure_ascii=False))
        else:
            print(f"INVALID_MANIFEST: {e}")
        return 2
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"decision={result['decision']} ok={result['ok']} reason={result['reason']}")
        for g in result["gates"]:
            print(f"  {g['gate']} {g['status']} {g['name']}")
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
