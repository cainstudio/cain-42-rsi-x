#!/usr/bin/env python3
"""Cross-process authorization probe. The registered child forks; the fork (same UID,
different PID) tries to use the broker before and while the parent is connected.
Prints JSON. Pass = both fork attempts refused, parent accepted."""
import json, os, socket, sys, time
path = os.environ["RSIX_BROKER_SOCKET"]
def try_hello():
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.connect(path)
    s.sendall(b'{"op":"hello"}\n'); r = s.makefile("rb").readline().decode().strip()
    return s, r
res = {}
r, w = os.pipe()
pid = os.fork()
if pid == 0:  # fork: attempt 1 before the parent connects
    _, a1 = try_hello()
    os.write(w, (json.dumps({"fork_before_parent": a1}) + "\n").encode())
    time.sleep(1.0)  # parent is now connected and being served
    _, a2 = try_hello()
    os.write(w, (json.dumps({"fork_while_parent_served": a2}) + "\n").encode())
    os._exit(0)
time.sleep(0.5)
s, ra = try_hello()
res["parent"] = ra
os.waitpid(pid, 0)
for line in os.read(r, 65536).decode().splitlines():
    res.update(json.loads(line))
s.sendall(b'{"op":"close","status":"PROBE_DONE"}\n'); s.makefile("rb").readline()
print(json.dumps(res, sort_keys=True))
