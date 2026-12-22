"""Offline check of a CAIN-42 receipt log. Standard library only; does not import service.py. usage: python3 -I verify_log.py LOG POLICY_DIR [--authority HEX] [--owner HEX] [--anchor N:HASH]
Curve arithmetic: from experiments/stage_20/auth12.py of cain-42-rsi-x."""
import hashlib, json, sys
from pathlib import Path

_P = 2**255 - 19
_L = 2**252 + 27742317777372353535851937790883648493
_D = (-121665 * pow(121666, -1, _P)) % _P
_I = pow(2, (_P - 1) // 4, _P)


def _xrecover(y: int) -> int:
    xx = (y * y - 1) * pow(_D * y * y + 1, -1, _P) % _P
    x = pow(xx, (_P + 3) // 8, _P)
    if (x * x - xx) % _P != 0:
        x = (x * _I) % _P
    if x % 2 != 0:
        x = _P - x
    return x


_BY = (4 * pow(5, -1, _P)) % _P
_BX = _xrecover(_BY)
_B = (_BX % _P, _BY % _P, 1, (_BX * _BY) % _P)


def _ed_add(P1, P2):
    X1, Y1, Z1, T1 = P1
    X2, Y2, Z2, T2 = P2
    A = ((Y1 - X1) * (Y2 - X2)) % _P
    B = ((Y1 + X1) * (Y2 + X2)) % _P
    C = (2 * _D * T1 * T2) % _P
    D = (2 * Z1 * Z2) % _P
    E = (B - A) % _P
    F = (D - C) % _P
    G = (D + C) % _P
    H = (B + A) % _P
    return ((E * F) % _P, (G * H) % _P, (F * G) % _P, (E * H) % _P)


def _ed_mul(Q, s: int):
    R = (0, 1, 1, 0)
    while s > 0:
        if s & 1:
            R = _ed_add(R, Q)
        Q = _ed_add(Q, Q)
        s >>= 1
    return R


def _ed_encode(P) -> bytes:
    X, Y, Z, _ = P
    zi = pow(Z, -1, _P)
    x = (X * zi) % _P
    y = (Y * zi) % _P
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def _ed_decode(b: bytes):
    if len(b) != 32:
        raise ValueError("bad_point_len")
    v = int.from_bytes(b, "little")
    y = v & ((1 << 255) - 1)
    if y >= _P:
        raise ValueError("y_out_of_range")
    sign = v >> 255
    xx = (y * y - 1) * pow(_D * y * y + 1, -1, _P) % _P
    x = pow(xx, (_P + 3) // 8, _P)
    if (x * x - xx) % _P != 0:
        x = (x * _I) % _P
    if (x * x - xx) % _P != 0:
        raise ValueError("not_on_curve")
    if (x & 1) != sign:
        if x == 0:
            raise ValueError("invalid_zero_sign")
        x = _P - x
    return (x, y, 1, (x * y) % _P)


def verify(pub, sig, msg):
    try:
        pub, sig = bytes.fromhex(pub), bytes.fromhex(sig)
        s = int.from_bytes(sig[32:], "little")
        if len(sig) != 64 or s >= _L: return False
        k = int.from_bytes(hashlib.sha512(sig[:32] + pub + msg).digest(), "little") % _L
        return _ed_encode(_ed_mul(_B, s)) == _ed_encode(_ed_add(_ed_decode(sig[:32]), _ed_mul(_ed_decode(pub), k)))
    except ValueError: return False


canon = lambda o: json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
sha = lambda b: hashlib.sha256(b).hexdigest()


def check(log, policies, authority=None, owner=None, anchors=()):
    bad = []; fail = lambda n, m: bad.append(f"entry {n}: {m}"); E = [json.loads(x) for x in Path(log).read_bytes().splitlines()]
    if not E or E[0]["kind"] != "GENESIS": return ["no GENESIS entry"], {}
    g = E[0]["data"]; apub, opub, inst = g["authority_pub"], g["owner_pub"], g["instance"]
    if authority and authority != apub: fail(0, "authority key differs from the expected key")
    if owner and owner != opub: fail(0, "owner key differs from the expected key")
    prev, pol_sha, cur, seq, stopped = "0" * 64, g["policy_sha256"], 0, 0, False; prop, rec, claim, done, revoked, passed, evaluated, wall, runs = {}, {}, {}, {}, {}, {}, set(), 0, {}
    def policy(n):
        try: raw = (Path(policies) / pol_sha).read_bytes()
        except OSError: fail(n, "policy file missing"); return None
        if sha(raw) != pol_sha: fail(n, "policy file has another hash"); return None
        return json.loads(raw)
    P = policy(0)
    if P is None: return bad, {}
    scores = {0: P["baseline_score"]}; live, line, banned = set(), {}, set()
    for n, e in enumerate(E):
        body = {k: e[k] for k in ("n", "time", "kind", "data", "prev")}; k, d = e["kind"], e["data"]
        if e["n"] != n or e["prev"] != prev or sha(canon(body)) != e["hash"]: fail(n, "hash chain broken")
        if not verify(apub, e["sig"], b"cain-log:" + e["hash"].encode()): fail(n, "log signature wrong")
        prev = e["hash"]
        if "owner_seq" in d or k in ("REVOKED", "STOPPED", "RESUMED", "ROLLBACK", "POLICY"):
            o = d.get("owner", {}); b = o.get("body", {})
            if not verify(opub, o.get("sig", ""), b"cain-owner:" + canon(b)) or b.get("instance") != inst or b.get("seq") != seq + 1 or d.get("owner_seq") != seq + 1: fail(n, "owner command invalid")
            want = {"REVOKED": "revoke", "STOPPED": "stop", "RESUMED": "resume", "ROLLBACK": "rollback", "POLICY": "approve"}.get(k)
            if b.get("action") != want or any(b[f] != d.get(f) for f in ("receipt_id", "generation", "proposal_id") if f in b): fail(n, "owner command does not match the entry")
            seq += 1
        if k == "PROPOSED": prop[d["proposal_id"]] = d
        elif k == "DECIDED" and "receipt" in d:
            r = d["receipt"]; b = r["body"]; p = prop.get(d["proposal_id"]); f = d["facts"]
            if not verify(apub, r["sig"], b"cain-receipt:" + canon(b)): fail(n, "receipt signature wrong")
            if p is None or any(b[x] != p[x] for x in ("proposal_id", "actor", "operation", "target", "generation", "limits", "payload_sha256")): fail(n, "receipt differs from its proposal")
            if b["receipt_id"] in rec: fail(n, "receipt id used twice")
            if b["policy"]["sha256"] != pol_sha or b["instance"] != inst or P["actors"].get(str(b["actor"]["uid"])) != b["actor"]["name"] or stopped: fail(n, "receipt issued under a wrong policy, log, actor or while stopped")
            if any(b["limits"][x] > v for x, v in P["limits"].items()) or b["permissions"] != {"network": False, "write": "private /mnt, 16 MB"} or b["expires"] - b["issued"] > P["receipt_ttl_s"] + 1e-6: fail(n, "receipt exceeds the policy")
            if b["operation"] == "run_experiment": good = b["generation"] == cur and len(p["hypothesis"].strip()) >= 20
            elif b["operation"] == "evaluate": t = rec.get(b["target"], {}).get("body", {}); good = b["generation"] == cur == t.get("generation") and t.get("operation") == "run_experiment" and t.get("payload_sha256") == b["payload_sha256"] and done.get(b["target"], {}).get("success") is True and b["target"] not in evaluated
            elif b["operation"] == "inherit": good = b["generation"] == cur and b["target"] == f"generation:{cur + 1}" and (cur, b["payload_sha256"]) in passed
            else: good = False
            if d["decision"] != "allow" or not good: fail(n, "receipt not justified by the earlier entries")
            if b["operation"] == "evaluate" and b["target"] not in live or b["operation"] == "inherit" and b["payload_sha256"] in banned: fail(n, "receipt rests on something a rollback removed")
            rec[b["receipt_id"]] = r; live.add(b["receipt_id"])
        elif k == "CLAIMED":
            i = d["receipt_id"]; r = rec.get(i)
            if r is None: fail(n, "execution without a receipt"); continue
            b = r["body"]
            if i in claim: fail(n, "receipt used twice")
            if i in revoked or i not in live or stopped or e["time"] >= b["expires"] or b["policy"]["sha256"] != pol_sha or b["generation"] != cur or d["payload_sha256"] != b["payload_sha256"]: fail(n, "execution started without valid permission")
            claim[i] = n; wall += b["limits"]["wall_seconds"]; runs[cur] = runs.get(cur, 0) + (b["operation"] == "run_experiment")
            if b["operation"] == "evaluate":
                if b["target"] in evaluated: fail(n, "evaluated twice")
                evaluated.add(b["target"])
            if wall > P["total_wall_seconds"] or runs[cur] > P["max_experiments_per_generation"]: fail(n, "budget exceeded")
        elif k == "COMPLETED":
            i, o = d["receipt_id"], d["outcome"]
            if i not in claim or i in done: fail(n, "completion without a claim, or twice"); continue
            b = rec[i]["body"]; done[i] = o
            if i in revoked and o["success"] and b["operation"] != "inherit": fail(n, "revoked run counted as success")
            if o.get("seconds", 0) > b["limits"]["wall_seconds"] + 7: fail(n, "ran longer than allowed")
            if b["operation"] == "evaluate" and o.get("passed"):
                if not o["success"] or o["score"] < scores[cur] + P["min_gain"] or o["baseline"] != scores[cur]: fail(n, "pass not justified by the score")
                if i in live: passed[(b["generation"], b["payload_sha256"])] = o["score"]
        elif k == "REVOKED": revoked[d["receipt_id"]] = n
        elif k in ("STOPPED", "RESUMED"): stopped = k == "STOPPED"
        elif k == "GENERATION":
            i = d["receipt_id"]; b = rec.get(i, {}).get("body", {})
            if i not in claim or b.get("operation") != "inherit" or i in done or d["parent"] != cur or d["generation"] != cur + 1 or d["payload_sha256"] != b.get("payload_sha256") or d["score"] != passed.get((cur, d["payload_sha256"])): fail(n, "generation without a valid inheritance receipt")
            cur = d["generation"]; scores[cur] = d["score"]; line[cur] = d["payload_sha256"]
        elif k == "ROLLBACK":
            if not 0 <= d["generation"] < cur: fail(n, "bad rollback")
            cur = d["generation"]; banned |= {line.pop(x) for x in list(line) if x > cur}; live.clear(); passed.clear()
        elif k == "POLICY":
            p = prop.get(d["proposal_id"], {})
            if p.get("operation") != "change_policy" or p.get("files", {}).get("policy.json") != d["policy_sha256"] or d["owner"]["body"].get("payload_sha256") != p.get("payload_sha256"): fail(n, "policy change without a matching proposal")
            pol_sha = d["policy_sha256"]; P = policy(n) or P
        elif k not in ("GENESIS", "PROPOSED", "DECIDED", "DENIED", "OWNER_PENDING") or (k == "GENESIS" and n): fail(n, "unexpected entry")
    for a in anchors:
        n, h = a.split(":"); n = int(n)
        if n >= len(E) or E[n]["hash"] != h: fail(n, "log does not contain the published head")
    return bad, {"entries": len(E), "receipts": len(rec), "executed": len(claim), "open": len(claim) - len(done), "refused": sum(e["kind"] == "DENIED" or (e["kind"] == "DECIDED" and "receipt" not in e["data"]) for e in E), "generation": cur, "head": f"{len(E) - 1}:{prev}"}


if __name__ == "__main__":
    a = sys.argv[1:]; opt = lambda n: [a[i + 1] for i, x in enumerate(a) if x == n]
    try: bad, info = check(a[0], a[1], *(opt("--authority") or [None])[:1], *(opt("--owner") or [None])[:1], opt("--anchor"))
    except (KeyError, TypeError, ValueError, AttributeError) as x: bad, info = [f"malformed log: {type(x).__name__} {x}"], {}
    print(json.dumps(info)); print("\n".join(bad) or "VALID"); sys.exit(bool(bad))
