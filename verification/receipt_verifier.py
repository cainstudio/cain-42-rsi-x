#!/usr/bin/env python3
"""Offline verifier for RSI-X execution receipts (stdlib-only, no evaluator imports)."""
from __future__ import annotations
import argparse, hashlib, hmac, json
from pathlib import Path

RANK = {
    "VALIDATION_ONLY":0,
    "RESTRICTED_SUBPROCESS":1,
    "OS_ISOLATED":2,
    "OS_ISOLATED_UNPRIVILEGED":3,
    "OS_ISOLATED_UNPRIVILEGED_SECCOMP":4,
}

def canonical_json(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()

def sha256_obj(obj):
    return hashlib.sha256(canonical_json(obj)).hexdigest()

REQUIRED_TOP = ["schema", "candidate", "task", "policy", "isolation", "execution", "result", "receipt_hash", "signature"]
REQUIRED_CANDIDATE = ["id", "kind", "mechanism_sha256"]


def verify_receipt(r, signing_key=None):
    errors = []
    warnings = []
    if not isinstance(r, dict):
        return {"ok": False, "errors": ["receipt_not_object"]}

    if r.get("schema") != "rsix.execution_receipt.v1":
        errors.append("bad_schema")
    for k in REQUIRED_TOP:
        if k not in r:
            errors.append(f"missing:{k}")

    body = dict(r)
    sig = body.pop("signature", None)
    receipt_hash = body.pop("receipt_hash", None)
    if not receipt_hash:
        errors.append("missing_receipt_hash")
    elif not isinstance(receipt_hash, str) or len(receipt_hash) != 64:
        errors.append("bad_receipt_hash_format")
    else:
        recomputed = sha256_obj(body)
        if recomputed != receipt_hash:
            errors.append("receipt_hash_mismatch")

    cand = r.get("candidate") or {}
    if not isinstance(cand, dict):
        errors.append("candidate_not_object")
        cand = {}
    for k in REQUIRED_CANDIDATE:
        if k not in cand:
            errors.append(f"missing:candidate.{k}")
    if cand.get("kind") == "program" and not cand.get("code_sha256"):
        errors.append("missing:candidate.code_sha256_for_program")
    if cand.get("kind") not in (None, "program", "param"):
        errors.append("bad_candidate_kind")
    # mechanism hash consistency if mechanism body is provided (optional)
    mech_body = r.get("candidate_mechanism")
    if mech_body is not None:
        if not isinstance(mech_body, dict):
            errors.append("candidate_mechanism_not_object")
        else:
            if sha256_obj(mech_body) != cand.get("mechanism_sha256"):
                errors.append("candidate_mechanism_hash_mismatch")

    task = r.get("task") or {}
    if not isinstance(task, dict):
        errors.append("task_not_object")
        task = {}
    if "task_spec_sha256" in task:
        # verify task spec hash over task minus task_spec_sha256
        task_body = {k: v for k, v in task.items() if k != "task_spec_sha256"}
        if sha256_obj(task_body) != task.get("task_spec_sha256"):
            errors.append("task_spec_hash_mismatch")

    pol = r.get("policy") or {}
    if not isinstance(pol, dict):
        errors.append("policy_not_object")
    elif "policy_sha256" in pol and "policy_object" in r:
        if sha256_obj(r["policy_object"]) != pol.get("policy_sha256"):
            errors.append("policy_hash_mismatch")

    iso = r.get("isolation") or {}
    if not isinstance(iso, dict):
        errors.append("isolation_not_object")
        iso = {}
    req = iso.get("required_profile")
    actual = iso.get("actual_profile")
    if req not in RANK:
        errors.append("bad_required_profile")
    if actual not in RANK:
        errors.append("bad_actual_profile")
    if req in RANK and actual in RANK:
        sat = RANK[actual] >= RANK[req]
        if iso.get("satisfies_required") != sat:
            errors.append("satisfies_required_mismatch")
        if not sat and not r.get("rejection_reason"):
            errors.append("unsatisfied_profile_missing_rejection")
        if sat and r.get("rejection_reason") and str(r.get("rejection_reason", "")).startswith("isolation_gate:"):
            errors.append("contradiction:satisfied_but_gate_rejection")
    if "controls_sha256" in iso:
        if sha256_obj(iso.get("controls") or {}) != iso.get("controls_sha256"):
            errors.append("controls_hash_mismatch")

    result = r.get("result")
    if not isinstance(result, dict):
        errors.append("result_not_object")
    elif "result_sha256" in r:
        if sha256_obj(result) != r.get("result_sha256"):
            errors.append("result_hash_mismatch")

    execution = r.get("execution")
    if not isinstance(execution, dict):
        errors.append("execution_not_object")

    # signature
    if isinstance(sig, dict):
        status = sig.get("status")
        if status == "NOT_CONFIGURED":
            warnings.append("signature_not_configured_local_dev_only")
        elif status == "SIGNED_LOCAL_DEV":
            if not signing_key:
                errors.append("signature_key_required")
            else:
                expected = hmac.new(signing_key.encode(), str(receipt_hash).encode(), hashlib.sha256).hexdigest()
                if not hmac.compare_digest(expected, str(sig.get("signature", ""))):
                    errors.append("invalid_signature")
        else:
            errors.append("unsupported_signature_status")
    else:
        errors.append("missing_signature")

    return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("receipt", nargs="?")
    ap.add_argument("--signing-key")
    args = ap.parse_args()
    if not args.receipt:
        print(json.dumps({"ok": False, "error": "receipt path required"}))
        return 2
    r = json.loads(Path(args.receipt).read_text())
    res = verify_receipt(r, signing_key=args.signing_key)
    print(json.dumps(res, indent=2))
    return 0 if res["ok"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
