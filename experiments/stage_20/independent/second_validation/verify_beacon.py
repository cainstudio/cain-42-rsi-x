"""Check the held-out key end to end without campaign code. Stdlib only, needs network for --live.
usage: verify_beacon.py beacon.json prereg.json final_ledger.jsonl FINAL_ROUND.json [--live]
Checks: randomness = sha256(signature); round time after the announcement; key = sha256(randomness || sha256(prereg)); --live compares with two public relays."""
import sys, json, hashlib, urllib.request
CH = "8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce"; GENESIS, PERIOD = 1595431050, 30          # drand default chain
b, L, A = json.load(open(sys.argv[1])), json.loads(open(sys.argv[3]).readline())["body"], json.load(open(sys.argv[4])); p = hashlib.sha256(open(sys.argv[2], "rb").read()).digest(); bad = 0
def ck(n, ok, d=""):
    global bad; bad += not ok; print("PASS" if ok else "FAIL", n, d)
rnd, rand, sig = int(b["round"]), b["randomness"], b["signature"]; t = GENESIS+(rnd-1)*PERIOD
ck("randomness is sha256 of the signature", hashlib.sha256(bytes.fromhex(sig)).hexdigest() == rand); ck("round matches the announcement and the ledger", rnd == A["round"] == L["round"], str(rnd))
ck("round published after the announcement", t >= A["announced_unix"]+json.load(open(sys.argv[2]))["beacon_min_lead_s"], f"{t-A['announced_unix']} s later"); ck("held-out key derives from beacon and preregistration", hashlib.sha256(bytes.fromhex(rand)+p).hexdigest() == L["key"]); ck("evaluation started after the round", L["started_unix"] >= t, f"{L['started_unix']-t} s")
if "--live" in sys.argv:
    for h in ("https://api.drand.sh", "https://drand.cloudflare.com"):
        try: r = json.load(urllib.request.urlopen(urllib.request.Request(f"{h}/{CH}/public/{rnd}", headers={"User-Agent": "verify"}), timeout=20)); ck("live relay agrees "+h, r["randomness"] == rand and r["signature"] == sig)
        except Exception as e: print("NOT RUN live relay", h, type(e).__name__)
print("NOTE: the BLS signature itself is not verified here"); sys.exit(bad > 0)
