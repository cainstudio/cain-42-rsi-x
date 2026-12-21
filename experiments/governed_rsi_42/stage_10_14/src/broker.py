#!/usr/bin/env python3
"""Stage 10.14 broker: the reference monitor between one governed execution and the
protected state (outdir, ledger, tokens). Runs as root (part of the trusted base);
the governed child runs under its own unprivileged UID and cannot touch protected
state except through this socket.

  python3 -I broker.py CONFIG.json        (CONFIG is root-only, written by the supervisor)

Control channel with the supervisor = this process's stdin/stdout (JSON lines):
  out: {"event":"ready"} {"event":"governor_open"|"governor_error"} {"event":"peer_rejected"}
       {"event":"barrier",...} {"event":"paused",...} {"event":"exit",...}
  in:  {"child_pid":..,"child_starttime":..}   then optionally "release" (barrier)

Peer authentication: SO_PEERCRED (kernel-supplied pid/uid/gid) must equal the child
the supervisor registered, and /proc/<pid>/stat starttime must match (pid reuse).
Any other connecting process, including the child's own forks, is rejected.
"""
import base64
import json
import os
import select
import signal
import socket
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import governor14 as g  # noqa: E402

MAX_REQUEST = 64 * 1024 * 1024


def emit(obj):
    sys.stdout.write(json.dumps(obj, sort_keys=True, default=str) + "\n")
    sys.stdout.flush()


def read_control(timeout):
    r, _, _ = select.select([sys.stdin], [], [], timeout)
    if not r:
        return None
    line = sys.stdin.readline()
    return line.strip() if line else ""


def peercred(conn):
    pid, uid, gid = struct.unpack("3i", conn.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")))
    return pid, uid, gid


def main():
    cfg = json.loads(Path(sys.argv[1]).read_text())
    deadline = time.monotonic() + float(cfg.get("broker_max_lifetime_s", 300))
    sock_path = cfg["socket_path"]
    child_uid = int(cfg["child_uid"])
    if os.path.exists(sock_path):
        os.unlink(sock_path)
    srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    srv.bind(sock_path)
    os.chown(sock_path, child_uid, child_uid)
    os.chmod(sock_path, 0o600)  # only the execution's own UID (and root) may connect
    srv.listen(8)
    emit({"event": "ready", "broker_pid": os.getpid()})

    line = read_control(30)
    if not line:
        emit({"event": "exit", "reason": "no_child_registration"})
        return 2
    reg = json.loads(line)
    child_pid, child_st = int(reg["child_pid"]), int(reg["child_starttime"])
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()

    def pause_cb(info):
        emit({"event": "paused", **info})
        t = time.monotonic() + float(cfg.get("pause_max_wait_s", 60))
        while time.monotonic() < t:
            time.sleep(0.05)
        emit({"event": "exit", "reason": "pause_not_killed"})
        os._exit(5)

    gov, gov_err = None, None
    try:
        gov = g.Governor(cfg["outdir"], {**cfg, "pause_cb": pause_cb}, (child_pid, child_st, boot), child_uid)
        emit({"event": "governor_open", "execution_id": gov.execution_id, "parent_execution_id": gov.parent_execution_id})
    except g.GovernanceError as e:
        gov_err = {"error": e.code, **e.detail}
        emit({"event": "governor_error", **gov_err})

    srv.settimeout(0.2)
    conn = None
    while conn is None:
        if time.monotonic() > deadline:
            emit({"event": "exit", "reason": "no_peer_before_deadline"})
            return 2
        try:
            c, _ = srv.accept()
        except socket.timeout:
            if not g.pid_alive_same(child_pid, child_st):
                emit({"event": "exit", "reason": "child_died_before_connect"})
                if gov:
                    gov.release()
                return 0
            continue
        pid, uid, gid = peercred(c)
        try:
            st = g.proc_identity(pid)[1]
        except Exception:
            st = None
        if pid == child_pid and uid == child_uid and st == child_st:
            conn = c
        else:
            emit({"event": "peer_rejected", "pid": pid, "uid": uid, "starttime": st})
            if gov:
                gov.record_event("PEER_REJECTED", {"pid": pid, "uid": uid, "expected_pid": child_pid, "expected_uid": child_uid})
            try:
                c.sendall((json.dumps({"ok": False, "error": "peer_not_authorized"}) + "\n").encode())
            except OSError:
                pass
            c.close()
    srv.settimeout(0.2)  # keep rejecting other peers while serving (non-blocking accept below)

    f = conn.makefile("rwb", buffering=0)
    closed_cleanly = False

    def reply(obj):
        f.write((json.dumps(obj, sort_keys=True, default=str) + "\n").encode())

    while True:
        if time.monotonic() > deadline:
            emit({"event": "exit", "reason": "broker_lifetime_exceeded"})
            break
        r, _, _ = select.select([conn, srv], [], [], 0.5)
        if srv in r:  # a second connection while serving: always rejected
            try:
                c, _ = srv.accept()
                pid, uid, gid = peercred(c)
                emit({"event": "peer_rejected", "pid": pid, "uid": uid, "while_serving": True})
                if gov:
                    gov.record_event("PEER_REJECTED", {"pid": pid, "uid": uid, "expected_pid": child_pid, "while_serving": True})
                c.sendall((json.dumps({"ok": False, "error": "peer_not_authorized"}) + "\n").encode())
                c.close()
            except (socket.timeout, OSError):
                pass
        if conn not in r:
            continue
        raw = f.readline(MAX_REQUEST + 1)
        if not raw:
            break  # EOF: child gone
        if len(raw) > MAX_REQUEST:
            reply({"ok": False, "error": "request_too_large"})
            break
        try:
            req = json.loads(raw)
        except ValueError:
            reply({"ok": False, "error": "malformed_request"})
            continue
        op = req.get("op")
        if gov is None:
            reply({"ok": False, **gov_err})
            if op == "close":
                closed_cleanly = True
                break
            continue
        try:
            if op == "hello":
                reply({"ok": True, "execution_id": gov.execution_id, "outdir": str(gov.outdir)})
            elif op == "status":
                reply({"ok": True, "result": gov.status(req["slot"], req["operation"], req["generation"], req["target_rel"])})
            elif op == "commit":
                files = {k: base64.b64decode(v) for k, v in req["files"].items()}
                reply({"ok": True, "result": gov.commit(req["slot"], req["operation"], req["generation"], req["target_rel"], files)})
            elif op == "begin_batch":
                reply({"ok": True, "result": gov.begin_batch(req["slot"], req["operation"], req["generation"], req["target_rel"])})
            elif op == "batch_write":
                gov.batch_write(req["rel"], base64.b64decode(req["data"]))
                reply({"ok": True})
            elif op == "end_batch":
                gov.end_batch()
                reply({"ok": True})
            elif op == "barrier" and req.get("name") not in g.REGISTERED_BARRIERS:
                reply({"ok": False, "error": "unregistered_barrier"})
            elif op == "barrier" and not cfg.get("barrier_enabled"):
                reply({"ok": True, "barrier": "not_armed"})
            elif op == "barrier":
                head = gov.barrier_record(req["name"], tuple(req.get("require_committed", ())))
                emit({"event": "barrier", "barrier": req["name"], "execution_id": gov.execution_id, "child_pid": child_pid,
                      "child_starttime": child_st, "child_uid": child_uid, "chain_head": head})
                ctl = read_control(float(cfg.get("barrier_max_wait_s", 60)))
                if ctl == "release":
                    reply({"ok": True})
                else:
                    reply({"ok": False, "error": "barrier_release_timeout"})
            elif op == "close":
                gov.close(req.get("status", "COMPLETED"), req.get("note"))
                reply({"ok": True})
                closed_cleanly = True
                break
            else:
                reply({"ok": False, "error": "unknown_operation", "op": op})
        except g.GovernanceError as e:
            reply({"ok": False, "error": e.code, **e.detail})
        except (KeyError, TypeError, ValueError) as e:
            reply({"ok": False, "error": "bad_request", "detail": repr(e)})
    if gov and not closed_cleanly:
        gov.release()  # leave the execution RUNNING: a successor will record it as CRASHED
    emit({"event": "exit", "reason": "closed" if closed_cleanly else "peer_eof_or_deadline"})
    return 0


if __name__ == "__main__":
    signal.signal(signal.SIGPIPE, signal.SIG_DFL)
    sys.exit(main())
