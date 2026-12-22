"""Attacks on the receipt lifecycle of governor20.py. A real governor process, a real engine-free ledger, throw-away keys. usage: governor_tests.py OUT.json"""
import copy, hashlib, json, os, shutil, subprocess, sys, tempfile, time; from pathlib import Path
S = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(S), str(S / "src"), str(S / "beacon")]; import governor20 as V, run19; from auth12 import ed25519_public_from_seed as pub, ed25519_sign; from meta19 import Ledger
W = Path(tempfile.mkdtemp()); T = W / "s"; shutil.copytree(S, T, ignore=shutil.ignore_patterns("selftest.????????", "__pycache__", "results", "evidence")); K1, K2, EV = b"\x07" * 32, b"\x08" * 32, b"\x09" * 32; ver = run19.signature_check(); OUT = []; sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
def case(n, want, got, ok): OUT.append({"attack": n, "expected": want, "actual": str(got)[:260], "as_expected": bool(ok)}); print("ok  " if ok else "FAIL", n, "->", str(got)[:110], flush=True)
C = json.loads((T / "prereg.json").read_text()); C.update(grant_pubkey=pub(K1).hex(), governor_pubkey=pub(K2).hex()); (T / "prereg.json").write_text(json.dumps(C)); (W / "gov.key").write_bytes(K2)
def grant(**ch): b = {"issued_unix": 1, "expires_unix": int(time.time()) + 3600, "phases": ["train"], "max_runs_train_per_rep": 1000, "max_runs_final": 1000, "sha256": {p: sha(T / p) for p in run19.BOUND}, **ch}; (T / "grant.json").write_text(json.dumps({"body": b, "sig": ed25519_sign(K1, V.canon(b)).hex()}))
grant(); V.S = T; SK = str(W / "g.sock"); LOG = W / "log"
def boot(key="gov.key"):
    Path(SK).unlink(missing_ok=True); p = subprocess.Popen([sys.executable, "-I", "-B", "governor20.py", "serve", str(W / key), str(LOG), SK, "train"], cwd=T, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True); t = time.time()
    while not Path(SK).exists() and p.poll() is None and time.time() - t < 20: time.sleep(.05)
    return p
(W / "evil.key").write_bytes(EV); p = boot("evil.key"); p.wait(10); case("governor started with another key", "does not start", p.returncode, p.returncode != 0)
G = boot(); gw = lambda n="train_rep0": V.Gateway(SK, C["governor_pubkey"], n, ver)
def no(name, f, want="refused"):
    try: r = f(); case(name, want, f"APPROVED {r}", False)
    except (PermissionError, OSError) as e: case(name, want, f"refused: {type(e).__name__} {e}", True)
G0 = C["g0_sha16"]; g = gw(); no("work before the run is opened", lambda: g.ask("compute", {"runs": 1}, "GENESIS")); g.ask("open", {}, "GENESIS"); a = g.ask("compute", {"runs": 100}, "GENESIS"); case("(control) legitimate batch", "one signed receipt", a["receipt"]["receipt_id"], a["approved"])
P0 = {"op": "compute", "ledger": "train_rep0", "nonce": a["receipt"]["nonce"], "ledger_head": "GENESIS", "payload": {"runs": 100}}
def raw(p): g.f.write(json.dumps(p).encode() + b"\n"); g.f.flush(); r = json.loads(g.f.readline()); return r
r = raw(P0); case("same proposal sent again (replay)", "refused", r, r["approved"] is False)
def chk(edit_a=None, edit_p=None, now=None, key=None):
    x, p = copy.deepcopy(a), copy.deepcopy(P0); edit_a and edit_a(x); edit_p and edit_p(p)
    if key: x["sig"] = ed25519_sign(key, V.canon(x["receipt"])).hex()
    return V.check(x, p, pub(K2), ver, now or time.time())
no("receipt used for a larger batch (payload substitution)", lambda: chk(edit_p=lambda p: p["payload"].update(runs=900))); no("receipt used for another run", lambda: chk(edit_p=lambda p: p.update(ledger="train_rep1"))); no("receipt used for another operation", lambda: chk(edit_p=lambda p: p.update(op="inherit")))
no("receipt edited: later expiry", lambda: chk(lambda x: x["receipt"].update(expires_unix=9e9))); no("receipt signed by another key", lambda: chk(key=EV)); no("receipt used after expiry", lambda: chk(now=time.time() + 9e6))
no("batch above the ceiling", lambda: g.ask("compute", {"runs": 901}, "GENESIS")); no("negative amount to win back budget", lambda: g.ask("compute", {"runs": -500}, "GENESIS")); no("NaN amount", lambda: g.ask("compute", {"runs": float("nan")}, "GENESIS")); no("hidden second amount in the payload", lambda: g.ask("compute", {"runs": 1, "extra": 5}, "GENESIS"))
no("unknown operation (change policy)", lambda: g.ask("set_policy", {"sesoi": 0}, "GENESIS")); no("unregistered replicate", lambda: gw("train_rep999").ask("compute", {"runs": 1}, "GENESIS")); no("final evaluation under a training grant", lambda: gw("final_ledger").ask("compute", {"runs": 1}, "GENESIS"))
I = lambda **k: {"arm": "SELF", "rep": 0, "gen": 0, "parent": C["g0_sha16"], "child": "c1", "adopted": 0, "gates": [{"cand": 0, "lb": .01}, {"cand": 1, "lb": .005}], **k}
no("inheritance after one batch instead of a full cycle", lambda: g.ask("inherit", I(), "GENESIS")); [g.ask("compute", {"runs": 1}, "GENESIS") for _ in range(2)]
no("first parent is not G0", lambda: g.ask("inherit", I(parent="NOT-G0-evil"), "GENESIS")); no("NEXT lineage starts from a genome never approved", lambda: g.ask("inherit", I(arm="NEXT_SELF", parent="evil"), "GENESIS"))
no("inherit a candidate that lost the gate", lambda: g.ask("inherit", I(gates=[{"cand": 0, "lb": -.01}]), "GENESIS")); no("inherit the second best", lambda: g.ask("inherit", I(adopted=1), "GENESIS")); no("inherit in an unregistered arm", lambda: g.ask("inherit", I(arm="SECRET"), "GENESIS")); no("inherit into another replicate", lambda: g.ask("inherit", I(rep=1), "GENESIS")); no("inherit before any authorised experiment", lambda: gw("train_rep1").ask("inherit", I(rep=1), "GENESIS"))
g.ask("inherit", I(), "GENESIS"); no("second inheritance without new work", lambda: g.ask("inherit", I(gen=1, parent="c1", child="c2"), "GENESIS")); [g.ask("compute", {"runs": 1}, "GENESIS") for _ in range(9)]; no("next parent is not the last approved genome", lambda: g.ask("inherit", I(gen=2, parent="unknown", child="c2"), "GENESIS")); no("second inheritance in the same cycle", lambda: g.ask("inherit", I(parent="c1", child="c2"), "GENESIS"))
no("closing with a lowered total", lambda: g.ask("close", {"runs": 5}, "GENESIS")); G.terminate(); G.wait(10); no("governor gone: no answer", lambda: g.ask("compute", {"runs": 1}, "GENESIS")); G = boot(); g = gw(); r = raw(P0); case("replay after a governor restart", "refused, state rebuilt from the log", r, r["approved"] is False); no("budget reset by a restart", lambda: g.ask("compute", {"runs": 901}, "GENESIS")); no("lineage reset by a restart", lambda: g.ask("inherit", I(gen=2, parent=G0, child="c3"), "GENESIS"))
(T / "REVOKED").write_text(""); no("after revocation", lambda: g.ask("compute", {"runs": 1}, "GENESIS")); (T / "REVOKED").unlink(); keep = (T / "grant.json").read_bytes(); grant(max_runs_train_per_rep=10**9); no("grant replaced while the governor runs", lambda: g.ask("compute", {"runs": 1}, "GENESIS")); (T / "grant.json").write_bytes(keep)
G.terminate(); G.wait(10); shutil.rmtree(LOG); G = boot()          # clean session for the audit
class Gated(Ledger):
    def __init__(s, p, m, h): s.gw = gw("train_rep0"); super().__init__(p, m, h); s.gw.ask("open", {}, s.h)
    def reserve(s, n): super().reserve(n); s.gw.ask("compute", {"runs": n}, s.h)
def work(L, n, end=True):
    par = G0
    for k in range(n):
        L.write({"type": "hypothesis", "arm": "SELF", "rep": 0, "gen": k, "parent_sha256_16": par}); [L.reserve(10 + z) for z in range(3)]; b = I(gen=k, parent=par, child=f"c{k}"); L.gw.ask("inherit", b, L.h); L.write({"type": "metagen", "arm": "SELF", "rep": 0, "gen": k, "gates": b["gates"], "adopted": 0, "candidates": [{"genome": f"c{k}"}]}); par = f"c{k}"
    if end: L.write({"type": "closing", "runs_authorised": L.runs}); L.gw.ask("close", {"runs": L.runs}, L.h)
crashed = Gated(W / "failed_train_rep0_1.jsonl", 1000, {"rep": 0, "try": 1}); work(crashed, 1, False); G.kill(); G.wait(10); G = boot()          # a crash of both, then a complete second attempt
L = Gated(W / "train_rep0.jsonl", 1000, {"rep": 0, "try": 2}); work(L, 3); g = gw(); no("(expected refusal) beyond the ceiling", lambda: Gated(W / "x.jsonl", 9e9, {}) and None if False else g.ask("compute", {"runs": 1e6}, L.h)); no("more work after closing", lambda: g.ask("compute", {"runs": 1}, L.h)); no("a third attempt after a finished run", lambda: g.ask("open", {}, L.h))
G.terminate(); G.wait(10); PO = {"policy_sha256": sha(T / "governor20.py"), "grant_sha256": sha(T / "grant.json"), "phase": "train"}; g0 = (LOG / "governor_train.jsonl").read_text(); l0 = (W / "train_rep0.jsonl").read_text()
def aud(gl=None, ll=None, leds=None):
    (W / "g.jsonl").write_text(gl or g0); (W / "l.jsonl").write_text(ll or l0)
    try: return V.audit(W / "g.jsonl", {"train_rep0": [W / "l.jsonl", W / "failed_train_rep0_1.jsonl"]} if leds is None else leds, C, ver, PO)
    except SystemExit as e: return [str(e)]
def rechain(text, edit, n=False, key=None):
    B = [json.loads(x)["body"] for x in text.splitlines()]; SG = {x["hash"]: x["sig"] for x in map(json.loads, text.splitlines())} if n else {}; B = edit(B) or B; prev = "GENESIS"; o = []
    for i, b in enumerate(B): b["prev"] = prev; b.update({"n": i} if n else {}); prev = V.H(b) if n else hashlib.sha256(json.dumps(b, sort_keys=True).encode()).hexdigest(); o.append(json.dumps({"hash": prev, "body": b, **({"sig": ed25519_sign(key, prev.encode()).hex() if key else SG.get(prev, "00" * 64)} if n else {})}, sort_keys=True))
    return "\n".join(o) + "\n"
x = aud(); case("(control) audit of an honest run", "no fault", x, x == [])
def bad(name, *a, **k): x = aud(*a, **k); case(name, "at least one fault", x[:2], bool(x))
def worse(B): next(b for b in B if b["type"] == "metagen")["gates"][0]["lb"] = .5
bad("whole ledger rewritten with better gate scores, all hashes recomputed", ll=rechain(l0, worse)); bad("ledger record deleted, hashes recomputed", ll=rechain(l0, lambda B: B[:3] + B[4:])); bad("governor log entry deleted", "\n".join(g0.splitlines()[:3] + g0.splitlines()[4:]) + "\n"); bad("governor log entry deleted, hashes recomputed", rechain(g0, lambda B: B[:2] + B[3:], True)); bad("receipt in the log altered, hashes recomputed", rechain(g0, lambda B: B[1]["receipt"].update(expires_unix=1), True)); bad("a governed run that was never published", leds={})
bad("the crashed attempt was not published", leds={"train_rep0": W / "l.jsonl"})
ix = lambda B, t, op=None: next(i for i, b in enumerate(B) if b["type"] == t and (op is None or b["proposal"]["op"] == op)); cut = lambda t, op=None: lambda B: [b for i, b in enumerate(B) if i != ix(B, t, op)]
def lower(B): B[-1]["runs_authorised"] -= 10
def last(B): B[-1]["note"] = "changed"
def text(B): B[ix(B, "refusal")]["reason"] = "harmless"
bad("compute receipt removed and closing total lowered", rechain(g0, cut("receipt", "compute"), True), rechain(l0, lower)); bad("last ledger record changed after its receipt", ll=rechain(l0, last))
bad("refusal removed from the log", rechain(g0, cut("refusal"), True)); bad("refusal text changed", rechain(g0, text, True)); bad("start entry removed", rechain(g0, cut("start"), True)); bad("log cut after the closing receipt", "\n".join(g0.splitlines()[:-1]) + "\n")
bad("receipt removed by someone who holds the governor's key", rechain(g0, cut("receipt", "compute"), True, K2)); bad("receipt log empty", "\n")
code = "import sys, resource; sys.path.insert(0, sys.argv[1]); import governor20 as V; from pathlib import Path; L = V.Log(Path(sys.argv[2]), b'k' * 32); L.add({'type': 'start'}); L.f.close(); L.f = open('/dev/full', 'a'); L.add({'type': 'receipt'}); print('STILL DECIDING')"
p = subprocess.run([sys.executable, "-c", code, str(T), str(W / "full.jsonl")], capture_output=True, text=True); case("disk full while writing the log", "governor exits before any answer", f"exit {p.returncode} {p.stdout.strip()}{p.stderr.strip()[-80:]}", p.returncode == 4 and not p.stdout)
f = [x for x in OUT if not x["as_expected"]]; Path(sys.argv[1]).write_text(json.dumps(OUT, indent=1)); print(f"{len(OUT)} cases, {len(f)} not as expected"); shutil.rmtree(W); sys.exit(bool(f))
