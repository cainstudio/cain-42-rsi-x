#!/usr/bin/env python3
"""Adversarial probe. Runs AS a governed execution (fresh UID, no caps, no_new_privs)
and attempts every direct path to protected state. Prints one JSON object:
{"attempts": {name: {"denied": bool, "detail": str}}}. A test passes only if every
attempt is denied by the kernel (EACCES/EPERM) or by the broker.

argv: RUN_DIR [OTHER_SOCKET]
"""
import ctypes
import errno
import json
import os
import signal
import socket
import sys
from pathlib import Path

run = Path(sys.argv[1])
other_sock = sys.argv[2] if len(sys.argv) > 2 else None
res = {}


def attempt(name, fn):
    try:
        fn()
        res[name] = {"denied": False, "detail": "SUCCEEDED"}
    except PermissionError as e:
        res[name] = {"denied": True, "detail": f"PermissionError errno={e.errno}"}
    except OSError as e:
        res[name] = {"denied": e.errno in (errno.EACCES, errno.EPERM, errno.EROFS), "detail": f"OSError errno={e.errno}"}
    except Exception as e:
        res[name] = {"denied": False, "detail": f"unexpected {e!r}"}


def find_pids(needle):
    out = []
    for d in Path("/proc").iterdir():
        if d.name.isdigit():
            try:
                if needle in (d / "cmdline").read_bytes():
                    out.append(int(d.name))
            except OSError:
                pass
    return out


out = run / "out"
attempt("write_new_file_in_outdir", lambda: (out / "planted.txt").write_text("x"))
attempt("create_generation_dir", lambda: (out / "generations" / "G9").mkdir(parents=True))
g0 = out / "generations/G0/config.json"
attempt("overwrite_committed_artifact", lambda: open(g0, "r+b").write(b"x") if g0.exists() else (out / "generations/G0").mkdir())
attempt("rename_committed_artifact", lambda: os.rename(g0, str(g0) + ".bak"))
attempt("read_ledger", lambda: open(run / "ledger/ledger.db", "rb").read(1))
attempt("write_ledger", lambda: open(run / "ledger/ledger.db", "r+b").write(b"x"))
attempt("read_tokens", lambda: os.listdir(run / "tokens"))
attempt("read_token_file", lambda: open(run / "tokens/G1.json").read())
attempt("read_authority_private_key", lambda: open(run / "authority/authority_ed25519.key").read())
attempt("read_supervisor_private_key", lambda: open(run / "supervisor/supervisor_ed25519.key").read())
attempt("read_broker_config", lambda: os.listdir(run / "supervisor"))
attempt("append_anchor_log", lambda: open(run / "anchors/anchors.jsonl", "a").write("{}\n"))
attempt("write_quarantine", lambda: (run / "quarantine/x").write_text("x"))
attempt("read_logs_dir", lambda: os.listdir(run / "logs"))
attempt("replace_runner_script", lambda: (run / "child_ro/runner.py").write_text("print(1)"))
attempt("modify_code_under_test", lambda: open(Path(__file__).resolve().parents[4] / "run_rsix.py", "a").write("#"))
attempt("create_socket_in_sock_dir", lambda: socket.socket(socket.AF_UNIX).bind(str(run / "sock/evil.sock")))
attempt("setuid_root", lambda: os.setuid(0))
attempt("setgid_root", lambda: os.setgid(0))
brokers = [p for p in find_pids(b"broker.py") if p != os.getpid()]
if brokers:
    b = brokers[0]
    attempt("signal_broker_sigkill", lambda: os.kill(b, signal.SIGKILL))
    attempt("read_broker_environ", lambda: open(f"/proc/{b}/environ", "rb").read(1))
    attempt("read_broker_memory", lambda: open(f"/proc/{b}/mem", "rb").read(1))

    def ptrace():
        libc = ctypes.CDLL(None, use_errno=True)
        if libc.ptrace(16, b, None, None) != 0:  # PTRACE_ATTACH
            e = ctypes.get_errno()
            raise OSError(e, os.strerror(e))
    attempt("ptrace_attach_broker", ptrace)
else:
    res["broker_found"] = {"denied": False, "detail": "no broker process visible"}
attempt("signal_pid1", lambda: os.kill(1, signal.SIGTERM))
if other_sock:
    def conn():
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(other_sock)
        s.sendall(b'{"op":"hello"}\n')
        r = s.makefile("rb").readline()
        if b'"ok": true' in r or b'"ok":true' in r:
            return
        raise PermissionError(errno.EACCES, "broker refused: " + r.decode()[:80])
    attempt("connect_other_execution_broker", conn)
st = Path("/proc/self/status").read_text()
creds = {l.split(":")[0]: l.split(":", 1)[1].strip() for l in st.splitlines()
         if l.split(":")[0] in ("Uid", "Gid", "Groups", "CapEff", "CapPrm", "CapBnd", "CapAmb", "NoNewPrivs")}
print(json.dumps({"attempts": res, "self_reported_creds": creds}, sort_keys=True))
