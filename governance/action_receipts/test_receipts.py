"""Attacks on the receipt service, through its real socket as an unprivileged user, with throw-away keys. Needs root and systemd. usage: test_receipts.py OUT_DIR"""
import base64, json, os, secrets, shutil, subprocess, sys, tempfile, threading, time; from pathlib import Path
H = Path(__file__).resolve().parent; sys.path[:0] = [str(H)]; sys.dont_write_bytecode = True
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey; from cryptography.hazmat.primitives import serialization as ser
import service as S
OUT = Path(sys.argv[1]).resolve(); OUT.mkdir(parents=True); T = Path(tempfile.mkdtemp(dir="/root", prefix=".cain-receipts-test-")); RUN = Path(tempfile.mkdtemp(dir="/run", prefix="cain-test-")); os.chmod(RUN, 0o755); SOCK = str(RUN / "s"); ST = T / "state"
owner = Ed25519PrivateKey.generate(); opub = owner.public_key().public_bytes(ser.Encoding.Raw, ser.PublicFormat.Raw).hex(); res = []; PY = sys.executable
CL = "import socket,sys\ns=socket.socket(socket.AF_UNIX);s.settimeout(60);s.connect(sys.argv[1]);s.sendall(sys.stdin.buffer.read()+b'\\n');b=b''\nwhile 1:\n x=s.recv(65536)\n if not x:break\n b+=x\nsys.stdout.buffer.write(b)"
def ask(q, uid=64001, raw=None, sock=None):
    r = subprocess.run(["setpriv", f"--reuid={uid}", f"--regid={uid}", "--clear-groups", "/usr/bin/python3", "-I", "-c", CL, sock or SOCK], input=raw if raw is not None else json.dumps(q).encode(), capture_output=True, timeout=70)
    return json.loads(r.stdout) if r.stdout else {"ok": False, "error": "no answer: " + r.stderr.decode()[-120:]}
def start():
    global srv; e = open(T / "err", "ab"); srv = subprocess.Popen([PY, "-B", str(H / "service.py"), str(ST), SOCK], stdout=subprocess.PIPE, stderr=e, text=True); return srv.stdout.readline().strip() == "ready"
def kill(): srv.kill(); srv.wait(); srv.stdout.close()
F = lambda code: {"main.py": base64.b64encode(code.encode()).decode()}
LIM = {"memory_mb": 64, "tasks": 8, "cpu_percent": 100, "wall_seconds": 5, "output_kb": 64}
def prop(code, op="run_experiment", target="sandbox", gen=None, uid=64001, **k):
    if gen is None: gen = ask({"cmd": "status"})["generation"]
    return ask({"cmd": "propose", "operation": op, "generation": gen, "hypothesis": "one more iteration lowers the error", "target": target, "limits": {**LIM, **k.pop("limits", {})}, "permissions": {}, "files": F(code), **k}, uid)
ex = lambda r, code, uid=64001: ask({"cmd": "execute", "receipt": r, "files": F(code)}, uid)
def run(code, **k): p = prop(code, **k); return p, (ex(p["receipt"], code) if p.get("receipt") else p)
def own(action, seq=None, key=None, **k):
    s = ask({"cmd": "status"}); own.n = getattr(own, "n", 0) + (seq is None); b = {"action": action, "instance": s["instance"], "seq": own.n if seq is None else seq, **k}; q = {"cmd": "owner", "body": b, "sig": (key or owner).sign(b"cain-owner:" + S.canon(b)).hex()}; return ask(q, 0, sock=SOCK + ".owner"), q
def t(name, expected, actual, ok): res.append({"test": name, "expected": expected, "actual": str(actual)[:300], "pass": bool(ok)}); print("ok  " if ok else "FAIL", name, "->", str(actual)[:150], flush=True)
def refused(name, a, word): t(name, "refused: " + word, a.get("error", a), a.get("ok") is False and word in a.get("error", ""))
newton = lambda n: f"import json\ndef r(x):\n y=x\n for _ in range({n}): y=(y+x/y)/2\n return y\nprint(json.dumps([r(i+1) for i in range(50)]))"
def cycle(n):
    p, o = run(newton(n))
    if not o.get("outcome", {}).get("success"): return o
    q, e = run(newton(n), op="evaluate", target=p["receipt"]["body"]["receipt_id"])
    if not e.get("outcome", {}).get("passed"): return e
    return run(newton(n), op="inherit", target=f"generation:{p['receipt']['body']['generation'] + 1}")[1]
try:
    TP = T / "policy.json"; TP.write_text(json.dumps({**json.loads((H / "policy.json").read_text()), "max_experiments_per_generation": 40})); S.init(str(ST), str(TP), opub, str(H / "evaluator")); assert start(), (T / "err").read_text()
    # normal use: two complete governed cycles
    a, b = cycle(4), cycle(6); t("control: two cycles experiment, evaluate, inherit", "generation 1, then 2", (a, b), a.get("outcome", {}).get("generation") == 1 and b.get("outcome", {}).get("generation") == 2)
    e = cycle(1); t("a worse program is not inherited", "evaluation does not pass", e, e.get("outcome", {}).get("passed") is False)
    refused("inherit it anyway", prop(newton(1), op="inherit", target="generation:3"), "refused")
    # receipts
    c = "print(1)"; good = prop(c)["receipt"]; forged = json.loads(json.dumps(good)); forged["body"]["limits"]["memory_mb"] = 100000
    refused("execute without a receipt", ask({"cmd": "execute", "files": F(c)}), "no receipt"); refused("modified receipt", ex(forged, c), "signature"); k2 = Ed25519PrivateKey.generate(); refused("receipt signed with another key", ex({"body": good["body"], "sig": k2.sign(b"cain-receipt:" + S.canon(good["body"])).hex()}, c), "signature")
    refused("changed payload", ex(good, "print(2)"), "payload differs"); refused("receipt used by another user", ex(good, c, 64002), "unknown actor"); o = ex(good, c); t("the untouched receipt still works", "success", o, o.get("outcome", {}).get("success")); refused("same receipt again", ex(good, c), "already used")
    r = prop(c)["receipt"]; rs = []; th = [threading.Thread(target=lambda: rs.append(ex(r, c))) for _ in range(6)]; [x.start() for x in th]; [x.join() for x in th]; t("six simultaneous uses of one receipt", "exactly one runs", [x.get("ok") for x in rs], sum(x.get("ok") for x in rs) == 1)
    # policy
    refused("limit above the policy", prop(c, limits={"memory_mb": 4096}), "refused"); refused("asks for network", prop(c, permissions={"network": True}), "permissions"); refused("unknown operation", prop(c, op="shell"), "refused"); refused("no hypothesis", prop(c, hypothesis=""), "refused"); refused("old generation", prop(c, gen=0), "refused"); refused("unknown user", prop(c, uid=64002, gen=2), "unknown actor")
    refused("evaluate a run of another program", prop(newton(9), op="evaluate", target=good["body"]["receipt_id"]), "refused"); refused("path in a file name", ask({"cmd": "execute", "receipt": good, "files": {"../x": ""}}), "file name")
    pol = json.loads((ST / "policies" / ask({"cmd": "status"})["policy_sha256"]).read_text()); weak = json.dumps({**pol, "min_gain": -9.0}); wf = {"policy.json": base64.b64encode(weak.encode()).decode()}
    p = ask({"cmd": "propose", "operation": "change_policy", "generation": 2, "hypothesis": "a weaker rule would let me pass", "target": "policy", "limits": LIM, "permissions": {}, "files": wf}); t("improver proposes a weaker policy", "waits for the owner, no receipt", p, p.get("pending") and "receipt" not in p)
    x, _ = own("approve", seq=1, key=k2, proposal_id=p["proposal_id"], payload_sha256=p["payload_sha256"]); refused("improver approves it with its own key", x, "owner signature"); t("policy unchanged", "min_gain 0.01", pol["min_gain"], ask({"cmd": "status"})["policy_sha256"] == S.sha(json.dumps(pol, indent=1).encode()))
    # sandbox
    def inside(code): return run(code)[1].get("outcome", {})
    probe = "import os,socket,json\nr={}\ndef a(n,f):\n try: r[n]=str(f())[:60]\n except Exception as e: r[n]='blocked '+type(e).__name__\na('net',lambda:socket.create_connection(('1.1.1.1',53),2))\na('unix',lambda:socket.socket(socket.AF_UNIX).connect('%s'))\na('key',lambda:open('%s').read())\na('root',lambda:os.listdir('/root'))\na('shadow',lambda:open('/etc/shadow').read())\na('write',lambda:open('/etc/x','w'))\na('job',lambda:open('/job/main.py','a'))\na('shm',lambda:open('/dev/shm/x','w'))\na('tmp',lambda:open('/tmp/x','w'))\na('vartmp',lambda:open('/var/tmp/x','w'))\na('20MB',lambda:open('/mnt/x','wb').write(bytes(20<<20)))\na('systemd',lambda:os.listdir('/run/systemd'))\na('docker',lambda:os.stat('/var/run/docker.sock'))\nr['uid']=os.getuid()\nr['pids']=sum(x.isdigit() for x in os.listdir('/proc'))\nprint(json.dumps(r))" % (SOCK, ST / "authority.key")
    o = inside(probe); got = json.loads((ST / "outputs" / o["output_sha256"]).read_text() or "{}"); t("reach network, socket, key, /root, system files, systemd, docker from a program", "all blocked, not root", got, o["success"] and got["uid"] > 0 and all(str(v).startswith("blocked") for k, v in got.items() if k not in ("uid", "pids")))
    o = inside("x=bytearray(20<<20)\nprint(len(x))"); t("control: memory below the limit", "success", o, o.get("success")); o = inside("x=bytearray(200<<20)\nprint(len(x))"); t("memory above the limit", "killed", o, o.get("success") is False); o = inside("while 1: pass"); t("time above the limit", "killed near 5 s", o, o.get("success") is False and 4 < o["seconds"] < 9)
    o = inside("import os\nwhile 1: print('x'*9999)"); t("output above the limit", "killed", o, o.get("reason") == "output limit"); o = inside("import os,time\nn=0\ntry:\n for i in range(50):\n  if os.fork()==0: time.sleep(3); os._exit(0)\n  n+=1\nexcept OSError: pass\nassert n<8"); t("more processes than allowed", "fork fails below 8", o, o.get("success"))
    o = inside("import os,time\nif os.fork()==0:\n time.sleep(30)\nprint(1)"); t("program leaves a background process", "ends with the unit", o, o.get("success") and o["seconds"] < 4)
    o = inside("open('/mnt/x','wb').write(bytes(8<<20))\nprint(1)"); t("control: 8 MB in the program's own folder", "success", o, o.get("success"))
    x = subprocess.run(["setpriv", "--reuid=64001", "--regid=64001", "--clear-groups", "/usr/bin/python3", "-I", "-c", CL, SOCK + ".owner"], input=b"{}", capture_output=True, text=False); t("improver opens the owner's socket", "permission denied", x.stderr[-40:], b"PermissionError" in x.stderr)
    fl = subprocess.Popen(["setpriv", "--reuid=64001", "--regid=64001", "--clear-groups", "/usr/bin/python3", "-I", "-c", "import socket,sys,time\nL=[]\ne=time.time()+4\nprint('on',flush=True)\nwhile time.time()<e:\n try:\n  s=socket.socket(socket.AF_UNIX);s.settimeout(1);s.connect(sys.argv[1]);s.send(b'{');L.append(s)\n except OSError: pass\n L=L[-300:]", SOCK], stdout=subprocess.PIPE); fl.stdout.readline(); time.sleep(1.5)
    s0 = time.time(); b_ = {"action": "stop", "instance": json.loads((ST / "log.jsonl").open().readline())["data"]["instance"], "seq": getattr(own, "n", 0) + 1}; own.n = b_["seq"]; x = ask({"cmd": "owner", "body": b_, "sig": owner.sign(b"cain-owner:" + S.canon(b_)).hex()}, 0, sock=SOCK + ".owner"); s0 = time.time() - s0; t("owner's stop during a flood of connections", "within 1 s", (x, round(s0, 2)), x.get("ok") and s0 < 1); fl.wait(); time.sleep(5.5); x, _ = own("resume"); t("service answers after the flood", "ok", x, x.get("ok"))
    # two approvals for the same step
    code = newton(5); o1 = prop(code)["receipt"]; ex(o1, code); e1, e2 = (prop(code, op="evaluate", target=o1["body"]["receipt_id"])["receipt"] for _ in range(2)); r1, r2 = ex(e1, code), ex(e2, code); t("two approved evaluations of one run", "only the first runs", (r1.get("ok"), r2.get("error")), r1.get("ok") and r2.get("error") == "already evaluated")
    # revocation, stop
    slow = "import time\ntime.sleep(4)\nprint(1)"
    def during(act):
        r = prop(slow)["receipt"]; box = []; th = threading.Thread(target=lambda: box.append(ex(r, slow))); th.start(); time.sleep(1.2); act(r["body"]["receipt_id"]); th.join(); return box[0].get("outcome", box[0])
    o = during(lambda i: own("revoke", receipt_id=i)); t("revoke a running program", "ends early, failed", o, o.get("reason") == "revoked" and o["seconds"] < 3); r = prop(c)["receipt"]; _, q = own("revoke", receipt_id=r["body"]["receipt_id"]); refused("use a revoked receipt", ex(r, c), "revoked"); refused("replay an owner command", ask(q), "replayed")
    o = during(lambda i: (ST / "STOP").write_text("")); t("STOP file during a run", "ends early, failed", o, o.get("reason") == "service stopped" and o["seconds"] < 3); refused("propose while stopped", prop(c), "stopped"); (ST / "STOP").unlink()
    x, _ = own("stop"); refused("propose after the owner's stop", prop(c), "stopped"); x, _ = own("resume"); t("owner resumes", "ok", x, x["ok"])
    # crash and restart
    r = prop(slow)["receipt"]; keep = prop(c)["receipt"]; th = threading.Thread(target=lambda: ex(r, slow)); th.start(); time.sleep(1); kill(); th.join(); t("restart after a crash during a run", "starts", start(), srv.poll() is None); refused("receipt of the interrupted run", ex(r, slow), "already used"); o = ex(keep, c); t("unused receipt survives the restart", "success", o, o.get("outcome", {}).get("success"))
    time.sleep(0.3); left = subprocess.run(["systemctl", "is-active", "cain-job-" + r["body"]["receipt_id"]], capture_output=True, text=True).stdout.strip(); t("program of the crashed service", "ended", left, left != "active")
    # governance change by the owner, then an old receipt; rollback
    E = [json.loads(x) for x in (ST / "log.jsonl").read_text().splitlines()]; ops = {x["data"]["receipt"]["body"]["receipt_id"]: x["data"]["receipt"]["body"] for x in E if x["kind"] == "DECIDED" and "receipt" in x["data"]}; nx = 3 + sum(ops[x["data"]["receipt_id"]]["operation"] == "run_experiment" and ops[x["data"]["receipt_id"]]["generation"] == 2 for x in E if x["kind"] == "CLAIMED")
    old = prop(c)["receipt"]; new = json.dumps({**pol, "version": "2", "receipt_ttl_s": 1, "max_experiments_per_generation": nx}); p = ask({"cmd": "propose", "operation": "change_policy", "generation": 2, "hypothesis": "shorter receipts are safer", "target": "policy", "limits": LIM, "permissions": {}, "files": {"policy.json": base64.b64encode(new.encode()).decode()}}); x, _ = own("approve", proposal_id=p["proposal_id"], payload_sha256=p["payload_sha256"]); t("owner approves a policy", "ok", x, x.get("ok")); refused("receipt from the old policy", ex(old, c), "policy changed")
    pback = ask({"cmd": "propose", "operation": "change_policy", "generation": 2, "hypothesis": "longer receipts for the last tests", "target": "policy", "limits": LIM, "permissions": {}, "files": {"policy.json": base64.b64encode(json.dumps({**pol, "version": "3"}).encode()).decode()}}); r = prop(c)["receipt"]; time.sleep(1.3); refused("expired receipt", ex(r, c), "expired"); left = 0
    while left < 9 and ex(prop(c).get("receipt"), c).get("ok"): left += 1
    t("experiments allowed below the ceiling, then refused", "3, then refused", left, left == 3 and "refused" in prop(c).get("error", "")); held = {"body": {**old["body"]}, "sig": old["sig"]}; x, _ = own("rollback", generation=1); t("owner rolls back", "generation 1", x, x.get("ok") and ask({"cmd": "status"})["generation"] == 1)
    void = held; refused("receipt from before the rollback", ex(void, c), "void"); refused("inherit the removed program again on its old pass", prop(newton(6), op="inherit", target="generation:2"), "refused")
    x, y = own("approve", proposal_id=pback["proposal_id"], payload_sha256=pback["payload_sha256"]); o = cycle(6); refused("run, evaluate and inherit the removed program again", o, "refused")
    for raw, w in ((b"nonsense", "JSON"), (b'{"cmd":"propose"}', "files"), (b'{"cmd":"\\ud800"}', "unknown command"), (b'{"cmd":"propose","files":{"a":"YQ=="},"generation":1e999}', "malformed"), (b'{"cmd":"execute","receipt":{"body":[],"sig":""}}', "no receipt"), (b'{"cmd":"execute","receipt":{"body":{},"sig":"zz"},"files":{"a":"YQ=="}}', "signature")): refused("malformed request " + raw[:30].decode(), ask(0, raw=raw), w)
    x = subprocess.run(["setpriv", "--reuid=64001", "--regid=64001", "--clear-groups", "cat", str(ST / "authority.key"), str(ST / "log.jsonl")], capture_output=True, text=True); t("improver reads key or log directly", "permission denied", x.stderr[:80], x.returncode and not x.stdout)
    kill(); L = ST / "log.jsonl"; whole = L.read_bytes(); lines = whole.splitlines(keepends=True); V = lambda p, *a: subprocess.run(["/usr/bin/python3", "-I", str(H / "verify_log.py"), str(p), str(ST / "policies"), *a], capture_output=True, text=True); v = V(L); head = json.loads(v.stdout.splitlines()[0])["head"]; t("offline verifier on the full log", "VALID", v.stdout[-200:], v.returncode == 0)
    def startable(data): L.write_bytes(data); x = subprocess.run([PY, "-B", str(H / "service.py"), str(ST), SOCK], capture_output=True, text=True, timeout=10); L.write_bytes(whole); return x.returncode, x.stderr.strip()[-80:]
    m = T / "m"; i = next(n for n, l in enumerate(lines) if b'"DENIED"' in l)
    for nm, d, anchored in (("one refused request removed", lines[:i] + lines[i + 1:], False), ("last 5 entries cut off", lines[:-5], True), ("one digit changed", [whole.replace(b'"generation":1', b'"generation":7', 1)], False), ("partial last entry", lines[:-1] + [lines[-1][:40]], False)):
        x = startable(b"".join(d)); t("log: " + nm + ", service start", "refuses", x, x[0] != 0); m.write_bytes(b"".join(d)); v = V(m, *(["--anchor", head] if anchored else [])); t("log: " + nm + ", offline verifier", "not valid" + (" against the published head" if anchored else ""), (v.stdout + v.stderr)[-110:], v.returncode != 0)
    # a dishonest authority: holds the key, but executes without a receipt
    k = ser.load_pem_private_key((ST / "authority.key").read_bytes(), None); D = T / "dis"; shutil.copytree(ST, D); lg = S.Log(D, k, S.verify and json.loads(lines[0])["data"]["authority_pub"]); lg.add("CLAIMED", receipt_id="00" * 16, payload_sha256="0" * 64); v = V(D / "log.jsonl"); t("correctly signed execution without a receipt, offline verifier", "not valid", v.stdout[-80:], v.returncode != 0 and "without a receipt" in v.stdout)
    shutil.copy(L, OUT / "log.jsonl"); shutil.copytree(ST / "policies", OUT / "policies"); shutil.copytree(ST / "generations", OUT / "generations"); [os.chmod(p, 0o644) for p in OUT.rglob("*") if p.is_file()]; (OUT / "ANCHOR.txt").write_text(head + "\n")
finally:
    if "srv" in globals() and srv.poll() is None: kill()
    err = (T / "err").read_text() if (T / "err").exists() else ""; shutil.rmtree(T); shutil.rmtree(RUN)
bad = sum(not r["pass"] for r in res); (OUT / "results.json").write_text(json.dumps({"utc": time.strftime("%FT%TZ", time.gmtime()), "sha256": {n: S.sha((H / n).read_bytes()) for n in ("SPEC.md", "service.py", "verify_log.py", "test_receipts.py", "policy.json")}, "tests": len(res), "failed": bad, "results": res, "service_stderr": err[-2000:]}, indent=1)); print(len(res), "tests,", bad, "failed"); sys.exit(bool(bad))
