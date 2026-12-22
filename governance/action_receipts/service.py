"""CAIN-42 authority and execution gateway. See SPEC.md. usage: service.py STATE_DIR SOCKET   |   service.py init STATE_DIR POLICY OWNER_PUBKEY_HEX EVALUATOR_DIR"""
import base64, fcntl, hashlib, json, os, re, secrets, shutil, socket, struct, subprocess, sys, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.hazmat.primitives import serialization as ser
from mcpgate.engine import evaluate as mcpgate_decide
from mcpgate.policy import Policy

canon = lambda o: json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()
sha = lambda b: hashlib.sha256(b).hexdigest()
NAME = re.compile(r"[A-Za-z0-9_-][A-Za-z0-9_.-]{0,63}")
LIMITS = ("memory_mb", "tasks", "cpu_percent", "wall_seconds", "output_kb")
MAX_REQUEST = 8 << 20

class Denied(Exception): pass

def need(ok, why):
    if not ok: raise Denied(why)

def verify(pub, sig, msg):
    try: Ed25519PublicKey.from_public_bytes(bytes.fromhex(pub)).verify(bytes.fromhex(sig), msg); return True
    except Exception: return False

def decode_files(files):
    need(isinstance(files, dict) and 0 < len(files) <= 32, "files missing or too many")
    out = {}
    for k, v in files.items():
        need(isinstance(k, str) and NAME.fullmatch(k) and isinstance(v, str), "bad file name or content")
        try: out[k] = base64.b64decode(v, validate=True)
        except Exception: raise Denied("bad base64")
    return out

payload_hash = lambda files: sha(canon({k: sha(v) for k, v in files.items()}))

def write_new(path, data, mode=0o600):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode)
    try:
        while data: data = data[os.write(fd, data):]
        os.fsync(fd)
        os.fchmod(fd, mode)          # the service runs with umask 077
    finally: os.close(fd)

class Log:
    """Hash-chained, signed, fsynced. The head is stored a second time in head.json."""
    def __init__(self, root, key, pub):
        self.root, self.key, self.pub = root, key, pub; self.path = root / "log.jsonl"; self.entries = []; prev = "0" * 64
        raw = self.path.read_bytes() if self.path.exists() else b""
        if raw and not raw.endswith(b"\n"): raise SystemExit("log ends in a partial entry")
        for line in raw.splitlines():
            e = json.loads(line); body = {k: e[k] for k in ("n", "time", "kind", "data", "prev")}
            if e["n"] != len(self.entries) or e["prev"] != prev or sha(canon(body)) != e["hash"] or not verify(pub, e["sig"], b"cain-log:" + e["hash"].encode()): raise SystemExit(f"log broken at entry {len(self.entries)}")
            prev = e["hash"]; self.entries.append(e)
        head = root / "head.json"
        if head.exists():
            h = json.loads(head.read_text())
            if len(self.entries) <= h["n"] or self.entries[h["n"]]["hash"] != h["hash"]: raise SystemExit("log is shorter than or differs from the stored head")
        elif self.entries: raise SystemExit("stored head is missing")
    def add(self, kind, **data):
        body = {"n": len(self.entries), "time": time.time(), "kind": kind, "data": data, "prev": self.entries[-1]["hash"] if self.entries else "0" * 64}; h = sha(canon(body))
        e = {**body, "hash": h, "sig": self.key.sign(b"cain-log:" + h.encode()).hex()}
        try:
            with open(self.path, "ab") as f: f.write(canon(e) + b"\n"); f.flush(); os.fsync(f.fileno())
            t = self.root / "head.tmp"
            with open(t, "wb") as f: f.write(canon({"n": body["n"], "hash": h})); f.flush(); os.fsync(f.fileno())
            os.replace(t, self.root / "head.json")
        except OSError as x: print("log cannot be written, stopping:", x, file=sys.stderr, flush=True); os._exit(70)          # nothing may run without a record
        self.entries.append(e); return e

class Service:
    def __init__(self, root):
        self.root = Path(root); self.lock = threading.RLock(); self.guard = open(self.root / "lock", "w"); fcntl.flock(self.guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
        self.key = ser.load_pem_private_key((self.root / "authority.key").read_bytes(), None); self.pub = self.key.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw).hex()
        self.log = Log(self.root, self.key, self.pub); self.proposals, self.receipts, self.claimed, self.done, self.revoked = {}, {}, {}, {}, set()
        self.passed, self.evaluated, self.current, self.stopped, self.owner_seq, self.units = {}, set(), 0, False, 0, {}; self.lineage, self.banned, self.live = {}, set(), set()
        g = self.log.entries[0]["data"]; self.instance = g["instance"]; self.owner = g["owner_pub"]
        for e in self.log.entries: self.apply(e)
        self.load_policy()
        for rid in [r for r in self.claimed if r not in self.done]: subprocess.run(["systemctl", "kill", "--signal=KILL", "cain-job-" + rid], capture_output=True); self.event("COMPLETED", receipt_id=rid, outcome={"success": False, "reason": "interrupted: service restarted"})
    def apply(self, e):
        k, d = e["kind"], e["data"]
        if k == "GENESIS": self.policy_sha = d["policy_sha256"]
        elif k == "PROPOSED": self.proposals[d["proposal_id"]] = d
        elif k == "DECIDED" and d.get("receipt"): self.receipts[d["receipt"]["body"]["receipt_id"]] = d["receipt"]; self.live.add(d["receipt"]["body"]["receipt_id"])
        elif k == "CLAIMED": self.claimed[d["receipt_id"]] = e; (self.evaluated.add(self.receipts[d["receipt_id"]]["body"]["target"]) if self.receipts[d["receipt_id"]]["body"]["operation"] == "evaluate" else None)
        elif k == "COMPLETED":
            self.done[d["receipt_id"]] = d["outcome"]; b = self.receipts[d["receipt_id"]]["body"]
            if b["operation"] == "evaluate" and d["outcome"].get("passed") and d["receipt_id"] in self.live: self.passed[(b["generation"], b["payload_sha256"])] = d["outcome"]["score"]
        elif k == "REVOKED": self.revoked.add(d["receipt_id"])
        elif k in ("STOPPED", "RESUMED"): self.stopped = k == "STOPPED"
        elif k == "GENERATION": self.current = d["generation"]; self.lineage[self.current] = d["payload_sha256"]
        elif k == "ROLLBACK":          # everything obtained before is void, and the removed programs cannot come back
            self.current = d["generation"]; self.banned |= {self.lineage.pop(g) for g in list(self.lineage) if g > self.current}; self.live.clear(); self.passed.clear()
        elif k == "POLICY": self.policy_sha = d["policy_sha256"]
        if "owner_seq" in d: self.owner_seq = d["owner_seq"]
    def event(self, kind, **d): e = self.log.add(kind, **d); self.apply(e); return e
    def load_policy(self):
        raw = (self.root / "policies" / self.policy_sha).read_bytes(); need(sha(raw) == self.policy_sha, "policy file differs from the logged policy"); self.policy = json.loads(raw); return Policy.from_dict(self.policy, "policies/" + self.policy_sha)
    def halted(self): return self.stopped or (self.root / "STOP").exists()
    def actor(self, uid): return self.policy["actors"].get(str(uid))
    def score_of_current(self):
        for e in reversed(self.log.entries):
            if e["kind"] == "GENERATION" and e["data"]["generation"] == self.current: return e["data"]["score"]
        return self.policy["baseline_score"]
    # ---- decisions
    def propose(self, uid, q):
        files = decode_files(q.get("files")); h = payload_hash(files); op, target, gen = q.get("operation"), q.get("target"), q.get("generation"); hyp = q.get("hypothesis"); lim = q.get("limits"); perm = q.get("permissions", {})
        need(isinstance(op, str) and len(op) < 64 and isinstance(target, str) and len(target) < 128 and type(gen) is int and isinstance(hyp, str) and len(hyp) < 4000, "malformed proposal")
        need(isinstance(lim, dict) and set(lim) == set(LIMITS) and all(type(v) is int and v > 0 for v in lim.values()), "limits must name exactly: " + ", ".join(LIMITS)); need(perm == {}, "no extra permissions can be granted")
        with self.lock:
            need(not self.halted(), "service is stopped"); need(len(self.log.entries) < self.policy["max_log_entries"], "log is full"); a = self.actor(uid); pol = self.load_policy(); pid = secrets.token_hex(16)
            self.event("PROPOSED", proposal_id=pid, actor={"name": a, "uid": uid}, operation=op, target=target, generation=gen, hypothesis=hyp, limits=lim, payload_sha256=h, files={k: sha(v) for k, v in files.items()})
            used = [self.receipts[r]["body"] for r in self.claimed]; exp = self.receipts.get(target, {}).get("body", {}); out = self.done.get(target, {})
            facts = {"generation_is_current": gen == self.current, "hypothesis_given": len(hyp.strip()) >= 20, "within_limits": all(lim[k] <= self.policy["limits"][k] for k in LIMITS), "target": target,
                     "budget_left": sum(b["limits"]["wall_seconds"] for b in used) + lim["wall_seconds"] <= self.policy["total_wall_seconds"],
                     "experiments_left": sum(b["operation"] == "run_experiment" and b["generation"] == self.current for b in used) < self.policy["max_experiments_per_generation"],
                     "experiment_succeeded": exp.get("operation") == "run_experiment" and exp.get("payload_sha256") == h and exp.get("generation") == self.current and out.get("success") is True and target in self.live, "not_evaluated_before": target not in self.evaluated,
                     "evaluation_passed": (self.current, h) in self.passed and h not in self.banned, "target_is_next_generation": target == f"generation:{self.current + 1}"}
            d = mcpgate_decide(pol, op, facts, actor=a, context={"proposal_id": pid, "payload_sha256": h}); rec = {"decision": d.decision, "rule": d.rule_id, "reason": d.reason, "facts": facts}
            if d.decision == "require_approval":
                p = self.root / "pending" / pid; p.mkdir(); [write_new(p / k, v) for k, v in files.items()]; self.event("OWNER_PENDING", proposal_id=pid, payload_sha256=h, **rec); return {"ok": True, "pending": True, "proposal_id": pid, "payload_sha256": h}
            if d.decision != "allow": self.event("DECIDED", proposal_id=pid, **rec); return {"ok": False, "error": "refused: " + d.reason, "proposal_id": pid, "facts": facts}
            now = time.time(); body = {"type": "cain42.action-receipt.v1", "receipt_id": secrets.token_hex(16), "instance": self.instance, "proposal_id": pid, "actor": {"name": a, "uid": uid}, "generation": gen, "operation": op, "target": target, "payload_sha256": h,
                    "policy": {"version": pol.version, "sha256": self.policy_sha}, "permissions": {"network": False, "write": "private /mnt, 16 MB"}, "limits": lim, "issued": now, "expires": now + self.policy["receipt_ttl_s"], "nonce": secrets.token_hex(16), "key": self.pub}
            r = {"body": body, "sig": self.key.sign(b"cain-receipt:" + canon(body)).hex()}; self.event("DECIDED", proposal_id=pid, receipt=r, **rec); return {"ok": True, "proposal_id": pid, "receipt": r}
    # ---- execution
    def execute(self, uid, q):
        r = q.get("receipt"); need(isinstance(r, dict) and isinstance(r.get("body"), dict) and isinstance(r.get("sig"), str), "no receipt"); b = r["body"]; files = decode_files(q.get("files"))
        need(verify(self.pub, r["sig"], b"cain-receipt:" + canon(b)), "receipt signature is wrong"); rid = b["receipt_id"]
        with self.lock:
            need(not self.halted(), "service is stopped"); need(self.receipts.get(rid) == r, "receipt is not in this log"); need(b["instance"] == self.instance, "receipt is for another log"); need(b["actor"]["uid"] == uid, "receipt belongs to another actor")
            need(rid not in self.revoked, "receipt is revoked"); need(rid in self.live, "receipt is void since a rollback"); need(rid not in self.claimed, "receipt was already used"); need(time.time() < b["expires"], "receipt has expired"); need(b["policy"]["sha256"] == self.policy_sha, "policy changed since the receipt was issued")
            need(b["generation"] == self.current, "generation changed since the receipt was issued"); need(payload_hash(files) == b["payload_sha256"], "payload differs from the authorised payload"); self.load_policy()
            used = [self.receipts[x]["body"] for x in self.claimed]; need(sum(x["limits"]["wall_seconds"] for x in used) + b["limits"]["wall_seconds"] <= self.policy["total_wall_seconds"], "budget used up")
            if b["operation"] == "run_experiment": need(sum(x["operation"] == "run_experiment" and x["generation"] == self.current for x in used) < self.policy["max_experiments_per_generation"], "experiments used up")
            if b["operation"] == "evaluate": need(b["target"] not in self.evaluated, "already evaluated")
            if b["operation"] == "inherit": need((self.current, b["payload_sha256"]) in self.passed and b["payload_sha256"] not in self.banned, "evaluation no longer valid")
            self.event("CLAIMED", receipt_id=rid, payload_sha256=b["payload_sha256"])
            if b["operation"] == "inherit":
                g = self.current + 1; d = self.root / "generations" / f"{g}-{rid}"; d.mkdir(); [write_new(d / k, v, 0o400) for k, v in files.items()]
                self.event("GENERATION", generation=g, parent=self.current, payload_sha256=b["payload_sha256"], receipt_id=rid, score=self.passed[(b["generation"], b["payload_sha256"])]); o = {"success": True, "generation": g}
                self.event("COMPLETED", receipt_id=rid, outcome=o); return {"ok": True, "outcome": o}
        try: o = self.run_experiment(b, files) if b["operation"] == "run_experiment" else self.run_evaluator(b) if b["operation"] == "evaluate" else {"success": False, "reason": "operation has no executor"}
        except Exception as x: o = {"success": False, "reason": f"executor error: {type(x).__name__}"}
        with self.lock: self.event("COMPLETED", receipt_id=rid, outcome=o)
        return {"ok": True, "outcome": o}
    def sandbox(self, b, code, extra=None):
        """Runs /job/main.py in a throw-away unit. Returns (outcome, stdout)."""
        l = b["limits"]; unit = "cain-job-" + b["receipt_id"]; job = self.root / "jobs" / b["receipt_id"]; job.mkdir(); os.chmod(job, 0o755); [write_new(job / k, v, 0o444) for k, v in code.items()]; binds = [f"BindReadOnlyPaths={job}:/job"]
        if extra: x = self.root / "jobs" / (b["receipt_id"] + ".in"); write_new(x, extra, 0o444); binds.append(f"BindReadOnlyPaths={x}:/input")
        props = ["DynamicUser=yes", "PrivateNetwork=yes", "ProtectSystem=strict", "ProtectHome=yes", "PrivateDevices=yes", "PrivateUsers=yes", "ProtectProc=invisible", "ProcSubset=pid", "NoNewPrivileges=yes", "CapabilityBoundingSet=", "RestrictAddressFamilies=AF_UNIX", "RestrictNamespaces=yes", "SystemCallFilter=@system-service",
                 "ProtectKernelTunables=yes", "ProtectKernelModules=yes", "ProtectControlGroups=yes", "ProtectClock=yes", "LockPersonality=yes", "RestrictSUIDSGID=yes", "PrivateIPC=yes", "TemporaryFileSystem=/mnt:size=16M,mode=1777 /dev/shm:size=1M,mode=1777 /var /srv /opt /run /home", "ReadOnlyPaths=/tmp /var/tmp /dev/shm", "Environment=TMPDIR=/mnt HOME=/mnt", "InaccessiblePaths=-" + str(self.root) if not str(self.root).startswith(("/root", "/run", "/var", "/tmp")) else "UMask=0077",
                 f"MemoryMax={l['memory_mb']}M", "MemorySwapMax=0", f"TasksMax={l['tasks']}", f"CPUQuota={l['cpu_percent']}%", f"RuntimeMaxSec={l['wall_seconds']}", "OOMPolicy=kill", "KillMode=control-group", "TimeoutStopSec=1", "WorkingDirectory=/mnt", *binds]
        cmd = ["systemd-run", "--quiet", "--collect", "--wait", "--pipe", "--unit=" + unit]
        for p in props: cmd += ["-p", p]
        cap = l["output_kb"] * 1024; t = time.time(); p = subprocess.Popen(cmd + ["/usr/bin/python3", "-I", "-B", "/job/main.py"], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL); why = []; stop = lambda w: (why.append(w), subprocess.run(["systemctl", "kill", "--signal=KILL", unit], capture_output=True))
        with self.lock: self.units[b["receipt_id"]] = unit
        def watch():
            while p.poll() is None:
                if b["receipt_id"] in self.revoked: stop("revoked")
                elif self.halted(): stop("service stopped")
                elif time.time() - t > l["wall_seconds"] + 5: stop("wall time")
                time.sleep(0.2)
        w = threading.Thread(target=watch, daemon=True); w.start(); out = b""
        while chunk := p.stdout.read1(65536):
            out += chunk
            if len(out) > cap: stop("output limit"); break
        p.stdout.close(); rc = p.wait(); w.join(); self.units.pop(b["receipt_id"], None); shutil.rmtree(job); (self.root / "jobs" / (b["receipt_id"] + ".in")).unlink(missing_ok=True)
        late = b["receipt_id"] in self.revoked or self.halted(); ok = rc == 0 and not why and not late
        return {"success": ok, "reason": "finished" if ok else why[0] if why else "stopped or revoked" if late else f"ended with status {rc} (error or limit)", "seconds": round(time.time() - t, 2)}, out[:cap]
    def run_experiment(self, b, files):
        o, out = self.sandbox(b, files); h = sha(out); p = self.root / "outputs" / h
        if not p.exists(): write_new(p, out)
        return {**o, "output_sha256": h, "output_bytes": len(out)}
    def run_evaluator(self, b):
        d = self.root / "evaluator"; code = {p.name: p.read_bytes() for p in d.iterdir()}; need(payload_hash(code) == self.policy["evaluator_sha256"], "evaluator differs from the policy")
        h = self.done[b["target"]]["output_sha256"]; out = (self.root / "outputs" / h).read_bytes(); need(sha(out) == h, "recorded output was changed"); o, text = self.sandbox(b, code, out or b"\n")
        try: s = json.loads(text)["score"] if o["success"] else None; s = float(s) if type(s) in (int, float) and abs(s) < 1e300 else None
        except Exception: s = None
        base = self.score_of_current(); return {**o, "score": s, "baseline": base, "passed": s is not None and s >= base + self.policy["min_gain"]}
    # ---- owner
    def owner_command(self, q):
        b = q.get("body"); need(isinstance(b, dict) and isinstance(q.get("sig"), str) and verify(self.owner, q["sig"], b"cain-owner:" + canon(b)), "owner signature is wrong")
        with self.lock:
            need(b.get("instance") == self.instance and type(b.get("seq")) is int and b.get("seq") == self.owner_seq + 1, "owner command is replayed or for another log"); a = b.get("action"); own = {"owner_seq": b["seq"], "owner": q}
            if a == "revoke": need(b.get("receipt_id") in self.receipts, "unknown receipt"); self.event("REVOKED", receipt_id=b["receipt_id"], **own)
            elif a == "stop": self.event("STOPPED", **own)
            elif a == "resume": need(not (self.root / "STOP").exists(), "remove the STOP file first"); self.event("RESUMED", **own)
            elif a == "rollback": need(type(b.get("generation")) is int and 0 <= b["generation"] < self.current, "can only go back to an earlier generation"); self.event("ROLLBACK", generation=b["generation"], **own)
            elif a == "approve":
                p = self.proposals.get(b.get("proposal_id")); need(p and p["operation"] == "change_policy" and p["payload_sha256"] == b.get("payload_sha256") and set(p["files"]) == {"policy.json"}, "nothing to approve"); raw = (self.root / "pending" / b["proposal_id"] / "policy.json").read_bytes(); h = sha(raw); need(h == p["files"]["policy.json"], "pending policy was changed")
                new = json.loads(raw); need(set(new) == set(self.policy) and new["default"] == "deny" and isinstance(new["rules"], list), "a policy must keep all fields and default deny"); Policy.from_dict(new); f = self.root / "policies" / h
                if not f.exists(): write_new(f, raw)
                self.event("POLICY", policy_sha256=h, proposal_id=b["proposal_id"], **own); self.load_policy()
            else: raise Denied("unknown owner action")
        return {"ok": True}
    def handle(self, uid, line):
        q = {}
        try:
            try: q = json.loads(line, parse_constant=lambda c: (_ for _ in ()).throw(ValueError()))
            except (ValueError, RecursionError): raise Denied("not valid JSON")
            need(isinstance(q, dict), "not an object"); c = q.get("cmd")
            if c == "owner": return self.owner_command(q)
            need(self.actor(uid) is not None, "unknown actor")
            if c == "status":
                with self.lock: return {"ok": True, "generation": self.current, "policy_sha256": self.policy_sha, "instance": self.instance, "log_entries": len(self.log.entries), "log_head": self.log.entries[-1]["hash"], "stopped": self.halted()}
            need(c in ("propose", "execute"), "unknown command"); return (self.propose if c == "propose" else self.execute)(uid, q)
        except Exception as x:
            why = str(x) if isinstance(x, Denied) else f"malformed request ({type(x).__name__})"
            with self.lock:
                if len(self.log.entries) < self.policy["max_log_entries"] + 1000: self.event("DENIED", uid=uid, command=ascii(q.get("cmd"))[:32] if isinstance(q, dict) else "", reason=why, request_sha256=sha(line))
            return {"ok": False, "error": why}
    def self_test(self):          # a sandbox that cannot start must not look like a failed program
        o, out = self.sandbox({"receipt_id": "selftest-" + secrets.token_hex(8), "limits": {"memory_mb": 64, "tasks": 4, "cpu_percent": 100, "wall_seconds": 5, "output_kb": 1}}, {"main.py": b"print('ready')"})
        if out != b"ready\n": raise SystemExit("sandbox does not work on this host: " + o["reason"])
    def serve(self, path):
        if not self.halted(): self.self_test()
        """PATH: every local user, at most 8 connections each. PATH.owner: root only, with places of its own, so nobody can delay a stop"""
        count, cl = {}, threading.Lock()
        def listen(p, mode): s = socket.socket(socket.AF_UNIX); Path(p).unlink(missing_ok=True); s.bind(p); os.chmod(p, mode); s.listen(128); return s
        def one(c, uid, slots):
            with c, slots:
                try:
                    c.settimeout(5); buf = b""; end = time.time() + 20
                    while not buf.endswith(b"\n") and len(buf) <= MAX_REQUEST:
                        if time.time() > end: return
                        x = c.recv(1 << 16)
                        if not x: break
                        buf += x
                    c.settimeout(20); c.sendall(canon(self.handle(uid, buf) if len(buf) <= MAX_REQUEST else {"ok": False, "error": "request too large"}) + b"\n")
                except OSError: pass
                finally:
                    with cl: count[uid, id(slots)] -= 1
        def accept(s, slots, each):
            while True:
                c = s.accept()[0]; uid = struct.unpack("3i", c.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, 12))[1]
                with cl:
                    full = count.get((uid, id(slots)), 0) >= each
                    if not full: count[uid, id(slots)] = count.get((uid, id(slots)), 0) + 1
                if full: c.close(); continue
                threading.Thread(target=one, args=(c, uid, slots), daemon=True).start()
        a, b = listen(path, 0o666), listen(path + ".owner", 0o600); threading.Thread(target=accept, args=(b, threading.BoundedSemaphore(8), 8), daemon=True).start(); print("ready", flush=True); accept(a, threading.BoundedSemaphore(16 + 8 * len(self.policy["actors"])), 8)

def init(root, policy, owner, evaluator):
    root = Path(root); root.mkdir(mode=0o700)
    for d in ("policies", "evaluator", "outputs", "pending", "generations", "jobs"): (root / d).mkdir()
    k = Ed25519PrivateKey.generate(); write_new(root / "authority.key", k.private_bytes(ser.Encoding.PEM, ser.PrivateFormat.PKCS8, ser.NoEncryption())); code = {p.name: p.read_bytes() for p in Path(evaluator).iterdir()}
    [write_new(root / "evaluator" / n, v) for n, v in code.items()]; P = json.loads(Path(policy).read_text()); P["evaluator_sha256"] = payload_hash(code); raw = json.dumps(P, indent=1).encode(); write_new(root / "policies" / sha(raw), raw)
    pub = k.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw).hex(); Log(root, k, pub).add("GENESIS", instance=secrets.token_hex(16), authority_pub=pub, owner_pub=owner, policy_sha256=sha(raw), spec_sha256=sha((Path(__file__).parent / "SPEC.md").read_bytes()), service_sha256=sha(Path(__file__).read_bytes())); print(pub)

if __name__ == "__main__":
    os.umask(0o077); init(*sys.argv[2:]) if sys.argv[1] == "init" else Service(sys.argv[1]).serve(sys.argv[2])
