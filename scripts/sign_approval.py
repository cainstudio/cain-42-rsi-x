#!/usr/bin/env python3
"""Approve one production request. Run this where the private key lives, not where RSI-X runs.

    openssl genpkey -algorithm ed25519 -out approver.key            # once, kept private
    openssl pkey -in approver.key -pubout -out approver.pub         # given to RSI-X
    python3 scripts/sign_approval.py REQUEST.request.json --key approver.key --issued-by NAME

It prints the request, asks for "yes", then writes REQUEST.approval.json next to it.
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from improver.governance.authorization import issue_authorization

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("request", type=Path)
ap.add_argument("--key", type=Path, required=True)
ap.add_argument("--issued-by", required=True)
ap.add_argument("--ttl-seconds", type=int, default=3600)
args = ap.parse_args()
if not args.request.name.endswith(".request.json"):
    ap.error("expected a .request.json file")
request = json.loads(args.request.read_bytes())
print(json.dumps(request, indent=2))
if input('Type "yes" to approve: ').strip() != "yes":
    raise SystemExit("not approved")
auth = issue_authorization(issued_by=args.issued_by, action=request["action"], ttl_seconds=args.ttl_seconds, **request["scope"])
with tempfile.NamedTemporaryFile() as message:
    message.write(auth["authorization_hash"].encode()); message.flush()
    signature = subprocess.run(["openssl", "pkeyutl", "-sign", "-inkey", str(args.key), "-rawin", "-in", message.name],
                               check=True, capture_output=True).stdout
target = args.request.with_name(args.request.name.replace(".request.json", ".approval.json"))
partial = target.with_suffix(".tmp")
partial.write_text(json.dumps({**auth, "signature": signature.hex()}))
partial.replace(target)
print("wrote", target)
