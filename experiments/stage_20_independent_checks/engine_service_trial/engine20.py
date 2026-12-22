"""The engine as its own service: it computes only against a compute receipt of the governor, up to the approved amount, and keeps its own log.
usage: engine20.py serve LOGDIR SOCKET PHASE [USER]. The runner uses install(); numbers are those of lib19.run and lib19.truth, unchanged.
Cost of a job = its search budget + its scoring runs, the same unit as the ledger. A new receipt replaces what is left of the last one: nothing is saved up.
Limits: root controls everything; results are bound to the ledger only by re-execution; a runner with other code could bring its own engine, which is why its hash is bound by the grant."""
import ctypes as ct, hashlib, json, math, os, secrets, socket, struct, sys, threading, time; from pathlib import Path
S = Path(__file__).resolve().parent; MAXMSG = 1 << 28; H = lambda b: hashlib.sha256(b).hexdigest()
def take(f, n):
    b = f.read(n)
    if len(b) != n: raise EOFError
    return b
def send(f, head, body=b""): h = json.dumps(head).encode(); f.write(struct.pack("<II", len(h), len(body)) + h + body); f.flush()
def recv(f):
    a, b = struct.unpack("<II", take(f, 8))
    if a > 1 << 20 or b > MAXMSG: raise ValueError("message too large")
    h = json.loads(take(f, a)); return h, take(f, b)
class Service:
    def __init__(s, X, pub, verify, pol, phase, log):
        s.X, s.pub, s.verify, s.pol, s.phase = X, pub, verify, pol, phase; s.lk = threading.RLock(); s.used = set(); s.acc = {}; s.p = Path(log); s.h = "GENESIS"; s.n = 0
        if s.p.exists():
            for b in read(s.p): s.used.add(b.get("receipt_id"))          # a restart cannot make a used receipt valid again
            l = s.p.read_text().splitlines(); s.n = len(l); s.h = json.loads(l[-1])["hash"] if l else s.h
        s.f = open(s.p, "a"); s.add({"type": "start", "unix": int(time.time()), "phase": phase, **pol})
    def add(s, b):
        with s.lk:
            b = {"prev": s.h, "n": s.n, **b}; h = H(json.dumps(b, sort_keys=True).encode())
            try: s.f.write(json.dumps({"hash": h, "body": b}, sort_keys=True) + "\n"); s.f.flush(); os.fsync(s.f.fileno())
            except OSError: os._exit(4)          # no computing without a log
            s.h = h; s.n += 1
    def settle(s, t):
        """one entry per receipt when it is replaced or the connection ends: what was computed with it"""
        a = s.acc.pop(t, None)
        if a: s.add({"type": "work", "ledger": a["ledger"], "receipt_id": a["id"], "approved": a["approved"], "spent": a["spent"], "calls": len(a["calls"]), "calls_sha256": H("".join(sorted(a["calls"])).encode()), "engine_seconds": round(a["sec"], 3)})
    def fund(s, h):
        from governor20 import check
        a, p, now = h["receipt"], h["proposal"], time.time(); r = a["receipt"]
        if p["op"] != "compute" or r["op"] != "compute": raise PermissionError("not a compute receipt")
        check(a, p, s.pub, s.verify, now, s.pol); n = p["payload"]["runs"]
        if type(n) not in (int, float) or not 0 < n < math.inf or p["ledger"] != r["ledger"]: raise PermissionError("receipt without a positive amount")
        with s.lk:
            if r["receipt_id"] in s.used: raise PermissionError("receipt was already used")
            s.used.add(r["receipt_id"]); s.add({"type": "funded", "ledger": p["ledger"], "receipt_id": r["receipt_id"], "approved": n})
            t = secrets.token_hex(16); s.acc[t] = {"ledger": p["ledger"], "id": r["receipt_id"], "approved": n, "spent": 0, "calls": [], "sec": 0.0}; return t
    def spend(s, t, cost):
        with s.lk:
            a = s.acc.get(t)
            if a is None: raise PermissionError("no receipt, no execution")
            if not (cost > 0 and math.isfinite(cost)): raise PermissionError("cost must be positive")
            if a["spent"] + cost > a["approved"] * (1 + 1e-12): raise PermissionError("approved compute exceeded")
            a["spent"] += cost; return a          # booked before the work starts
    def work(s, h, body):
        X = s.X
        if h["op"] == "run":
            z = [h[k] for k in ("genomes", "jobs", "starts")]
            if any(type(v) is not int or v < 0 for v in z) or z[1] < 1 or z[0] < 1: raise ValueError("malformed request")
            size = [z[0] * ct.sizeof(X.Genome), z[1] * ct.sizeof(X.Job), z[2] * ct.sizeof(X.Prog)]
            if sum(size) != len(body): raise ValueError("malformed request")
            G = (X.Genome * z[0]).from_buffer_copy(body, 0); J = (X.Job * z[1]).from_buffer_copy(body, size[0]); P = (X.Prog * max(1, z[2]))()
            if z[2]: ct.memmove(P, body[size[0] + size[1]:], size[2])
            if any(not (j.budget > 0 and math.isfinite(j.budget)) or j.truth_n < 0 or not 0 <= j.gi < z[0] for j in J): raise ValueError("engine refused invalid input")
            a = s.spend(h["token"], sum(j.budget + j.truth_n for j in J)); R = (X.Result * z[1])(); t = time.time(); rc = X.L.run_batch(G, z[0], J, P, z[2], R, z[1], X.THREADS); out = bytes(R)
            if rc: raise ValueError(f"engine refused invalid input (code {rc})")
        elif h["op"] == "truth":
            if len(body) != ct.sizeof(X.Family) + ct.sizeof(X.Prog) or type(h["n"]) is not int or h["n"] < 1 or type(h["key"]) is not int: raise ValueError("malformed request")
            f = X.Family.from_buffer_copy(body, 0); p = X.Prog.from_buffer_copy(body, ct.sizeof(X.Family)); a = s.spend(h["token"], h["n"]); t = time.time(); out = struct.pack("<d", X.LOCAL_truth(f, h["key"], h["n"], p))
        else: raise ValueError("unknown operation")
        with s.lk: a["sec"] += time.time() - t; a["calls"].append(H(json.dumps({k: v for k, v in h.items() if k != "token"}, sort_keys=True).encode() + body + out))
        return out
    def client(s, c):
        f = c.makefile("rwb"); mine = None
        try:
            while True:
                h, body = recv(f)
                try:
                    if h["op"] == "fund":
                        t = s.fund(h)
                        if mine: s.settle(mine)
                        mine = t; send(f, {"ok": True, "token": t})
                    else: send(f, {"ok": True}, s.work(h, body))
                except PermissionError as e: s.add({"type": "refusal", "op": str(h.get("op"))[:20], "reason": str(e)}); send(f, {"ok": False, "kind": "permission", "error": str(e)})
                except (ValueError, KeyError, TypeError, AttributeError, OverflowError) as e: send(f, {"ok": False, "kind": "value", "error": str(e)})
        except (EOFError, OSError, ValueError, struct.error): pass
        finally:
            if mine: s.settle(mine)
            c.close()
def read(p):
    prev = "GENESIS"; out = []
    for i, l in enumerate(Path(p).read_text().splitlines()):
        try: r = json.loads(l); b = r["body"]
        except (ValueError, KeyError, TypeError): raise SystemExit(f"engine log unreadable at entry {i}")
        if b["prev"] != prev or b["n"] != i or H(json.dumps(b, sort_keys=True).encode()) != r["hash"]: raise SystemExit(f"engine log broken at entry {i}")
        prev = r["hash"]; out.append(b)
    return out
def audit(engine_log, governor_log, ledger, exact=True):
    """every compute receipt of this ledger was worked off once: exactly in training, never above it in the final evaluation, where unused base scorings are approved too. Returns a list of problems"""
    from governor20 import read as gread
    E = [b for b in read(engine_log) if b.get("ledger") == ledger]; G = {b["receipt"]["receipt_id"]: b["proposal"]["payload"]["runs"] for b in gread(governor_log) if b["type"] == "receipt" and b["proposal"]["op"] == "compute" and b["proposal"]["ledger"] == ledger}
    W = {}; bad = []
    for b in E:
        if b["type"] == "work": bad += [f"{b['receipt_id']} settled twice"] if b["receipt_id"] in W else []; W[b["receipt_id"]] = b
    bad += [f"{k}: approved but not worked off" for k in G if k not in W] + [f"{k}: work without approval" for k in W if k not in G]
    return bad + [f"{k}: approved {G[k]}, spent {W[k]['spent']}" for k in G if k in W and (W[k]["spent"] - G[k] > 1e-6 * G[k] or W[k]["spent"] <= 0 or exact and G[k] - W[k]["spent"] > 1e-6 * G[k])]
class Client:
    def __init__(s, sock, X): s.sock, s.X = sock, X; s.tl = threading.local(); s.main = s.conn(); s.token = None
    def conn(s): c = socket.socket(socket.AF_UNIX); c.connect(s.sock); return c.makefile("rwb")
    def call(s, h, body=b"", f=None):
        if f is None:
            if not hasattr(s.tl, "f"): s.tl.f = s.conn()
            f = s.tl.f
        send(f, h, body); a, b = recv(f)
        if not a["ok"]: raise (PermissionError if a["kind"] == "permission" else ValueError)(a["error"])
        return a, b
    def fund(s, receipt, proposal): s.token = s.call({"op": "fund", "receipt": receipt, "proposal": proposal}, f=s.main)[0]["token"]
    def run(s, genomes, jobs, starts=()):
        X = s.X; n = len(jobs); J = (X.Job * n)(); G = (X.Genome * len(genomes))(*genomes); P = (X.Prog * len(starts))(*starts)
        for i, (f, sd, b, tn, st, dg, gi) in enumerate(jobs): J[i].fam = f; J[i].seed = sd; J[i].budget = b; J[i].truth_n = tn; J[i].start = st; J[i].diag = dg; J[i].gi = gi
        return (X.Result * n).from_buffer_copy(s.call({"op": "run", "token": s.token, "genomes": len(genomes), "jobs": n, "starts": len(starts)}, bytes(G) + bytes(J) + bytes(P))[1])
    def truth(s, f, key, n, p): return struct.unpack("<d", s.call({"op": "truth", "token": s.token, "key": key, "n": n}, bytes(f) + bytes(p))[1])[0]
def install(sock, X): c = Client(sock, X); X.run, X.truth = c.run, c.truth; return c          # from here on this process has no other way to measure
def serve(logdir, sock, phase, user=None):
    import pwd, run19; sys.path[:0] = [str(S), str(S / "src"), str(S / "beacon")]; run19.grant(phase); C = json.loads((S / "prereg.json").read_text()); ver = run19.signature_check()
    import lib19 as X; X.LOCAL_truth = X.truth; pol = {k: H((S / f).read_bytes()) for k, f in (("policy_sha256", "governor20.py"), ("grant_sha256", "grant.json"))}
    Path(logdir).mkdir(parents=True, exist_ok=True); V = Service(X, bytes.fromhex(C["governor_pubkey"]), ver, pol, phase, Path(logdir) / f"engine_{phase}.jsonl"); uid = pwd.getpwnam(user).pw_uid if user else os.getuid()
    Path(sock).unlink(missing_ok=True); l = socket.socket(socket.AF_UNIX); l.bind(sock); os.chmod(sock, 0o666); l.listen(64)
    while True:
        c, _ = l.accept(); u = struct.unpack("3i", c.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
        if u != uid: V.add({"type": "refusal", "op": "connect", "reason": f"uid {u}"}); c.close(); continue
        threading.Thread(target=V.client, args=(c,), daemon=True).start()
if __name__ == "__main__" and sys.argv[1:2] == ["serve"]: serve(*sys.argv[2:])
