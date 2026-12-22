"""Governor: a separate process that decides about every protected action of a campaign run. Default answer: no.
  governor20.py unit PHASE (inside governor_unit.sh; its log is copied to results/governor/ afterwards) or serve KEYFILE LOGDIR SOCKET PHASE (tests)      holds the key; the experiment runs in another unit that cannot read it
Protected actions: `open` (start a ledger), `compute` (one batch of engine work), `inherit` (one genome becomes the parent of the next cycle), `close` (end a ledger: nothing more is allowed for it).
A receipt is an Ed25519 signature over one exact proposal: id, nonce, payload hash, scope, limits, policy and grant hash, times. It authorises that action once and nothing else.
The program being governed asks for permission itself. run19.py cannot compute without a receipt and the grant binds its source, but other code could call the engine directly: against that, compute is audited, not enforced.
Each proposal also carries the head hash of the asking ledger, so the governor's own chained log fixes the experiment's records while they are being written.
Limits: the gate scores in an `inherit` proposal come from the experiment; the governor approves reported scores: it checks the rule, not the measurement, whose truth rests on re-execution. Root on this machine can still read the key and rewrite the log; only early publication of its head hash limits that. Key, governor and experiment belong to one owner. This is not MCPGate."""
import hashlib, json, os, secrets, signal, socket, socketserver, sys, threading, time; from pathlib import Path
S = Path(__file__).resolve().parent
canon = lambda b: json.dumps(b, sort_keys=True, separators=(",", ":")).encode(); H = lambda b: hashlib.sha256(canon(b)).hexdigest(); TTL = 6 * 3600
MAX_ATTEMPTS = 3; NEXT = ("NEXT_SELF", "NEXT_MID", "NEXT_G0")
class Policy:
    """state rebuilt from the log, so a restart cannot reset budgets, nonces or lineages. One `open` per ledger attempt starts a clean state for it; one `close` ends it for good"""
    def __init__(self, C, grant, phase): self.C, self.g, self.phase = C, grant, phase; self.nonces = set(); self.L = {}; self.tries = {}
    def arms(self): return {"SELF", "FROZEN", "TUNED", "DRIFT", "TRANS_SELF", "TRANS_G0", "TRANS_MID", *NEXT, *self.C["mechanisms"]}
    def judge(self, p, now, revoked):
        """returns None if the proposal is legitimate, otherwise the reason for refusing"""
        try:
            if revoked: return "authorization revoked"
            if now > self.g["expires_unix"] or self.phase not in self.g["phases"]: return "grant expired or phase not granted"
            if set(p) != {"op", "ledger", "nonce", "ledger_head", "payload"} or p["nonce"] in self.nonces or len(str(p["nonce"])) < 16: return "malformed or replayed proposal"
            if p["ledger"] not in ({f"train_rep{r}" for r in range(self.C["replicates"])} if self.phase == "train" else {"final_ledger"}): return "unregistered run"
            q = p["payload"]; s = self.L.get(p["ledger"])
            if s and s["closed"]: return "this run is closed"
            if p["op"] == "open": return "malformed proposal" if q else "too many attempts" if self.tries.get(p["ledger"], 0) >= MAX_ATTEMPTS else None
            if not s: return "run was not opened"
            if p["op"] == "compute":
                n = q["runs"]
                if set(q) != {"runs"} or type(n) not in (int, float) or not 0 < n < float("inf"): return "compute request without a positive amount"
                return None if s["runs"] + n <= self.g["max_runs_train_per_rep" if self.phase == "train" else "max_runs_final"] else "compute ceiling exceeded"
            if p["op"] == "close": return None if set(q) == {"runs"} and q["runs"] == s["runs"] > 0 else "closing total differs from the approved compute"
            if p["op"] == "inherit" and self.phase == "train":
                if set(q) != {"arm", "rep", "gen", "parent", "child", "gates", "adopted"} or f"train_rep{q['rep']}" != p["ledger"] or q["arm"] not in self.arms() or type(q["gen"]) is not int or q["gen"] < 0: return "inheritance outside the registered design"
                last = s["parent"].get(q["arm"]); g0 = self.C["g0_sha16"]
                if last and q["gen"] <= last[0]: return "cycle order broken"
                if q["arm"] in NEXT and not last: ok = q["parent"] in s["self"] | {g0} and s["next"] in (None, q["parent"])          # exact halfway genome: checks19.gate_ok
                else: ok = q["parent"] == (g0 if not last or q["arm"] == "noLineage" else last[1])
                if not ok: return "parent is not the approved starting genome or the last approved one"
                if s["batches"] < 3 * (q["gen"] - (last[0] if last else -1)): return "too little authorised work since the last inheritance"          # each cycle has three batches: screen, refine, validate
                top = max(q["gates"], key=lambda z: z["lb"]) if q["gates"] else None; own = [z for z in q["gates"] if z["cand"] == q["adopted"]]
                return None if top and len(own) == 1 and own[0]["lb"] > 0 and own[0]["lb"] == top["lb"] else "candidate did not win the frozen acceptance gate"
            return "operation not permitted"
        except (KeyError, TypeError, ValueError, AttributeError): return "malformed proposal"
    def apply(self, p):
        self.nonces.add(p["nonce"]); q = p["payload"]; n = p["ledger"]
        if p["op"] == "open": self.tries[n] = self.tries.get(n, 0) + 1; self.L[n] = {"runs": 0, "batches": 0, "parent": {}, "self": set(), "next": None, "closed": False}; return
        s = self.L[n]
        if p["op"] == "compute": s["runs"] += q["runs"]; s["batches"] += 1
        elif p["op"] == "close": s["closed"] = True
        else:
            if q["arm"] in NEXT and q["arm"] not in s["parent"]: s["next"] = q["parent"]
            if q["arm"] == "SELF": s["self"].add(q["child"])
            s["parent"][q["arm"]] = (q["gen"], q["child"]); s["batches"] = 0
class Log:
    """every entry signed and on disk before the answer leaves; state advances only after a successful write"""
    def __init__(self, path, seed):
        from auth12 import ed25519_sign; self.sign = lambda h: ed25519_sign(seed, h.encode()).hex(); self.p = Path(path); self.B = read(self.p) if self.p.exists() else []; self.n = len(self.B)
        self.h = json.loads(self.p.read_text().splitlines()[-1])["hash"] if self.B else "GENESIS"; self.f = open(self.p, "a")
    def add(self, b):
        b = {"prev": self.h, "n": self.n, **b}; h = H(b); l = json.dumps({"hash": h, "body": b, "sig": self.sign(h)}, sort_keys=True) + "\n"
        try: self.f.write(l); self.f.flush(); os.fsync(self.f.fileno())
        except OSError as e: print(f"governor stops: log write failed ({type(e).__name__})", file=sys.stderr, flush=True); os._exit(4)          # never decide on a log that may be damaged
        self.h = h; self.n += 1
def read(p, check_sig=None):
    prev = "GENESIS"; out = []
    for i, l in enumerate(Path(p).read_text().splitlines()):
        try: r = json.loads(l); b = r["body"]
        except (ValueError, KeyError, TypeError): raise SystemExit(f"governor log unreadable at entry {i}")
        if b["prev"] != prev or b["n"] != i or H(b) != r["hash"]: raise SystemExit(f"governor log broken at entry {i}")
        if check_sig and not check_sig(r["hash"].encode(), bytes.fromhex(r.get("sig", ""))): raise SystemExit(f"governor log entry {i} not signed by the governor")
        prev = r["hash"]; out.append(b)
    return out
def serve(keyfile, logdir, sock, phase, user=None):
    import run19; from auth12 import ed25519_public_from_seed, ed25519_sign
    g = run19.grant(phase); C = json.loads((S / "prereg.json").read_text()); seed = Path(keyfile).read_bytes(); assert ed25519_public_from_seed(seed).hex() == C["governor_pubkey"], "governor key does not match the protocol"
    pol = {"policy_sha256": hashlib.sha256((S / "governor20.py").read_bytes()).hexdigest(), "grant_sha256": hashlib.sha256((S / "grant.json").read_bytes()).hexdigest(), "phase": phase}
    Path(logdir).mkdir(parents=True, exist_ok=True); L = Log(Path(logdir) / f"governor_{phase}.jsonl", seed); P = Policy(C, g, phase); [P.apply(b["proposal"]) for b in L.B if b["type"] == "receipt"]; L.add({"type": "start", "unix": int(time.time()), **pol}); lock = threading.RLock()
    def end(*_):
        with lock: L.add({"type": "stop", "unix": int(time.time())}); os._exit(0)          # signed end of the log: a later cut is noticed
    signal.signal(signal.SIGTERM, end)
    def decide(p):
        with lock:
            now = int(time.time()); rev = (S / "REVOKED").exists() or not (S / "grant.json").exists() or hashlib.sha256((S / "grant.json").read_bytes()).hexdigest() != pol["grant_sha256"]; why = P.judge(p, now, rev)
            if why: L.add({"type": "refusal", "unix": now, "reason": why, "proposal": p if len(json.dumps(p)) < 20000 else H(p)}); return {"approved": False, "reason": why}
            r = {"receipt_id": f"{phase}-{L.n}", "op": p["op"], "ledger": p["ledger"], "nonce": p["nonce"], "payload_sha256": H(p["payload"]), "ledger_head": p["ledger_head"], "issued_unix": now, "expires_unix": min(now + TTL, g["expires_unix"]), "uses": 1, **pol}
            r = {"receipt": r, "sig": ed25519_sign(seed, canon(r)).hex()}; L.add({"type": "receipt", "proposal": p, **r}); P.apply(p); return {"approved": True, **r}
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
    Path(sock).unlink(missing_ok=True); V = type("V", (socketserver.ThreadingMixIn, socketserver.UnixStreamServer), {"daemon_threads": True, "request_queue_size": 64}); print("governor ready", flush=True); srv = V(sock, Q); os.chmod(sock, 0o666); srv.serve_forever()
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
    """after the run; ledgers = {name: path or [path, ...]}, set-aside failed ledgers included. Every log entry signed, log begun and ended by the governor, every receipt valid, the whole sequence of approvals replayed through the policy;
    every opened ledger published; every anchored head in it, in order; a finished ledger closed by a receipt over its last record; its batches, totals, inheritances and gate scores equal to those approved. Returns a list of faults"""
    bad = []; pub = bytes.fromhex(C["governor_pubkey"]); B = read(log, lambda h, sig: verify(pub, h, sig)); runs = []; cur = {}
    if hashlib.sha256((S / "grant.json").read_bytes()).hexdigest() != pol["grant_sha256"]: return ["grant file is not the one named by the policy"]
    P = Policy(C, json.loads((S / "grant.json").read_text())["body"], pol["phase"])
    if not B or B[0]["type"] != "start" or B[-1]["type"] != "stop": bad.append("governor log has no signed start or no signed end")
    for b in B:
        if b["type"] == "start" and any(b[k] != v for k, v in pol.items()): bad.append("governor ran under another policy or grant")
        if b["type"] == "receipt":
            p = b["proposal"]; why = P.judge(p, b["receipt"]["issued_unix"], False)
            if why: bad.append(f"entry {b['n']}: approved although {why}"); continue
            P.apply(p)
            try: check(b, p, pub, verify, b["receipt"]["issued_unix"], pol)
            except PermissionError as e: bad.append(str(e))
            if p["op"] == "open": cur[p["ledger"]] = (p["ledger"], []); runs.append(cur[p["ledger"]])
            cur[p["ledger"]][1].append(p)
    F = {}
    for name, ps in ledgers.items():
        for path in [ps] if isinstance(ps, (str, Path)) else ps:
            X = []
            for l in Path(path).read_text().splitlines():
                try: X.append(json.loads(l))
                except ValueError: break          # a crash can cut the last line; a cut finished ledger fails below
            if X: F[X[0]["hash"]] = (name, X, Path(path).name.startswith("failed_"))
            else: bad.append(f"{path}: empty ledger")
    for name, q in runs:
        n2, X, failed = F.pop(q[0]["ledger_head"], (None, None, None))
        if n2 != name: bad.append(f"{name}: approved run was not published"); continue
        pos = {x["hash"]: i for i, x in enumerate(X)}; at = [pos.get(p["ledger_head"], -1) for p in q]
        if min(at) < 0 or at != sorted(at): bad.append(f"{name}: record anchored by the governor is missing or reordered")
        if failed:
            if q[-1]["op"] == "close": bad.append(f"{name}: finished run was set aside as failed")
            continue
        if q[-1]["op"] != "close" or at[-1] != len(X) - 1 or X[-1]["body"].get("runs_authorised") != q[-1]["payload"]["runs"]: bad.append(f"{name}: last record is not closed by a receipt over the approved total")
        M = [x["body"] for x in X if x["body"]["type"] == "metagen" and x["body"]["adopted"] is not None]; I = [p["payload"] for p in q if p["op"] == "inherit"]
        if [(m["arm"], m["gen"], m["candidates"][m["adopted"]]["genome"], m["gates"]) for m in M] != [(p["arm"], p["gen"], p["child"], p["gates"]) for p in I]: bad.append(f"{name}: inheritances and receipts differ")
    if F: bad.append(f"ledgers without any approval: {sorted(v[0] for v in F.values())}")
    done = [n for n, q in runs if q[-1]["op"] == "close"]
    if sorted(done) != sorted(ledgers): bad.append("not exactly one finished run per ledger")
    return bad
if __name__ == "__main__":
    if not sys.flags.isolated: raise SystemExit("start with python3 -I -B")
    sys.path[:0] = [str(S)]
    if sys.argv[1] == "unit": e = os.environ; serve(e["CREDENTIALS_DIRECTORY"] + "/key", e["STATE_DIRECTORY"], e["RUNTIME_DIRECTORY"] + "/governor.sock", sys.argv[2], "stage20run")          # started by governor_unit.sh
    else: serve(*sys.argv[2:6])
