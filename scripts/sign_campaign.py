#!/usr/bin/env python3
"""For the approver, on the approver's own machine: read a campaign request, decide, and sign it. Needs only Python and openssl.

    python3 sign_campaign.py REQUEST.json --key approver.key --identity NAME --hours 12 --to TOKEN.json

Compare the commit, the protocol and the limits with what you want to allow; the program shows them and asks. Keep the key away from the
machine that runs campaigns. This program makes no keys.
"""
import argparse, hashlib, json, secrets, subprocess, sys, tempfile, time, uuid
canon = lambda x: json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def sign(request, key, identity, seconds, now=None):
    pem = subprocess.run(["openssl", "pkey", "-in", str(key), "-pubout"], check=True, capture_output=True).stdout; mine = hashlib.sha256(pem).hexdigest(); now = int(time.time()) if now is None else now
    if request["approver_key_sha256"] != mine:
        raise SystemExit("this request names another approver key")
    body = {"schema": request["schema"], "authorization_id": f"auth-{uuid.uuid4().hex}", "campaign_id": request["campaign_id"], "action_type": request["action_type"], "nonce": secrets.token_hex(32), "single_use": True,
            "binding": request["binding"], "approver": {"identity": identity, "key_algorithm": "ed25519", "public_key_sha256": mine}, "validity": {"issued_at_utc": now, "expires_at_utc": now + seconds, "max_clock_skew_seconds": 5}}
    sha = hashlib.sha256(canon(body)).hexdigest(); message = "rsix.campaign_authorization.v2:" + sha
    with tempfile.NamedTemporaryFile() as f:
        f.write(message.encode()); f.flush(); signature = subprocess.run(["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", str(key), "-in", f.name], check=True, capture_output=True).stdout.hex()
    return {**body, "payload_sha256": sha, "signature": {"algorithm": "ed25519", "signed_message": message, "signature_hex": signature}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument("request"); ap.add_argument("--key", required=True); ap.add_argument("--identity", required=True)
    ap.add_argument("--hours", type=float, default=12); ap.add_argument("--to", required=True); a = ap.parse_args()
    if not 0 < a.hours <= 24: raise SystemExit("a token holds for at most 24 hours")
    request = json.load(open(a.request)); print(json.dumps(request, indent=1))
    if not sys.stdin.isatty(): raise SystemExit("a person has to decide this at a terminal")
    if input(f"Type the campaign's name to allow {request['action_type']} once: ") != request["campaign_id"]: raise SystemExit("not signed")
    with open(a.to, "x") as f: f.write(json.dumps(sign(request, a.key, a.identity, int(a.hours * 3600)), indent=1) + "\n")


if __name__ == "__main__":
    main()
