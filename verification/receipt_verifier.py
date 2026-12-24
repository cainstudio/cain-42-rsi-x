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

def verify_receipt(r, signing_key=None):
    errors = []
    if r.get("schema") != "rsix.execution_receipt.v1":
        errors.append("bad_schema")
    body = dict(r)
    sig = body.pop("signature", None)
    receipt_hash = body.pop("receipt_hash", None)
    if not receipt_hash:
        errors.append("missing_receipt_hash")
    else:
        if sha256_obj(body) != receipt_hash:
            errors.append("receipt_hash_mismatch")
    iso = r.get("isolation") or {}
    req = iso.get("required_profile")
    actual = iso.get("actual_profile")
    if req not in RANK: errors.append("bad_required_profile")
    if actual not in RANK: errors.append("bad_actual_profile")
    if req in RANK and actual in RANK:
        sat = RANK[actual] >= RANK[req]
        if iso.get("satisfies_required") != sat:
            errors.append("satisfies_required_mismatch")
        if not sat and not r.get("rejection_reason"):
            errors.append("unsatisfied_profile_missing_rejection")
    # signature
    if isinstance(sig, dict):
        status = sig.get("status")
        if status == "NOT_CONFIGURED":
            pass
        elif status == "SIGNED_LOCAL_DEV":
            if not signing_key:
                errors.append("signature_key_required")
            else:
                expected = hmac.new(signing_key.encode(), str(receipt_hash).encode(), hashlib.sha256).hexdigest()
                if not hmac.compare_digest(expected, str(sig.get("signature",""))):
                    errors.append("invalid_signature")
        else:
            errors.append("unsupported_signature_status")
    else:
        errors.append("missing_signature")
    return {"ok": len(errors)==0, "errors": errors}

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
