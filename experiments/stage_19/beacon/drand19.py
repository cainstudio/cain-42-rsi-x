"""drand 'default' chain (League of Entropy, 30 s rounds). fetch: same round from independent relays, must agree.
verify: randomness == sha256(signature) (stdlib) and the BLS12-381 threshold signature over sha256(prev_sig || round) (needs py_ecc)."""
import hashlib, json, sys, urllib.request
CHAIN = "8990e7a9aaed2ffed73dbd7092123d6f289930540d7651336225dc172e51b2ce"; GENESIS, PERIOD = 1595431050, 30
PUBKEY = "868f005eb8e6e4ca0a47c8a77ceaa5309a47978a7c71bc5cce96366b5d7a569937c529eeda66c7293784a9402801af31"
RELAYS = ["https://api.drand.sh", "https://drand.cloudflare.com", "https://api2.drand.sh", "https://api3.drand.sh"]
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "beacon-check"}), timeout=15))
def round_time(r): return GENESIS + (r - 1) * PERIOD
def round_at(t): return -(-(int(t) - GENESIS) // PERIOD) + 1          # first round published at or after t
def fetch(r):
    out, err = {}, {}
    for b in RELAYS:
        try: out[b] = get(f"{b}/{CHAIN}/public/{r}")
        except Exception as e: err[b] = repr(e)[:100]
    vals = {(v["round"], v["randomness"], v["signature"], v["previous_signature"]) for v in out.values()}
    if len(out) < 2 or len(vals) != 1: raise SystemExit(f"beacon not confirmed by >=2 agreeing relays: {len(out)} ok, {len(vals)} distinct, {err}")
    return {**next(iter(out.values())), "chain": CHAIN, "scheduled_unix": round_time(r), "relays_agreeing": sorted(out), "relay_errors": err}
def check_hash(b): return hashlib.sha256(bytes.fromhex(b["signature"])).hexdigest() == b["randomness"]
def check_bls(b):
    from py_ecc.bls.hash_to_curve import hash_to_G2; from py_ecc.bls.point_compression import decompress_G1, decompress_G2; from py_ecc.optimized_bls12_381 import G1, pairing
    msg = hashlib.sha256(bytes.fromhex(b["previous_signature"]) + b["round"].to_bytes(8, "big")).digest(); s = bytes.fromhex(b["signature"])
    H = hash_to_G2(msg, b"BLS_SIG_BLS12381G2_XMD:SHA-256_SSWU_RO_NUL_", hashlib.sha256); sig = decompress_G2((int.from_bytes(s[:48], "big"), int.from_bytes(s[48:], "big")))
    return pairing(sig, G1) == pairing(H, decompress_G1(int(PUBKEY, 16)))
if __name__ == "__main__":
    b = fetch(int(sys.argv[1])); print(json.dumps(b, indent=1)); print("sha256(signature)==randomness", check_hash(b))
    try: print("BLS signature valid", check_bls(b)); print("tampered round rejected", not check_bls({**b, "round": b["round"] + 1}))
    except ImportError: print("BLS check skipped: py_ecc not installed")
