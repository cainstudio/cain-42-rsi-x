"""Independent governance verifier for CAIN-42 RSI-X.

This module verifies receipts, signatures, hash chain, and Merkle proofs.
It intentionally does NOT import the improver/scoring implementation.
It can be run as: python -m governance.verifier --ledger ... --trust-roots ... --receipts ...
"""
from __future__ import annotations
import argparse, json, os, sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

from .crypto import hash_obj, verify_obj, pub_from_hex, verify_merkle_proof, merkle_root, sha256_hex, canonical_json


def load_json(p: Path) -> Any:
    return json.loads(p.read_text())


def load_jsonl(p: Path) -> List[Dict[str, Any]]:
    entries = []
    for line in p.read_text().splitlines():
        line = line.strip()
        if line:
            entries.append(json.loads(line))
    return entries


def verify_ledger(entries: List[Dict[str, Any]]) -> Tuple[bool, List[str]]:
    errors = []
    prev = "0" * 64
    for i, e in enumerate(entries):
        body = {k: v for k, v in e.items() if k != "entry_hash"}
        expected = hash_obj(body)
        if e.get("entry_hash") != expected:
            errors.append(f"seq {i}: entry_hash mismatch")
        if e.get("seq") != i:
            errors.append(f"seq {i}: seq mismatch")
        if e.get("prev_hash") != prev:
            errors.append(f"seq {i}: prev_hash mismatch")
        prev = e.get("entry_hash", "BROKEN")
    return len(errors) == 0, errors


def verify_receipt(receipt: Dict[str, Any], trusted_pubkeys: Dict[str, str]) -> Tuple[bool, List[str]]:
    errors = []
    required = ["schema","receipt_id","proposal_id","proposal_hash","decision_id","actor","generation",
                "action","target","payload_hash","policy_version","policy_hash","granted_permissions",
                "resource_limits","issued_at","expires_at","nonce","governor","governor_pubkey_hex",
                "execution_status","signature"]
    for k in required:
        if k not in receipt:
            errors.append(f"missing field: {k}")
    if errors:
        return False, errors
    if receipt["schema"] != "cain42.rsix.receipt.v1":
        errors.append(f"bad schema: {receipt['schema']}")
    gov = receipt["governor"]
    pub_hex = receipt["governor_pubkey_hex"]
    trusted = trusted_pubkeys.get(gov)
    if not trusted:
        errors.append(f"untrusted governor: {gov}")
    elif trusted != pub_hex:
        errors.append("governor pubkey mismatch vs trust root")
    try:
        pub = pub_from_hex(pub_hex)
        body = {k: v for k, v in receipt.items() if k != "signature"}
        if not verify_obj(pub, body, receipt["signature"]):
            errors.append("invalid signature")
    except Exception as e:
        errors.append(f"signature verification error: {e}")
    # payload hash self-consistency (receipt binds to payload_hash; caller may also supply payload)
    return len(errors) == 0, errors


def verify_receipt_payload_binding(receipt: Dict[str, Any], payload: Dict[str, Any]) -> Tuple[bool, str]:
    actual = hash_obj(payload)
    if receipt.get("payload_hash") != actual:
        return False, f"payload_hash mismatch: receipt={receipt.get('payload_hash')} actual={actual}"
    return True, "ok"


def verify_inclusion_proof(proof_obj: Dict[str, Any]) -> Tuple[bool, str]:
    ok = verify_merkle_proof(proof_obj["entry_hash"], proof_obj["proof"], proof_obj["root"])
    return ok, "ok" if ok else "merkle proof invalid"


def main(argv=None):
    ap = argparse.ArgumentParser(description="CAIN-42 RSI-X independent governance verifier")
    ap.add_argument("--ledger", required=True, help="Path to audit ledger JSONL")
    ap.add_argument("--trust-roots", required=True, help="Path to trust roots JSON")
    ap.add_argument("--receipts", nargs="*", default=[], help="Receipt JSON files to verify")
    ap.add_argument("--policy", help="Policy JSON to hash-check")
    ap.add_argument("--expected-policy-hash", help="Expected policy hash")
    args = ap.parse_args(argv)

    report: Dict[str, Any] = {"ok": True, "checks": []}
    def check(name: str, ok: bool, detail: Any=""):
        report["checks"].append({"name": name, "ok": ok, "detail": detail})
        if not ok:
            report["ok"] = False
        print(("PASS" if ok else "FAIL") + f"  {name}" + (f"  {detail}" if detail else ""))

    entries = load_jsonl(Path(args.ledger))
    ok, errs = verify_ledger(entries)
    check("ledger.hash_chain", ok, errs)

    roots = merkle_root([e["entry_hash"] for e in entries])
    check("ledger.merkle_root_computable", True, roots)

    trust = load_json(Path(args.trust_roots))
    pubkeys = trust.get("governors", trust)

    for rp in args.receipts:
        r = load_json(Path(rp))
        ok, errs = verify_receipt(r, pubkeys)
        check(f"receipt.{Path(rp).name}", ok, errs)

    if args.policy:
        pol = load_json(Path(args.policy))
        ph = hash_obj(pol)
        check("policy.hash", True, ph)
        if args.expected_policy_hash:
            check("policy.hash_matches_expected", ph == args.expected_policy_hash,
                  {"actual": ph, "expected": args.expected_policy_hash})

    print(json.dumps({"overall": "PASS" if report["ok"] else "FAIL"}, indent=2))
    return 0 if report["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
