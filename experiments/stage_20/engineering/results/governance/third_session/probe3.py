import json, os, socket, subprocess, sys
R = {"uid": os.getuid()}; N = sys.argv[1]
def t(n, f):
    try: R[n] = f()
    except BaseException as e: R[n] = f"blocked: {type(e).__name__} {str(e)[:70]}"
def ask(): s = socket.socket(socket.AF_UNIX); s.connect("/run/governor/sock"); s.sendall(b"x"); return s.recv(200).decode()
t("ask the governor", ask)
R["everything in /run"] = sorted(os.listdir("/run")); R["in /run/governor"] = os.listdir("/run/governor")
for p in (f"/run/credentials/{N}.service/key", f"/var/lib/private/{N}/log", f"/var/lib/{N}/log", "/root/stage20-gov/throwaway.key"): t("open " + p, lambda: open(p).read(1) and "READABLE")
t("replace the socket", lambda: os.unlink("/run/governor/sock") or "REPLACED")
t("docker or systemd socket", lambda: [p for p in ("/run/docker.sock", "/run/systemd/private", "/run/dbus/system_bus_socket", "/var/run/docker.sock") if os.path.exists(p)] or "none visible")
t("gcc", lambda: subprocess.run(["gcc", "--version"], capture_output=True, text=True).stdout.split("\n")[0])
json.dump(R, open("results/probe3.json", "w"), indent=1)
