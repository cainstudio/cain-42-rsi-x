#!/usr/bin/env python3
"""Standalone verifier for version 2 receipts and anchored ledgers. Imports nothing from governance/.

  governance_verifier_v2.py --trust-store T --ledger L.jsonl --checkpoint C.json [--receipt R.json ...]

It needs public keys only. The checkpoint must come straight from the checkpoint authority: one that was
stored beside the ledger shows no more than that the two agree with each other.
"""
import argparse
import base64
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path


def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def signed_by(keys, role, rtype, body, sig, kid, at):
    k = next((x for x in keys if x["key_id"] == kid), None)
    if k is None:
        return "unknown_signing_key"
    der = base64.b64decode("".join(k["public_key_pem"].strip().splitlines()[1:-1]))
    if "ed25519:" + hashlib.sha256(der).hexdigest() != kid or k["role"] != role:
        return "signing_key_mismatch"
    if k["status"] == "REVOKED":
        return "signing_key_revoked"
    if not k["not_before_utc"] <= at < k["not_after_utc"]:
        return "signing_key_outside_validity"
    fds = []
    for data in (canon({"type": rtype, "body": body}), bytes.fromhex(sig), k["public_key_pem"].encode()):
        fd = os.memfd_create("v")
        os.write(fd, data)
        fds.append(fd)
    r = subprocess.run(["openssl", "pkeyutl", "-verify", "-rawin", "-pubin", "-inkey", f"/dev/fd/{fds[2]}", "-sigfile",
                        f"/dev/fd/{fds[1]}", "-in", f"/dev/fd/{fds[0]}"], pass_fds=fds, capture_output=True)
    for fd in fds:
        os.close(fd)
    return None if r.returncode == 0 else "invalid_signature"


def verify(store, lines, checkpoint, receipts):
    errors, prev, entries = [], "0" * 64, [json.loads(x) for x in lines if x.strip()]
    for i, e in enumerate(entries):
        body = {k: v for k, v in e.items() if k != "entry_hash"}
        if e.get("seq") != i or e.get("prev_hash") != prev or e.get("entry_hash") != hashlib.sha256(canon(body)).hexdigest():
            errors.append(f"ledger_chain_invalid_at_{i}")
            break
        prev = e["entry_hash"]
    if not entries or entries[0].get("event") != "LEDGER_CREATED":
        return errors + ["ledger_has_no_identity"]
    c = checkpoint["body"]
    bad = signed_by(store["keys"], "checkpoint", "cain42.ledger_checkpoint.v1", c, checkpoint["signature"],
                    checkpoint["key_id"], c["issued_at_utc"])
    if bad:
        errors.append(f"checkpoint_{bad}")
    if c["ledger_id"] != entries[0]["ledger_id"]:
        errors.append("checkpoint_for_other_ledger")
    elif c["seq"] >= len(entries):
        errors.append("ledger_truncated_or_rolled_back")
    elif c["head"] != entries[c["seq"]]["entry_hash"]:
        errors.append("ledger_diverges_from_checkpoint")
    elif c["seq"] != len(entries) - 1:
        errors.append("ledger_continues_past_checkpoint")
    for r in receipts:
        rid, body = r.get("receipt_id"), {k: v for k, v in r.items() if k != "signature"}
        bad = "unsupported_receipt" if r.get("receipt_version") != 2 or r.get("signature_alg") != "Ed25519" else signed_by(
            store["keys"], "receipt", "cain42.execution_receipt.v2", body, r["signature"], r["signer_key_id"], r["issued_at_utc"])
        if bad:
            errors.append(f"{rid}: {bad}")
        ev = [e for e in entries if e.get("receipt_id") == rid]
        if not ev or ev[0].get("receipt_hash") != hashlib.sha256(canon(r)).hexdigest():
            errors.append(f"{rid}: not_recorded_in_ledger")
        if sum(e["event"] == "RECEIPT_CONSUMED" for e in ev) > 1:
            errors.append(f"{rid}: consumed_more_than_once")
    return errors


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--trust-store", required=True)
    ap.add_argument("--ledger", required=True)
    ap.add_argument("--checkpoint", required=True)
    ap.add_argument("--receipt", action="append", default=[])
    a = ap.parse_args()
    try:
        errs = verify(json.loads(Path(a.trust_store).read_text()), Path(a.ledger).read_text().splitlines(),
                      json.loads(Path(a.checkpoint).read_text()), [json.loads(Path(p).read_text()) for p in a.receipt])
    except (KeyError, TypeError, ValueError, OSError) as exc:
        errs = [f"unreadable_evidence:{type(exc).__name__}"]
    print(json.dumps({"ok": not errs, "errors": errs}))
    sys.exit(bool(errs))
