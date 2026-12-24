"""Local, versioned binding for evaluator and adoption artifacts; not an authorization."""
import hashlib
import json

from improver.invention_engine.sandbox import validate_source


def digest(value):
    raw = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                     allow_nan=False).encode("ascii")
    return hashlib.sha256(raw).hexdigest()


def evidence(mechanism, policy, suite, seeds, result):
    if result.get("mechanism_id") != mechanism.get("id"):
        raise ValueError("evaluation mechanism ID mismatch")
    if mechanism.get("kind") == "program":
        validate_source(mechanism.get("code"))
    return {name: digest(value) for name, value in {
        "mechanism": mechanism, "policy": policy, "suite": suite, "seeds": seeds, "result": result,
    }.items()}


def bind_adoption(generation, parent, incumbent, adopted, policy_before, policy_after, suite, seeds,
                  evaluation, evaluated_binding):
    if evidence(adopted, policy_after, suite, seeds, evaluation) != evaluated_binding:
        raise ValueError("adoption artifact does not match evaluation")
    if digest(parent) != digest(incumbent):
        raise ValueError("incumbent differs from immediate parent")
    return {"schema": "rsix.adoption-binding.v1", "generation": generation, "parent": digest(parent),
            "policy_before": digest(policy_before), "evaluation": evaluated_binding}
