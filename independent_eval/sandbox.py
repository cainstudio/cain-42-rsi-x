"""Runs one candidate on one task in a fresh process with its own uid and namespaces.

The candidate receives n, budget, a seed and a pipe. No label, task identity or file path is ever sent.
This is an in-kernel uid/namespace boundary, not a VM: a kernel exploit or root defeats it.
"""
from __future__ import annotations

import ctypes
import os
import resource
import signal
import socket
import sys
from typing import List

CLONE = 0x00020000 | 0x40000000 | 0x08000000 | 0x20000000 | 0x04000000  # NS: mount, net, ipc, pid, uts
MS_NOSUID_NODEV_NOEXEC, MS_REC_PRIVATE = 2 | 4 | 8, 16384 | (1 << 18)

WORKER = r'''
import json, math, random, socket, sys, types
s = socket.socket(fileno=3); f = s.makefile("rb")
def send(o): s.sendall(json.dumps(o).encode() + b"\n")
init = json.loads(f.readline())
n, budget = init["n"], init["budget"]
class Oracle:
    used = 0
    def pull(self, arm):
        if self.used >= budget: raise RuntimeError("BUDGET_EXCEEDED")
        send({"pull": arm}); r = json.loads(f.readline())
        if "obs" not in r: raise RuntimeError(r.get("error", "refused"))
        self.used += 1
        return r["obs"]
oracle, rng, c = Oracle(), random.Random(init["rng"]), init["candidate"]
if c["kind"] == "program":
    ns = {"math": math}
    exec(compile(c["spec"], "<candidate>", "exec"), ns)
    choice = ns["choose_arm"](n_arms=n, budget=budget, pull=oracle.pull, rng=rng)
else:
    m = types.ModuleType("evaluator"); sys.modules["evaluator"] = m
    exec(compile(init["solver"], "<solver>", "exec"), m.__dict__)
    choice = m._run_param_mechanism(c["spec"], types.SimpleNamespace(n=n, budget=budget), oracle, rng)
send({"choice": choice})
'''


def _check(ret: int) -> None:
    if ret != 0:
        raise OSError(ctypes.get_errno(), "sandbox setup failed")


def spawn(uid: int, state_root: str, inherited: List[int]) -> tuple:
    """Fork a sandboxed worker. Returns (pid, parent_socket). Requires root."""
    ours, theirs = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
    pid = os.fork()
    if pid:
        theirs.close()
        return pid, ours
    try:  # child: any failure exits before candidate code runs
        os.setsid()
        libc = ctypes.CDLL(None, use_errno=True)
        _check(libc.unshare(CLONE))
        _check(libc.mount(b"none", b"/", None, MS_REC_PRIVATE, None))
        exe = os.path.realpath(sys.executable)
        hide = [state_root, "/tmp", "/var/tmp", "/dev/shm", "/run"]
        hide += [d for d in ("/root", "/home") if not exe.startswith(d + "/")]
        for d in hide:
            if os.path.isdir(d):  # empty, root-owned, not writable by the candidate
                _check(libc.mount(b"tmpfs", d.encode(), b"tmpfs", MS_NOSUID_NODEV_NOEXEC, b"size=4k,mode=0755"))
        inner = os.fork()
        if inner:
            theirs.close()
            ours.close()
            _, st = os.waitpid(inner, 0)
            os._exit(os.waitstatus_to_exitcode(st) & 0xFF)
        _check(libc.mount(b"proc", b"/proc", b"proc", MS_NOSUID_NODEV_NOEXEC, None))
        fd = theirs.fileno()
        null = os.open("/dev/null", os.O_RDWR)
        sockfd = os.dup2(fd, 200)
        for i in (0, 1, 2):
            os.dup2(null, i)
        os.dup2(sockfd, 3)
        os.closerange(4, 1024)
        os.chdir("/")
        for lim, val in ((resource.RLIMIT_CORE, 0), (resource.RLIMIT_CPU, 10), (resource.RLIMIT_FSIZE, 0),
                         (resource.RLIMIT_AS, 512 << 20), (resource.RLIMIT_NOFILE, 32)):
            resource.setrlimit(lim, (val, val))
        os.setgroups([])
        os.setresgid(uid, uid, uid)
        os.setresuid(uid, uid, uid)
        resource.setrlimit(resource.RLIMIT_NPROC, (16, 16))
        _check(libc.prctl(38, 1, 0, 0, 0))               # PR_SET_NO_NEW_PRIVS
        _check(libc.prctl(1, signal.SIGKILL, 0, 0, 0))   # PR_SET_PDEATHSIG
        os.execve(sys.executable, [sys.executable, "-I", "-S", "-B", "-c", WORKER], {"PATH": "/usr/bin:/bin"})
    finally:
        os._exit(99)
