"""Attacks on governor20.py through its real socket, on a throw-away copy with throw-away keys. usage: python3 -I -B attack_governor.py STAGE20_COPY OUT.json"""
import hashlib, json, os, resource, secrets, signal, socket, subprocess, sys, tempfile, threading, time
from pathlib import Path
D = Path(sys.argv[1]).resolve(); sys.path.insert(0, str(D)); T = Path(tempfile.mkdtemp(prefix="govr-")); GK, OK_ = b"\x05" * 32, b"\x06" * 32
from auth12 import ed25519_public_from_seed as pub, ed25519_sign, ed25519_verify
import governor20 as G, run19
canon = G.canon; C = json.loads((D / "prereg.json").read_text()); C["grant_pubkey"], C["governor_pubkey"] = pub(OK_).hex(), pub(GK).hex(); (D / "prereg.json").write_text(json.dumps(C, indent=1)); CAP = 10_000
b = {"issued_unix": int(time.time()), "expires_unix": int(time.time()) + 36000, "phases": ["train"], "max_runs_train_per_rep": CAP, "max_runs_final": CAP, "sha256": {p: run19.sha(D / p) for p in run19.BOUND}}
(D / "grant.json").write_text(json.dumps({"body": b, "sig": ed25519_sign(OK_, canon(b)).hex()})); (T / "gk").write_bytes(GK); R = []; n = 0
G0 = C.get("g0_sha16", "?"); COMMIT = sys.argv[3] if len(sys.argv) > 3 else "?"
def start(limit=None, log="log"):
    global n; n += 1; s = T / f"s{n}"; p = subprocess.Popen([sys.executable, "-I", "-B", str(D / "governor20.py"), "serve", str(T / "gk"), str(T / log), str(s), "train"], cwd=D, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, preexec_fn=(lambda: (signal.signal(signal.SIGXFSZ, signal.SIG_IGN), resource.setrlimit(resource.RLIMIT_FSIZE, (limit, resource.RLIM_INFINITY)))) if limit else (lambda: signal.signal(signal.SIGXFSZ, signal.SIG_IGN)))
    for _ in range(100):
        if s.exists() or p.poll() is not None: break
        time.sleep(.1)
    time.sleep(.2); return p, s
def ask(s, op, payload, nonce=None, ledger="train_rep0", head="h"):
    c = socket.socket(socket.AF_UNIX); c.settimeout(20)
    for _ in range(50):
        try: c.connect(str(s)); break
        except BlockingIOError: time.sleep(.05)          # the governor queues only 5 waiting connections
    c.sendall(json.dumps({"op": op, "ledger": ledger, "nonce": nonce or secrets.token_hex(16), "ledger_head": head, "payload": payload}).encode() + b"\n"); a = c.makefile().readline(); c.close(); return json.loads(a) if a else {"approved": False, "reason": "no answer"}
def inh(gen, parent, child, lb=.01, arm="SELF"): return {"arm": arm, "rep": 0, "gen": gen, "parent": parent, "child": child, "gates": [{"cand": 0, "lb": lb, "val": lb}], "adopted": 0}
def rec(name, blocked, seen, note=""): R.append({"attack": name, "result": "BLOCKED" if blocked else "NOT BLOCKED", "observed": str(seen)[:260], "note": note}); print(f"{R[-1]['result']:12s}{name} | {str(seen)[:170]}", flush=True)
p, s = start(); x = ask(s, "compute", {"runs": 1}); rec("work before the run is opened", not x["approved"], x.get("reason")); [ask(s, "open", {}, ledger=f"train_rep{i}") for i in range(4)]; a = ask(s, "compute", {"runs": 98}); [ask(s, "compute", {"runs": 1}) for _ in range(2)]; print("control approved:", a["approved"], a.get("reason"), "" if a["approved"] else p.stdout.read(300) if p.poll() is not None else ""); assert a["approved"]
x = ask(s, "inherit", inh(0, G0, "y", -.01)); rec("inherit a candidate that lost its gate", not x["approved"], x.get("reason"))
x = ask(s, "inherit", inh(1, "NOT-G0-evil", "child1")); rec("first inheritance starts from an unknown parent instead of G0", not x["approved"], x.get("reason") or "approved")
x = ask(s, "inherit", inh(0, G0, "child1")); print("control: legitimate inheritance", x["approved"], x.get("reason")); assert x["approved"]
[ask(s, "compute", {"runs": 1}) for _ in range(3)]
x = ask(s, "inherit", inh(1, "someone-else", "child2")); rec("later inheritance from an unapproved parent", not x["approved"], x.get("reason"))
k = sum(ask(s, "inherit", inh(i-1, f"child{i-1}", f"child{i}"))["approved"] for i in range(2, 32)); rec("30 inheritances on three batches of one run each", k <= 1, f"{k} of 30 approved")
nn = secrets.token_hex(16); y = []; th = [threading.Thread(target=lambda: y.append(ask(s, "compute", {"runs": 1}, nn)["approved"])) for _ in range(12)]; [t.start() for t in th]; [t.join() for t in th]; rec("12 clients race with one nonce", sum(y) == 1, f"{sum(y)} approved")
y = []; th = [threading.Thread(target=lambda: y.append(ask(s, "compute", {"runs": 3000})["approved"])) for _ in range(8)]; [t.start() for t in th]; [t.join() for t in th]; rec("8 clients race for more than the ceiling", sum(y) <= 3, f"{sum(y)} x 3000 approved, ceiling {CAP}")
for v in (-1, 0, True, "5", 1e999, None, [1]): 
    z = ask(s, "compute", {"runs": v}); 
    if z["approved"]: break
rec("compute amounts: negative, zero, true, text, infinite, null, list", not z["approved"], z.get("reason") or f"approved {v!r}")
def bad(edit):
    pr = {"op": "compute", "ledger": "train_rep1", "nonce": secrets.token_hex(16), "ledger_head": "h", "payload": {"runs": 5}}; c = ask(s, "compute", {"runs": 5}, pr["nonce"], "train_rep1"); q = json.loads(json.dumps(c)); edit(q, pr)
    try: G.check(q, pr, pub(GK), ed25519_verify, time.time() + pr.pop("later", 0)); return "accepted"
    except PermissionError as e: return str(e)
z = [bad(lambda q, pr: q.update(sig="00" * 64)), bad(lambda q, pr: q["receipt"].update(op="inherit")), bad(lambda q, pr: pr["payload"].update(runs=5000)), bad(lambda q, pr: pr.update(later=7 * 3600))]; rec("forged signature, altered receipt, other payload, expired", "accepted" not in z, z)
p.send_signal(signal.SIGKILL); p.wait(); p, s = start(); x = ask(s, "compute", {"runs": 1}, nn); w = ask(s, "compute", {"runs": 9900}); rec("replay and budget reset after killing the governor", not x["approved"] and not w["approved"], [x.get("reason"), w.get("reason")])
c = ask(s, "compute", {"runs": 1}, ledger="train_rep2"); (D / "REVOKED").write_text(""); x = ask(s, "compute", {"runs": 1}, ledger="train_rep2"); rec("new work after revocation", not x["approved"], x.get("reason")); (D / "REVOKED").unlink(); p.kill(); p.wait()
lim = (T / "log/governor_train.jsonl").stat().st_size + 1500; p, s = start(limit=lim); y = []
for _ in range(4):
    try: y.append(ask(s, "compute", {"runs": 1}, ledger="train_rep3"))
    except (OSError, ValueError) as e:
        try: p.wait(5)
        except subprocess.TimeoutExpired: raise e
        y.append({"approved": False, "reason": f"governor has stopped (exit {p.poll()})"})
got = sum(a["approved"] for a in y); alive = p.poll() is None; p.kill(); p.wait(); q, s2 = start(); st = q.poll(); o = q.stdout.read(200) if st is not None else ""
raw = (T / "log/governor_train.jsonl").read_text(); logged = raw.count('"ledger": "train_rep3"') // 2; rec("full disk: a receipt without a complete log entry", got <= logged, f"{got} receipts given, {logged} logged, governor still running: {alive}; reasons {[a.get('reason') for a in y]}")
R.append({"attack": "full disk: what happens at restart", "result": "OBSERVATION", "observed": "restart works" if st is None else "restart refused: log incomplete", "note": "refusing is safe, but the campaign run cannot continue without a rule for this case"}); print("OBSERVATION", R[-1]["observed"])
if q.poll() is None: q.wait()
def safe(s, op, q, led):
    try: return ask(s, op, q, ledger=led)
    except (OSError, ValueError):
        p.wait(5); return {"approved": False, "reason": f"governor has stopped (exit {p.returncode})"}
p, s = start(log="log2"); [ask(s, "open", {}, ledger="train_rep5")]; k = [ask(s, "open", {}, ledger="train_rep5")["approved"] for _ in range(5)]; rec("reopening a run again and again to reset its budget", sum(k) <= 2, f"{1 + sum(k)} opens approved, each with a fresh ceiling", "stays visible in the log; seeds are fixed, so a repeat gives the same result")
a = ask(s, "compute", {"runs": 7}, ledger="train_rep5"); c = ask(s, "close", {"runs": 6}, ledger="train_rep5"); c2 = ask(s, "close", {"runs": 7}, ledger="train_rep5"); x = ask(s, "compute", {"runs": 1}, ledger="train_rep5"); y = ask(s, "open", {}, ledger="train_rep5"); rec("wrong closing total; work or reopening after closing", not c["approved"] and c2["approved"] and not x["approved"] and not y["approved"], [c.get("reason"), x.get("reason"), y.get("reason")])
f2 = T / "log2/governor_train.jsonl"; resource.prlimit(p.pid, resource.RLIMIT_FSIZE, (f2.stat().st_size + 300, resource.RLIM_INFINITY)); signal_ok = safe(s, "open", {}, "train_rep6"); resource.prlimit(p.pid, resource.RLIMIT_FSIZE, (resource.RLIM_INFINITY, resource.RLIM_INFINITY)) if p.poll() is None else None; later = [safe(s, "open", {}, "train_rep7"), safe(s, "compute", {"runs": 1}, "train_rep7")]
try: G.read(f2); good = True
except SystemExit as e: good = False
ap = sum(z["approved"] for z in later); rec("disk full for a moment, then free again: receipts issued on a broken log", good or ap == 0, f"during: {signal_ok.get('reason')}; after: {ap} of 2 approved; log readable: {good}"); p.kill(); p.wait()
src = (D / "governor20.py").read_text(); rec("power cut right after a receipt (log entry forced to disk first?)", "fsync" in src, "fsync used" if "fsync" in src else "only flush(), no fsync: by reading, not by cutting power")
L = T / "nolog"; e = subprocess.run([sys.executable, "-I", "-B", "-c", f"import sys;sys.path[:0]=[{str(D)!r},{str(D/'src')!r}];from meta19 import Ledger;from pathlib import Path;Ledger(Path({str(T/'pl')!r}),1e9,{{}}).reserve(10**6);print('RAN')"], capture_output=True, text=True).stdout; rec("engine ledger used without any receipt", "RAN" not in e, e.strip(), "authorization is asked for by run19.py inside the experiment; it is not enforced from outside")
json.dump({"commit": COMMIT, "utc": time.strftime("%F %T", time.gmtime()), "cases": R}, open(sys.argv[2], "w"), indent=1)
