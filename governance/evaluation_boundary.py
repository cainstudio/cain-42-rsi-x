"""Governed evaluation boundary (Mission 007 / 006A).

Default mode is exploratory (legacy-compatible). Governed/confirmatory modes
fail closed for the retired evaluator and require minimal manifest + gate evidence.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional

from .release_gate import evaluate_release_gate, GateError

RETIRED_EVALUATORS = {
    "improver/evaluation_engine/evaluator.py",
    "improver.evaluation_engine.evaluator",
}
ALLOWED_MODES = {"exploratory", "governed", "confirmatory"}


class EvaluationBoundaryError(PermissionError):
    pass


def resolve_mode(mode: Optional[str] = None) -> str:
    m = (mode or os.environ.get("CAIN42_EVALUATION_MODE", "exploratory")).strip().lower()
    if m not in ALLOWED_MODES:
        raise EvaluationBoundaryError(f"UNKNOWN_EVALUATION_MODE:{m}")
    return m


def assert_evaluator_allowed(evaluator_id: str, *, mode: Optional[str] = None) -> str:
    resolved = resolve_mode(mode)
    eid = (evaluator_id or "").strip()
    if resolved in {"governed", "confirmatory"}:
        if eid in RETIRED_EVALUATORS:
            raise EvaluationBoundaryError(
                f"RETIRED_EVALUATOR_BLOCKED:{eid}:mode={resolved}"
            )
        if not eid:
            raise EvaluationBoundaryError("EVALUATOR_ID_REQUIRED")
    return resolved


def validate_experiment_manifest(manifest: Mapping[str, Any]) -> Dict[str, Any]:
    if not isinstance(manifest, Mapping):
        raise EvaluationBoundaryError("MANIFEST_NOT_OBJECT")
    required = [
        "manifest_version", "experiment_id", "run_id", "generation_id",
        "candidate_id", "source_repo", "source_commit", "evaluator_id",
        "protocol_version", "seed",
    ]
    missing = [k for k in required if manifest.get(k) in (None, "")]
    if missing:
        raise EvaluationBoundaryError(f"MANIFEST_MISSING_FIELDS:{missing}")
    mode = resolve_mode(str(manifest.get("mode", "exploratory")))
    evaluator_id = str(manifest["evaluator_id"])
    assert_evaluator_allowed(evaluator_id, mode=mode)
    return {"ok": True, "mode": mode, "evaluator_id": evaluator_id}


def require_governed_release(manifest: Mapping[str, Any], gate_manifest: Mapping[str, Any]) -> Dict[str, Any]:
    mode = resolve_mode(str(manifest.get("mode", "exploratory")))
    if mode not in {"governed", "confirmatory"}:
        return {"ok": True, "mode": mode, "gate_decision": "NOT_REQUIRED"}
    info = validate_experiment_manifest(manifest)
    try:
        gate = evaluate_release_gate(gate_manifest)
    except GateError as e:
        raise EvaluationBoundaryError(f"INVALID_GATE_MANIFEST:{e}") from e
    if gate["decision"] != "ACCEPT":
        raise EvaluationBoundaryError(f"RELEASE_GATE_NOT_ACCEPTED:{gate['decision']}")
    # bind manifest to gate identity
    if str(gate_manifest.get("generation_id")) != str(manifest.get("generation_id")):
        raise EvaluationBoundaryError("GENERATION_ID_MISMATCH")
    if str(gate_manifest.get("candidate_id")) != str(manifest.get("candidate_id")):
        raise EvaluationBoundaryError("CANDIDATE_ID_MISMATCH")
    if str(gate_manifest.get("source_commit")) != str(manifest.get("source_commit")):
        raise EvaluationBoundaryError("SOURCE_COMMIT_MISMATCH")
    return {"ok": True, "mode": info["mode"], "gate_decision": gate["decision"], "gate": gate}
