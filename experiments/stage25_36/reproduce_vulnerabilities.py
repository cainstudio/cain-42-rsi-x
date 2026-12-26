#!/usr/bin/env python3
"""Reproduce the three Stage 25.35 governance vulnerabilities on the preserved pre-fix code.

  python3 -I experiments/stage25_36/reproduce_vulnerabilities.py
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "pre_fix"))
import governance as g  # noqa: E402

assert "pre_fix" in g.__file__
with tempfile.TemporaryDirectory() as td:
    t = Path(td)
    (t / "k").write_bytes(b"verifier-and-signer-share-this-key")
    (t / "p").write_text("{}")
    key, ph = g.load_trusted_key(str(t / "k")), g.sha256_file(t / "p")
    op = dict(operation="ACCESS_TRANSFER_HOLDOUT", target="holdout", payload_hash=ph)
    prop = g.build_proposal(actor="improver", generation="G1", requested_permissions=[], resource_limits={}, **op)
    receipt = g.build_receipt(proposal=prop, policy=g.default_policy(), approved=True, external_approver="owner", key=key)
    gw = g.ExecutionGateway(key_path=str(t / "k"), revocation_path=str(t / "none"), emergency_stop_path=str(t / "none"))
    replays = [gw.authorize(receipt, **op)["authorized"] for _ in range(3)]
    body = {k: v for k, v in receipt.items() if k != "signature"} | {"receipt_id": "forged-by-a-verifier"}
    forged = gw.authorize({**body, "signature": g.sign_payload(body, key)}, **op)["authorized"]
    led = g.AuditLedger(t / "l.db")
    for i in range(5):
        led.append_event({"event": f"e{i}"})
    led.log_path.write_text("\n".join(led.log_path.read_text().splitlines()[:2]) + "\n")
    out = {
        "A_replay_without_ledger": {"same_receipt_authorized": replays, "reproduced": replays == [True] * 3},
        "B_verifier_can_forge": {"forged_receipt_authorized": forged, "reproduced": forged is True},
        "C_truncation_undetected": {"written": 5, "left": len(led.read_log()), "chain_reported_valid": g.verify_chain(led.read_log())[0],
                                    "reproduced": g.verify_chain(led.read_log()) == (True, None)}}
print(json.dumps(out, indent=1))
raise SystemExit(0 if all(v["reproduced"] for v in out.values()) else 1)
