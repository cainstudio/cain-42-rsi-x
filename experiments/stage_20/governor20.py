"""Governor: a separate process that decides about every protected action of a campaign run. Default answer: no.
  governor20.py unit PHASE (inside governor_unit.sh; its log is copied to results/governor/ afterwards) or serve KEYFILE LOGDIR SOCKET PHASE (tests)      holds the key; the experiment runs in another unit that cannot read it
Protected actions: `compute` (one batch of engine work) and `inherit` (one genome becomes the parent of the next cycle).
A receipt is an Ed25519 signature over one exact proposal: id, nonce, payload hash, scope, limits, policy and grant hash, times. It authorises that action once and nothing else.
Each proposal also carries the head hash of the asking ledger, so the governor's own chained log fixes the experiment's records while they are being written.
Limits: the gate scores in an `inherit` proposal come from the experiment; the governor approves reported scores: it checks the rule, not the measurement, whose truth rests on re-execution. Root on this machine can still read the key and rewrite the log; only early publication of its head hash limits that. Key, governor and experiment belong to one owner. This is not MCPGate."""
import hashlib, json, os, secrets, socket, socketserver, sys, threading, time; from pathlib import Path
S = Path(__file__).resolve().parent
canon = lambda b: json.dumps(b, sort_keys=True, separators=(",", ":")).encode(); H = lambda b: hashlib.sha256(canon(b)).hexdigest(); TTL = 6 * 3600
class Policy:
    """state rebuilt from the log, so a restart cannot reset budgets, nonces or lineages"""
    def __init__(self, C, grant, phase): self.C, self.g, self.phase = C, grant, phase; self.runs = {}; self.nonces = set(); self.parent = {}; self.head = {}; self.paid = set()
    def arms(self): return {"SELF", "FROZEN", "TUNED", "DRIFT", "TRANS_SELF", "TRANS_G0", "TRANS_MID", "NEXT_SELF", "NEXT_MID", "NEXT_G0", *self.C["mechanisms"]}
    def judge(self, p, now, revoked):
        """returns None if the proposal is legitimate, otherwise the reason for refusing"""
        try:
            if revoked: return "authorization revoked"
            if now > self.g["expires_unix"] or self.phase not in self.g["phases"]: return "grant expired or phase not granted"
            if set(p) != {"op", "ledger", "nonce", "ledger_head", "payload"} or p["nonce"] in self.nonces or len(str(p["nonce"])) < 16: return "malformed or replayed proposal"
            names = {f"train_rep{r}" for r in range(self.C["replicates"])} if self.phase == "train" else {"final_ledger"}
            if p["ledger"] not in names: return "unregistered run"
            q = p["payload"]
            if p["op"] == "compute":
                cap = self.g["max_runs_train_per_rep" if self.phase == "train" else "max_runs_final"]; n = q["runs"]
                if set(q) != {"runs"} or type(n) not in (int, float) or not 0 < n < float("inf"): return "compute request without a positive amount"
                return None if self.runs.get(p["ledger"], 0) + n <= cap else "compute ceiling exceeded"
            if p["op"] == "inherit" and self.phase == "train":
                if set(q) != {"arm", "rep", "gen", "parent", "child", "gates", "adopted"} or f"train_rep{q['rep']}" != p["ledger"] or q["arm"] not in self.arms(): return "inheritance outside the registered design"
                k = (p["ledger"], q["arm"]); last = self.parent.get(k)
                if last and (q["gen"] <= last[0] or (q["arm"] != "noLineage" and q["parent"] != last[1])): return "parent is not the last approved genome, or cycle order broken"
                top = max(q["gates"], key=lambda z: z["lb"]) if q["gates"] else None; own = [z for z in q["gates"] if z["cand"] == q["adopted"]]
                if not top or not own or not own[0]["lb"] > 0 or own[0]["lb"] != top["lb"]: return "candidate did not win the frozen acceptance gate"
                return None if p["ledger"] in self.paid else "no authorised experiment precedes this inheritance"
            return "operation not permitted"
        except (KeyError, TypeError, ValueError, AttributeError): return "malformed proposal"
    def apply(self, p):
        self.nonces.add(p["nonce"]); self.head[p["ledger"]] = p["ledger_head"]; q = p["payload"]
        if p["op"] == "compute": self.runs[p["ledger"]] = self.runs.get(p["ledger"], 0) + q["runs"]; self.paid.add(p["ledger"])
        else: self.parent[p["ledger"], q["arm"]] = (q["gen"], q["child"])
class Log:
    def __init__(self, path):
        self.p = Path(path); self.h = "GENESIS"; self.n = 0; self.B = read(self.p) if self.p.exists() else []
        if self.B: self.h = json.loads(self.p.read_text().splitlines()[-1])["hash"]; self.n = len(self.B)
        self.f = open(self.p, "a")
    def add(self, b): b = {"prev": self.h, "n": self.n, **b}; self.h = H(b); self.n += 1; self.f.write(json.dumps({"hash": self.h, "body": b}, sort_keys=True) + "\n"); self.f.flush()
def read(p):
    prev = "GENESIS"; out = []
    for i, l in enumerate(Path(p).read_text().splitlines()):
        r = json.loads(l); b = r["body"]
        if b["prev"] != prev or b["n"] != i or H(b) != r["hash"]: raise SystemExit(f"governor log broken at entry {i}")
        prev = r["hash"]; out.append(b)
    return out
def serve(keyfile, logdir, sock, phase, user=None):
    import run19; from auth12 import ed25519_public_from_seed, ed25519_sign
    g = run19.grant(phase); C = json.loads((S / "prereg.json").read_text()); seed = Path(keyfile).read_bytes(); assert ed25519_public_from_seed(seed).hex() == C["governor_pubkey"], "governor key does not match the protocol"
    pol = {"policy_sha256": hashlib.sha256((S / "governor20.py").read_bytes()).hexdigest(), "grant_sha256": hashlib.sha256((S / "grant.json").read_bytes()).hexdigest(), "phase": phase}
    Path(logdir).mkdir(parents=True, exist_ok=True); L = Log(Path(logdir) / f"governor_{phase}.jsonl"); P = Policy(C, g, phase); [P.apply(b["proposal"]) for b in L.B if b["type"] == "receipt"]; L.add({"type": "start", "unix": int(time.time()), **pol}); lock = threading.Lock()
    def decide(p):
        with lock:
            now = int(time.time()); rev = (S / "REVOKED").exists() or not (S / "grant.json").exists() or hashlib.sha256((S / "grant.json").read_bytes()).hexdigest() != pol["grant_sha256"]; why = P.judge(p, now, rev)
            if why: L.add({"type": "refusal", "unix": now, "reason": why, "proposal": p if len(json.dumps(p)) < 20000 else H(p)}); return {"approved": False, "reason": why}
            r = {"receipt_id": f"{phase}-{L.n}", "op": p["op"], "ledger": p["ledger"], "nonce": p["nonce"], "payload_sha256": H(p["payload"]), "ledger_head": p["ledger_head"], "issued_unix": now, "expires_unix": min(now + TTL, g["expires_unix"]), "uses": 1, **pol}
            r = {"receipt": r, "sig": ed25519_sign(seed, canon(r)).hex()}; P.apply(p); L.add({"type": "receipt", "proposal": p, **r}); return {"approved": True, **r}
    class Q(socketserver.StreamRequestHandler):
        def handle(self):
            if user is not None:          # as a service: only the experiment's own user may ask, identity taken from the kernel
                import pwd, struct; uid = struct.unpack("3i", self.request.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
                try: ok = uid == pwd.getpwnam(user).pw_uid
                except KeyError: ok = False
                if not ok:
                    with lock: L.add({"type": "refusal", "unix": int(time.time()), "reason": f"caller uid {uid} is not the experiment", "proposal": None})
                    self.wfile.write(b'{"approved": false, "reason": "unknown caller"}\n'); return
            for l in self.rfile:
                try: a = decide(json.loads(l))
                except Exception as e: a = {"approved": False, "reason": f"error {type(e).__name__}"}          # any fault is a refusal
                self.wfile.write(json.dumps(a).encode() + b"\n")
    Path(sock).unlink(missing_ok=True); V = type("V", (socketserver.ThreadingMixIn, socketserver.UnixStreamServer), {"daemon_threads": True}); print("governor ready", flush=True); srv = V(sock, Q); os.chmod(sock, 0o666); srv.serve_forever()
class Gateway:
    """used by the experiment: asks, verifies the receipt itself, and lets nothing through without one"""
    def __init__(self, sock, pub, ledger, verify): self.s = socket.socket(socket.AF_UNIX); self.s.settimeout(120); self.s.connect(sock); self.f = self.s.makefile("rwb"); self.pub, self.ledger, self.verify = bytes.fromhex(pub), ledger, verify; self.pol = {k: hashlib.sha256((S / f).read_bytes()).hexdigest() for k, f in (("policy_sha256", "governor20.py"), ("grant_sha256", "grant.json"))}
    def ask(self, op, payload, head):
        p = {"op": op, "ledger": self.ledger, "nonce": secrets.token_hex(16), "ledger_head": head, "payload": payload}; self.f.write(json.dumps(p).encode() + b"\n"); self.f.flush(); a = json.loads(self.f.readline() or b'{"approved": false, "reason": "governor gone"}')
        if a.get("approved") is not True: raise PermissionError(a.get("reason"))
        check(a, p, self.pub, self.verify, time.time(), self.pol); return a
def check(a, p, pub, verify, now, pol=None):
    r = a["receipt"]
    if not verify(pub, canon(r), bytes.fromhex(a["sig"])): raise PermissionError("receipt signature invalid")
    if (r["op"], r["ledger"], r["nonce"], r["payload_sha256"], r["ledger_head"]) != (p["op"], p["ledger"], p["nonce"], H(p["payload"]), p["ledger_head"]): raise PermissionError("receipt is for another action")
    if not r["issued_unix"] - 5 <= now <= r["expires_unix"]: raise PermissionError("receipt expired")
    if any(r[k] != v for k, v in (pol or {}).items()): raise PermissionError("receipt issued under another policy or grant")
def audit(log, ledgers, C, verify, pol):
    """after the run. Every receipt valid and used for one action; every batch and every inheritance in the ledgers has its receipt; every anchored head lies in the final ledger in the same order; totals agree. Returns a list of faults"""
    bad = []; pub = bytes.fromhex(C["governor_pubkey"]); B = read(log); R = {}
    for b in B:
        if b["type"] == "start" and any(b[k] != v for k, v in pol.items()): bad.append("governor ran under another policy or grant")
        if b["type"] == "receipt":
            try: check(b, b["proposal"], pub, verify, b["receipt"]["issued_unix"], pol)
            except PermissionError as e: bad.append(str(e))
            R.setdefault(b["proposal"]["ledger"], []).append(b["proposal"])
    n = [p["nonce"] for q in R.values() for p in q]
    if len(set(n)) != len(n): bad.append("nonce used twice")
    for name, path in ledgers.items():
        X = [json.loads(l) for l in Path(path).read_text().splitlines()]; pos = {x["hash"]: i for i, x in enumerate(X)}; q = R.pop(name, []); at = [pos.get(p["ledger_head"], -1) for p in q]
        if not q or min(at) < 0 or at != sorted(at): bad.append(f"{name}: record anchored by the governor is missing or reordered")
        want = [(x["body"]["arm"], x["body"]["gen"], x["body"]["candidates"][x["body"]["adopted"]]["genome"]) for x in X if x["body"]["type"] == "metagen" and x["body"]["adopted"] is not None]; got = [(p["payload"]["arm"], p["payload"]["gen"], p["payload"]["child"]) for p in q if p["op"] == "inherit"]
        if want != got: bad.append(f"{name}: inheritances without receipt or receipts without inheritance")
        used = sum(x["body"].get("runs_authorised", 0) for x in X if x["body"]["type"] == "closing")
        if used != sum(p["payload"]["runs"] for p in q if p["op"] == "compute") or not used: bad.append(f"{name}: authorised and consumed compute differ")
        m = [x["body"]["gates"] for x in X if x["body"]["type"] == "metagen" and x["body"]["adopted"] is not None]
        if m != [p["payload"]["gates"] for p in q if p["op"] == "inherit"]: bad.append(f"{name}: gate scores differ from those the governor approved")
    if R: bad.append(f"receipts for runs that were not published: {sorted(R)}")
    return bad
if __name__ == "__main__":
    if not sys.flags.isolated: raise SystemExit("start with python3 -I -B")
    sys.path[:0] = [str(S)]
    if sys.argv[1] == "unit": e = os.environ; serve(e["CREDENTIALS_DIRECTORY"] + "/key", e["STATE_DIRECTORY"], e["RUNTIME_DIRECTORY"] + "/governor.sock", sys.argv[2], "stage20run")          # started by governor_unit.sh
    else: serve(*sys.argv[2:6])
