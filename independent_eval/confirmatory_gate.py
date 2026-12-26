#!/usr/bin/env python3
"""Lists what stops a proposed confirmatory run. It can refuse; it can never approve.

Usage: python3 -m independent_eval.confirmatory_gate PREREGISTRATION.json
With nothing left to refuse, the result is HUMAN_REVIEW_REQUIRED, and a live signed grant is still needed.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from typing import Any, Dict

from .external_custody import assess

ROOT = Path(__file__).resolve().parents[1]
STATUS = ROOT / "improver/evaluation_engine/EVALUATOR_STATUS.json"


def _inside(root: Path, rel: Any) -> Path | None:
    p = (root / rel).resolve() if isinstance(rel, str) and rel else None
    return p if p is not None and p.is_relative_to(root.resolve()) and p.is_file() else None


def check(prereg: Dict[str, Any], root: Path = ROOT) -> Dict[str, Any]:
    no = []
    unsafe = {e["sha256"]: e["status"] for e in json.loads(STATUS.read_text())["evaluators"]}
    scorers = prereg.get("scoring_code")
    if not isinstance(scorers, dict) or not scorers:
        no.append("scoring_code_not_declared")
    else:
        for rel, sha in sorted(scorers.items()):
            p = _inside(root, rel)
            actual = hashlib.sha256(p.read_bytes()).hexdigest() if p else None
            if actual is None or actual != sha:
                no.append(f"scoring_code_missing_or_changed:{rel}")
            if sha in unsafe or actual in unsafe:
                no.append(f"evaluator_unsafe_for_confirmatory_use:{rel}")
            if not rel.startswith("independent_eval/"):
                no.append(f"scoring_code_outside_isolated_evaluator:{rel}")
    if prereg.get("status") != "FROZEN" or not prereg.get("frozen_at_utc"):
        no.append("preregistration_not_frozen")
    if prereg.get("task_pairing") != "IDENTICAL_TASKS_ALL_ARMS":
        no.append("arms_not_evaluated_on_identical_tasks")
    sesoi = prereg.get("sesoi") if isinstance(prereg.get("sesoi"), dict) else {}
    reviews = [json.loads(p.read_text()) for p in (_inside(root, r) for r in sesoi.get("reviews", [])) if p]
    names = {str(r.get("reviewer", "")).strip().lower() for r in reviews if r.get("sesoi_justified") is True} - {""}
    if not isinstance(sesoi.get("value"), (int, float)) or isinstance(sesoi.get("value"), bool) or sesoi["value"] <= 0 or len(names) < 2:
        no.append("sesoi_not_justified_by_two_reviewers")
    if assess(root / str(prereg.get("custody_evidence", "experiments/stage25_35/external_custody")))["status"] == "NOT_ESTABLISHED":
        no.append("holdout_not_in_external_custody")
    return {"result": "REFUSED" if no else "HUMAN_REVIEW_REQUIRED", "reasons": no}


if __name__ == "__main__":
    out = check(json.loads(Path(sys.argv[1]).read_text()))
    print(json.dumps(out, indent=1))
    raise SystemExit(bool(out["reasons"]))
