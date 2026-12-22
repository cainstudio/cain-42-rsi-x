"""Relays between sandboxed candidates and the custodian. Sees observations; never sees labels."""
from __future__ import annotations

import hashlib
import json
import socket
import sys
import time
from pathlib import Path
from typing import Any, Dict

from .common import Client, Ctx, Denied, digest, harden, load_json, write_once

RUN_SECONDS = 8.0
MAX_LINE = 4096


class Launcher:
    """Client for the root spawner on fd 3: it can only start a fixed worker or kill one it started."""

    def __init__(self) -> None:
        self.s = socket.socket(fileno=3)

    def spawn(self) -> socket.socket:
        self.s.sendall(b"S")
        _, fds, _, _ = socket.recv_fds(self.s, 16, 1)
        if len(fds) != 1:
            raise RuntimeError("sandbox spawn failed")
        return socket.socket(fileno=fds[0])

    def reap(self) -> int:
        self.s.sendall(b"R")
        return int(self.s.recv(16))


def recv_line(conn: socket.socket, buf: bytearray, deadline: float) -> bytes:
    while b"\n" not in buf:
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError
        conn.settimeout(left)
        chunk = conn.recv(4096)
        if not chunk:
            raise EOFError
        buf += chunk
        if len(buf) > MAX_LINE:
            raise ValueError("oversized candidate message")
    line, _, rest = bytes(buf).partition(b"\n")
    buf[:] = rest
    return line


def run_one(cust: Client, launcher: Launcher, sid: str, cand: Dict[str, Any], tid: str, seed: int,
            solver: str) -> Dict[str, Any]:
    key = {"session": sid, "blind": cand["blind"], "tid": tid, "seed": seed}
    info = cust.call("task_info", **key)
    conn, buf, deadline = launcher.spawn(), bytearray(), time.monotonic() + RUN_SECONDS
    status, choice, detail = "CRASH", None, None
    try:
        rng = int.from_bytes(hashlib.sha256(f"candidate|{tid}|{seed}".encode()).digest()[:8], "big")
        conn.sendall(json.dumps({"n": info["n"], "budget": info["budget"], "rng": rng, "solver": solver,
                                 "candidate": {"kind": cand["kind"], "spec": cand["spec"]}}).encode() + b"\n")
        while True:
            msg = json.loads(recv_line(conn, buf, deadline))
            if isinstance(msg, dict) and set(msg) == {"pull"}:
                try:
                    reply = cust.call("pull", arm=msg["pull"], **key)
                except Denied as d:
                    if d.reason not in ("invalid_arm", "budget_exceeded"):
                        raise RuntimeError(f"custodian refused: {d.reason}")
                    reply = {"error": d.reason}
                conn.sendall(json.dumps(reply).encode() + b"\n")
            elif isinstance(msg, dict) and set(msg) == {"choice"}:
                status, choice = "OK", msg["choice"]
                break
            else:
                status, detail = "INVALID_OUTPUT", "unexpected message"
                break
    except TimeoutError:
        status = "TIMEOUT"
    except (EOFError, BrokenPipeError, ConnectionResetError):
        status = "CRASH"
    except (ValueError, RecursionError) as exc:
        status, detail = "INVALID_OUTPUT", type(exc).__name__
    finally:
        conn.close()
        rc = launcher.reap()
    final = cust.call("commit_output", status=status, choice=choice, **key)
    return {**key, "status": final["status"], "rc": rc, "detail": detail}


def main(state: str, split: str, registry_name: str, grant_file: str, seeds: str) -> None:
    harden()
    ctx = Ctx(state, "executor")
    reg_rec = load_json(ctx.exchange("registrar") / f"registry_{registry_name}.json", ctx.uids["registrar"])
    cust = Client(ctx.sock("custodian"))
    launcher = Launcher()
    try:
        opened = cust.call("open_session", split=split, seeds=json.loads(seeds), registry=reg_rec,
                           grant=load_json(Path(grant_file), 0))
    except Denied as d:
        print(json.dumps({"ok": False, "error": d.reason, "details": d.details}))
        raise SystemExit(2)
    sid = opened["session"]
    print(json.dumps({"session": sid}), flush=True)
    solver = (ctx.code / "solver/evaluator.py").read_text()
    runs = []
    for tid in opened["tasks"]:
        for cand in reg_rec["body"]["candidates"]:
            for seed in opened["seeds"]:
                runs.append(run_one(cust, launcher, sid, cand, tid, seed, solver))
    closed = cust.call("close_session", session=sid)
    write_once(ctx.exchange() / f"runs_{sid}.json",
               ctx.sign("runs", {"session": sid, "registry_sha256": digest(reg_rec["body"]), "runs": runs}))
    print(json.dumps({"ok": True, "session": sid, **closed}))


if __name__ == "__main__":
    main(*sys.argv[1:])
