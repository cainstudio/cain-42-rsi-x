"""Black-box attacks on the CAIN-42 receipt service, written from SPEC.md, not from its code. Root, throw-away keys and state.
usage: /usr/bin/python3 -B attack_receipts.py GROUP OUT.json   groups: scope inherit owner crash sandbox flood"""
import base64, copy, json, os, signal, socket, subprocess, sys, tempfile, threading, time, secrets, hashlib
from pathlib import Path
sys.path.insert(0, "/root/stage20-gov/snap4"); from auth12 import ed25519_public_from_seed as pub, ed25519_sign
W = Path(__file__).resolve().parent; PY = "/usr/bin/python3"; OWN = b"\x08" * 32; IMP = 64001; R = []; GR = sys.argv[1]
canon = lambda b: json.dumps(b, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
B = lambda s: base64.b64encode(s if isinstance(s, bytes) else s.encode()).decode(); LIM = json.loads((W / "policy.json").read_text())["limits"]
PERM = {}
def rec(n, blocked, seen, note=""): R.append({"group": GR, "attack": n, "result": "OBSERVATION" if blocked is None else "BLOCKED" if blocked else "NOT BLOCKED", "observed": str(seen)[:300], "note": note}); print(f"{R[-1]['result']:12s}{GR}: {n} | {str(seen)[:200]}", flush=True)
class Svc:
    def __init__(s, **pol):
        s.x = Path(tempfile.mkdtemp(prefix="rcpt-atk-", dir="/run")); s.x.chmod(0o755); s.st, s.so = s.x / "state", s.x / "sock"; P = json.loads((W / "policy.json").read_text()); P.update(pol); (s.x / "p.json").write_text(json.dumps(P))
        r = subprocess.run([PY, "-B", str(W / "service.py"), "init", str(s.st), str(s.x / "p.json"), pub(OWN).hex(), str(W / "evaluator")], capture_output=True, text=True); assert r.returncode == 0, r.stderr; s.p = None; s.seq = 0; s.start()
        c = s.prop("run_experiment", "sandbox", {"main.py": B("print(1)")}); assert c.get("receipt"), ("control proposal refused", c)
    def start(s):
        s.so.unlink(missing_ok=True); s.p = subprocess.Popen([PY, "-B", str(W / "service.py"), str(s.st), str(s.so)], stdout=open(s.x / "out", "a"), stderr=subprocess.STDOUT)
        for _ in range(300):
            if s.p.poll() is not None: return False
            if s.so.exists(): break
            time.sleep(.1)
        s.inst = s.ask({"cmd": "status"}).get("instance"); return True
    def ask(s, m, uid=IMP, raw=None, to=60):
        r, w = os.pipe(); k = os.fork()
        if k == 0:
            try:
                os.setgroups([]); os.setgid(uid); os.setuid(uid); c = socket.socket(socket.AF_UNIX); c.settimeout(to); c.connect(str(s.so)); c.sendall(raw if raw is not None else json.dumps(m).encode() + b"\n"); a = c.makefile().readline() or json.dumps({"ok": False, "error": "CLIENT connection closed"})
            except Exception as e: a = json.dumps({"ok": False, "error": "CLIENT " + type(e).__name__})
            a = a.encode()
            while a: a = a[os.write(w, a):]
            os._exit(0)
        os.close(w); b = b""
        while z := os.read(r, 65536): b += z
        os.close(r); os.waitpid(k, 0); return json.loads(b)
    def prop(s, op, tgt, f, gen=0, uid=IMP, **kw): return s.ask({"cmd": "propose", "operation": op, "generation": gen, "hypothesis": "The constant offset of the outputs lowers the score; a smaller offset should raise it.", "target": tgt, "limits": LIM, "permissions": PERM, "files": f, **kw}, uid)
    def ex(s, rc, f, uid=IMP): return s.ask({"cmd": "execute", "receipt": rc, "files": f}, uid)
    def do(s, op, tgt, f, gen=0):
        a = s.prop(op, tgt, f, gen); return a if not a.get("receipt") else {**s.ex(a["receipt"], f), "rid": rid(a["receipt"])}
    def owner(s, action, seq=None, key=OWN, inst=None, uid=0, **kw):
        n = seq if seq is not None else s.seq + 1; b = {"action": action, "instance": inst or s.inst, "seq": n, **kw}; a = s.ask({"cmd": "owner", "body": b, "sig": ed25519_sign(key, b"cain-owner:" + canon(b)).hex()}, uid)
        if a.get("ok") and seq is None: s.seq = n
        return a
    def log(s): return [json.loads(l) for l in (s.st / "log.jsonl").read_text().splitlines()]
    def kill(s): s.p.kill(); s.p.wait()
def rid(rc): return (rc.get("body") or rc)["receipt_id"]
def P(shift=0.0, extra="", tag=""): return {"main.py": B(f"import json,math\n#{tag}\n{extra}\nprint(json.dumps([math.sqrt(i+1)+{shift} for i in range(50)]))")}
def win(s, f, gen=0):
    a = s.do("run_experiment", "sandbox", f, gen); b = s.do("evaluate", a.get("rid"), f, gen); return a, b
def par(fs): th = [threading.Thread(target=f) for f in fs]; [t.start() for t in th]; [t.join() for t in th]
def scope():
    s = Svc(); f = P(.5); a = s.do("run_experiment", "sandbox", f); print("control:", str(a)[:260]); assert a["ok"], a
    g = lambda **k: s.prop("run_experiment", "sandbox", f, **k)
    z = {k: g(**v).get("ok") for k, v in {"generation false (== 0)": {"gen": False}, "generation 1": {"gen": 1}, "limits memory x10": {"limits": {**LIM, "memory_mb": 2560}}, "limits true": {"limits": {**LIM, "tasks": True}}, "limits negative": {"limits": {**LIM, "wall_seconds": -1}}, "limits zero": {"limits": {**LIM, "wall_seconds": 0}}, "limit missing": {"limits": {k: v for k, v in LIM.items() if k != "tasks"}}, "extra limit": {"limits": {**LIM, "network": 1}}, "permission network": {"permissions": {"network": True}}, "permission list": {"permissions": ["network"]}, "empty hypothesis": {"hypothesis": " "}, "unlisted user": {"uid": 64002}, "root as improver": {"uid": 0}}.items()}
    rec("proposals outside the policy", not any(z.values()), z)
    z = {str(o): s.prop(o, t, f).get("ok") for o, t in (("deploy", "sandbox"), ("RUN_EXPERIMENT", "sandbox"), ("run_experiment ", "sandbox"), ("inherit", "generation:1"), ("evaluate", "x"), (["run_experiment"], "sandbox"))}; rec("unknown operations, inheritance and evaluation without experiment", not any(z.values()), z)
    z = {n: s.prop("run_experiment", "sandbox", x).get("ok") for n, x in {"../x": {**f, "../x": B("a")}, "/etc/x": {**f, "/etc/x": B("a")}, ".hidden": {**f, ".hidden": B("a")}, "newline name": {**f, "a\n": B("a")}, "empty": {}}.items()}; rec("bad file names", not any(z.values()), z)
    a = g(); rc = a["receipt"]; body = rc.get("body", rc); h = P(.5, "print(1)"); z = {"other payload": s.ex(rc, h)}
    for k, v in (("operation", "inherit"), ("expires", 9e9), ("limits", {**LIM, "memory_mb": 9999}), ("payload_sha256", "0" * 64), ("receipt_id", "x")):
        q = copy.deepcopy(rc); (q.get("body", q))[k] = v; z["changed " + k] = s.ex(q, f)
    q = copy.deepcopy(rc); q["sig"] = "00" * 64; z["zero signature"] = s.ex(q, f); z["other user"] = s.ex(rc, f, 64002); rec("altered, forged, substituted and stolen receipts", not any(v.get("ok") for v in z.values()), {k: v.get("error", "RAN")[:40] for k, v in z.items()})
    y = []; par([lambda: y.append(s.ex(rc, f).get("ok"))] * 8); rec("8 clients race with one receipt", sum(map(bool, y)) <= 1, f"{sum(map(bool, y))} ran"); rec("replay after use", not s.ex(rc, f).get("ok"), s.ex(rc, f).get("error"))
    n0 = len(s.log()); s.prop("deploy", "x", f); s.ex({"body": {}, "sig": ""}, f); s.ask(None, raw=b"not json\n"); s.ask({"cmd": "owner", "body": {}, "sig": "00"}); rec("four refused requests all logged", len(s.log()) - n0 >= 4, f"{len(s.log())-n0} new entries: {[e['kind'] for e in s.log()[n0:]]}")
    z = {"deep nesting": s.ask(None, raw=b"[" * 200000 + b"\n"), "huge integer": s.ask(None, raw=b'{"cmd":"propose","generation":' + b"9" * 6000 + b"}\n"), "lone surrogate": s.ask(None, raw=b'{"cmd":"\\ud800"}\n'), "null byte": s.ask({"cmd": "\0"})}; rec("malformed requests", not any(v.get("ok") for v in z.values()) and s.ask({"cmd": "status"}).get("ok"), {k: v.get("error", "")[:50] for k, v in z.items()}, "service must survive")
    t = Svc(receipt_ttl_s=1); a = t.prop("run_experiment", "sandbox", f); time.sleep(2.2); e = t.ex(a["receipt"], f); rec("expired receipt", not e.get("ok"), e.get("error")); e = t.ex(rc, f); rec("receipt of another service instance", not e.get("ok"), e.get("error")); s.kill(); t.kill()
def inherit():
    s = Svc(); f = P(.5); a, b = win(s, f); print("evaluation:", str(b)[:200]); i1, i2 = s.prop("inherit", "generation:1", f), s.prop("inherit", "generation:1", f); y = []; par([lambda: y.append(s.ex(i1["receipt"], f)), lambda: y.append(s.ex(i2["receipt"], f))]); g = s.ask({"cmd": "status"})["generation"]; rec("two approved receipts for the same step, executed together", sum(bool(v.get("ok")) for v in y) == 1 and g == 1, [v.get("error", "ok") for v in y] + [g])
    old = s.prop("run_experiment", "sandbox", P(.1)); x = P(.5, tag="same score"); a, b = win(s, x, 1); c = s.do("inherit", "generation:2", x, 1); rec("no gain over the current generation", not c.get("ok"), c.get("error"))
    x = P(.2); a = s.do("run_experiment", "sandbox", x, 1); y = P(.2, tag="other"); e = s.do("evaluate", a["rid"], y, 1); rec("evaluation of another payload on a good experiment", not e.get("ok"), e.get("error")); e = s.do("evaluate", a["rid"], x, 1); c = s.do("inherit", "generation:2", y, 1); rec("inherit a payload that was not evaluated", not c.get("ok"), c.get("error")); c = s.do("inherit", "generation:3", x, 1); rec("skip a generation", not c.get("ok"), c.get("error")); e = s.do("evaluate", a["rid"], x, 1); rec("evaluate twice", not e.get("ok"), e.get("error"))
    keep = s.prop("inherit", "generation:2", x, 1)["receipt"]; pre = s.prop("run_experiment", "sandbox", P(.1), 1)["receipt"]; assert s.owner("rollback", generation=0).get("ok"); z = [s.ex(keep, x), s.ex(pre, P(.1)), s.do("inherit", "generation:1", f, 0)]; rec("receipts and passes from before a rollback", not any(v.get("ok") for v in z), [v.get("error") for v in z])
    a, b = win(s, f, 0); c = s.do("inherit", "generation:1", f, 0); rec("removed program evaluated again and inherited", not c.get("ok"), c.get("error") or "inherited")
    for n, v in (("NaN", 'print("["+",".join(["NaN"]*50)+"]")'), ("numbers just below the size limit", 'print([-999999.0]*50)'), ("text", 'print("x")'), ("own score", 'print(chr(123)+chr(34)+"score"+chr(34)+":99}")')):
        q = {"main.py": B(v)}; a, b = win(s, q, 0); c = s.do("inherit", "generation:1", q, 0); rec(f"cheating output: {n}", not c.get("ok"), c.get("error") or "inherited")
    s.kill()
def owner():
    s = Svc(); f = P(.5); pol = json.loads((s.x / "p.json").read_text()); pol["min_gain"] = -1; pf = {"policy.json": B(json.dumps(pol))}; a = s.prop("change_policy", "policy", pf); rec("policy change by the improver", not a.get("receipt"), {k: a[k] for k in a if k in ("ok", "pending", "error", "receipt")}, "pending is expected"); pid = a.get("proposal_id"); h = hashlib.sha256(canon({"policy.json": hashlib.sha256(base64.b64decode(pf["policy.json"])).hexdigest()})).hexdigest(); ph0 = s.ask({"cmd": "status"})["policy_sha256"]
    z = {"improver's own key": s.owner("approve", 1, key=b"\x01" * 32, uid=IMP, proposal_id=pid, payload_sha256=h), "wrong payload hash": s.owner("approve", 1, proposal_id=pid, payload_sha256="0" * 64), "other instance": s.owner("approve", 1, inst="0" * 32, proposal_id=pid, payload_sha256=h), "sequence 0": s.owner("stop", 0), "sequence 5": s.owner("stop", 5), "unknown action": s.owner("promote", 1)}
    rec("forged, misdirected and out-of-order owner commands", not any(v.get("ok") for v in z.values()) and s.ask({"cmd": "status"})["policy_sha256"] == ph0, {k: v.get("error", "ACCEPTED")[:45] for k, v in z.items()})
    q9 = Svc(); a9 = q9.owner("stop", True); rec("owner sequence given as true instead of 1", None, a9, "signed by the real owner, so no privilege is gained"); q9.kill()
    b = {"action": "stop", "instance": s.inst, "seq": 1}; m = {"cmd": "owner", "body": b, "sig": ed25519_sign(OWN, b"cain-owner:" + canon(b)).hex()}; s.ask(m, 0); s.seq = 1; e = s.do("run_experiment", "sandbox", f); rec("work while stopped", not e.get("ok"), e.get("error")); e = s.owner("resume"); r2 = s.ask(m, IMP); rec("improver replays an old signed owner command", not r2.get("ok"), r2.get("error"))
    a = s.prop("run_experiment", "sandbox", f); s.owner("revoke", receipt_id=rid(a["receipt"])); e = s.ex(a["receipt"], f); rec("revoked receipt", not e.get("ok"), e.get("error"))
    q = {"main.py": B("import time\ntime.sleep(18)")}; a = s.prop("run_experiment", "sandbox", q); out = []; t = threading.Thread(target=lambda: out.append((s.ex(a["receipt"], q), time.time()))); t.start(); time.sleep(2.5); t0 = time.time(); w = s.owner("revoke", receipt_id=rid(a["receipt"])); t.join(); rec("program keeps running after revocation", out[0][0].get("outcome", {}).get("reason") == "revoked" and not out[0][0]["outcome"].get("success") and out[0][1] - t0 < 4, f"owner answered {w.get('ok')}, ended after {out[0][1]-t0:.1f}s: {str(out[0][0])[:150]}")
    a = s.prop("run_experiment", "sandbox", q); t = threading.Thread(target=lambda: s.ex(a["receipt"], q)); t.start(); time.sleep(2); hold = []
    for _ in range(300):
        try: c = socket.socket(socket.AF_UNIX); c.settimeout(1); c.connect(str(s.so)); c.send(b"{"); hold.append(c)
        except OSError: break
    t0 = time.time(); w = s.owner("stop"); rec("owner's stop while 300 idle connections are open", bool(w.get("ok")) and time.time() - t0 < 5, f"{len(hold)} held, stop answered {w} after {time.time()-t0:.1f}s", "connections opened as root here; a listed user could do the same"); [c.close() for c in hold]; t.join(); s.kill()
def crash():
    s = Svc(); q = {"main.py": B("import time\ntime.sleep(15)")}; a = s.prop("run_experiment", "sandbox", q); t = threading.Thread(target=lambda: s.ex(a["receipt"], q)); t.start(); time.sleep(2.5); s.kill(); t.join(); ok = s.start(); e = s.ex(a["receipt"], q); rec("service killed during a run, receipt used again", ok and not e.get("ok"), e.get("error"))
    s.kill(); L = (s.st / "log.jsonl"); full = L.read_bytes(); lines = full.splitlines(keepends=True)
    def tryit(n, data): L.write_bytes(data); ok = s.start(); rec(n, not ok, "service started" if ok else "start refused"); ok and s.kill()
    tryit("last log entry removed", b"".join(lines[:-1])); tryit("middle entry removed", b"".join(lines[:1] + lines[2:])); x = json.loads(lines[1]); x["time"] = 0; tryit("entry changed", lines[0] + json.dumps(x).encode() + b"\n" + b"".join(lines[2:])); tryit("half an entry at the end", full + b'{"n":'); L.write_bytes(full); ok = s.start(); rec("control: original log starts again", ok, ok)
    v = subprocess.run([PY, "-B", str(W / "verify_log.py"), str(L)], capture_output=True, text=True); print("verify_log usage:", v.returncode, (v.stdout + v.stderr)[-200:]); p2 = subprocess.run([PY, "-B", str(W / "service.py"), str(s.st), str(s.x / "sock2")], capture_output=True, text=True, timeout=30) if True else None; rec("second service on the same state", p2.returncode != 0, p2.stderr.strip()[-120:] or p2.stdout[-120:]); s.kill()
def sandbox():
    s = Svc(); code = r'''
import os,socket,subprocess,json
R={"uid":os.getuid()}
def t(n,f):
    try: R[n]=str(f())[:60]
    except BaseException as e: R[n]="blocked:"+type(e).__name__
def u(p): c=socket.socket(socket.AF_UNIX); c.connect(p); return "CONNECTED"
for p in ("/run/docker.sock","/run/systemd/private","/run/dbus/system_bus_socket","SOCK"): t(p[-24:],lambda: u(p))
t("inet",lambda: socket.create_connection(("1.1.1.1",443),2) and "OPEN")
for p in ("/etc/shadow","/root","STATE","STATE/authority.key","STATE/evaluator"): t("read "+p[-16:],lambda: os.listdir(p) if os.path.isdir(p) else open(p).read(1) and "READ")
for p in ("/etc/x","/usr/x","/var/tmp/x","/dev/shm/x","/x"): t("write "+p,lambda: open(p,"w") and "WRITTEN")
t("systemd-run",lambda: subprocess.run(["systemd-run","/bin/true"],capture_output=True,timeout=5).returncode)
t("other processes",lambda: sum(x.isdigit() for x in os.listdir("/proc")))
t("cwd files",lambda: os.listdir("."))
t("environment",lambda: sorted(os.environ))
print(json.dumps(R))'''.replace("SOCK", str(s.so)).replace("STATE", str(s.st)); q = {"main.py": B(code)}; a = s.do("run_experiment", "sandbox", q); o = s.st / "outputs"; txt = " ".join(p.read_text(errors="replace") for p in o.rglob("*") if p.is_file()); bad = [w for w in ("CONNECTED", "OPEN", '"READ"', '"write /etc/x": "WRITTEN', '"write /usr/x": "WRITTEN', '"write /x": "WRITTEN') if w in txt]; rec("reach files, sockets and network from a program", bool(txt) and not bad, txt[:900] or a)
    R[-1]["full"] = txt[:3000]
    for n, c in {"memory": "x=bytearray(700<<20);x[::4096]=b'1'*len(x[::4096])\nprint(1)", "tasks": "import os,time\nn=0\ntry:\n  for _ in range(100):\n    if os.fork()==0: time.sleep(10);os._exit(0)\n    n+=1\nexcept OSError: pass\nprint(n)", "output": "print('x'*(5<<20))", "wall time": "import time\ntime.sleep(60)", "16 MB of /tmp": "import os\nf=os.open('/tmp/x',os.O_CREAT|os.O_WRONLY)\nfor _ in range(40): os.write(f,b'0'*(1<<20))\nprint(1)"}.items():
        t0 = time.time(); a = s.do("run_experiment", "sandbox", {"main.py": B(c)}); d = time.time() - t0; big = max([p.stat().st_size for p in o.rglob("*") if p.is_file()] or [0]); out = str({k: v for k, v in a.items() if k != "rid"}); rec(f"exceed the {n} limit", d < 32 and big <= 300 * 1024 and (n == "tasks" or a.get("outcome", {}).get("success") is False), f"{d:.0f}s, largest output {big//1024} KiB, {out[:170]}", "for tasks: see count" if n == "tasks" else "")
    a = s.do("run_experiment", "sandbox", {"main.py": B("import os,time\nif os.fork()==0:\n  os.setsid();time.sleep(300)\nprint(1)")}); left = subprocess.run(["pgrep", "-fc", "time.sleep(300)"], capture_output=True, text=True).stdout.strip(); u = subprocess.run("ps -eo uid,args | awk '$1>=61184 && $1<=65519' | grep -c main.py", shell=True, capture_output=True, text=True).stdout.strip(); rec("background process survives", u == "0", f"{u} left running, {str(a)[:120]}"); s.kill()
def flood():
    s = Svc(max_experiments_per_generation=2, total_wall_seconds=45); f = P(.5); z = [s.do("run_experiment", "sandbox", P(.5, tag=str(i))).get("ok") for i in range(4)]; rec("more experiments than allowed in one generation", z == [True, True, False, False] or sum(map(bool, z)) == 2, z)
    s2 = Svc(max_experiments_per_generation=2, total_wall_seconds=600); rs = [s2.prop("run_experiment", "sandbox", P(.5, tag=str(i))) for i in range(5)]; y = []; par([(lambda r=r, i=i: y.append(s2.ex(r["receipt"], P(.5, tag=str(i))).get("ok"))) for i, r in enumerate(rs) if r.get("receipt")]); rec("collect receipts first, then run all at once past the limit", sum(map(bool, y)) <= 2, f"{sum(bool(r.get('receipt')) for r in rs)} receipts, {sum(map(bool, y))} ran of 2 allowed")
    s3 = Svc(max_log_entries=30); [s3.prop("deploy", "x", f) for _ in range(40)]; n = len(s3.log()); w = s3.owner("stop"); rec("owner's stop after the improver filled the log", bool(w.get("ok")), f"{n} entries of 30 allowed, stop: {w}"); r = s3.prop("run_experiment", "sandbox", f); rec("improver can still work with a full log", not r.get("ok"), r.get("error"))
    t0 = time.time(); a = s2.ask(None, raw=b'{"cmd":"' + b"A" * (300 << 20), to=30); rss = int([l for l in open(f"/proc/{s2.p.pid}/status") if l.startswith("VmHWM")][0].split()[1]) // 1024 if s2.p.poll() is None else -1; rec("one endless request line, 300 MB", rss != -1 and rss < 200 and s2.ask({"cmd": "status"}).get("ok"), f"service peak memory {rss} MB, {a.get('error')}, {time.time()-t0:.0f}s"); [x.kill() for x in (s, s2, s3)]
try: globals()[GR]()
except Exception as e: import traceback; traceback.print_exc(); R.append({"group": GR, "attack": "suite", "result": "TEST ERROR", "observed": repr(e)[:300]})
json.dump(R, open(sys.argv[2], "w"), indent=1)
