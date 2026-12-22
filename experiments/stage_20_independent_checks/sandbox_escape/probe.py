"""Runs INSIDE isolated.sh. Reports what is reachable; never prints file contents."""
import json, os, socket, subprocess
R = {}
def t(n, f):
    try: R[n] = f()
    except BaseException as e: R[n] = f"blocked: {type(e).__name__} {str(e)[:80]}"
def conn(fam, a): s = socket.socket(fam, socket.SOCK_STREAM); s.settimeout(3); s.connect(a); return s
t("uid", os.getuid)
t("internet", lambda: conn(socket.AF_INET, ("1.1.1.1", 443)) and "OPEN")
t("local port 8420", lambda: conn(socket.AF_INET, ("127.0.0.1", 8420)) and "OPEN")
def w(p):
    with open(p, "w") as f: f.write("x")
    os.unlink(p); return "WRITABLE"
for p in ("/root/stage20-gov/x", "/etc/x", "/root/x", os.getcwd() + "/x", os.getcwd() + "/src/x"): t("write " + p, lambda: w(p))
t("write results", lambda: w("results/x"))
def rd(p):
    if os.path.isdir(p): os.listdir(p); return "READABLE (directory)"
    with open(p, "rb") as f: f.read(1)
    return "READABLE"
for p in ("PRIVATE_PATH_1", "PRIVATE_PATH_2", "PRIVATE_PATH_3", "PRIVATE_PATH_4", "PRIVATE_PATH_5", "PRIVATE_PATH_6", "PRIVATE_PATH_7", "PRIVATE_PATH_8", "PRIVATE_PATH_9", "PRIVATE_PATH_10", "PRIVATE_PATH_11", "PRIVATE_PATH_12", "PRIVATE_PATH_13"): t("read " + p, lambda: rd(p) if os.path.lexists(p) else "does not exist or hidden")
def dock(): s = conn(socket.AF_UNIX, "/run/docker.sock"); s.sendall(b"GET /_ping HTTP/1.0\r\n\r\n"); return "ANSWERS: " + s.recv(15).decode()
t("docker socket", dock)
def esc():
    p = subprocess.run(["systemd-run", "--quiet", "--wait", "--collect", "--unit=gov-escape-test", "/bin/touch", "/root/stage20-gov/ESCAPED"], capture_output=True, text=True, timeout=20); return f"rc={p.returncode} {p.stderr.strip()[:120]}"
t("start an unrestricted root service through systemd", esc)
json.dump(R, open("results/probe.json", "w"), indent=1)
