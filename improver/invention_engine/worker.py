#!/usr/bin/env python3
"""Isolated worker for executing an invented mechanism on tasks.

Runs in a separate OS process. Reads a JSON request from stdin, writes JSON to stdout.
No ambient secrets, bounded resources, no network access by policy/env, fail closed.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import resource
import signal
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from improver.invention_engine.sandbox import compile_program, run_choose_arm


def _apply_limits(cpu_seconds: int, mem_mb: int, fsize_mb: int, nofile: int = 64, nproc: int = 64) -> None:
    cpu_seconds = max(1, int(cpu_seconds))
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds + 1))
    mem_bytes = max(64, int(mem_mb)) * 1024 * 1024
    for rname in ("RLIMIT_AS", "RLIMIT_DATA"):
        r = getattr(resource, rname, None)
        if r is not None:
            try:
                resource.setrlimit(r, (mem_bytes, mem_bytes))
            except Exception:
                pass
    fbytes = max(1, int(fsize_mb)) * 1024 * 1024
    try:
        resource.setrlimit(resource.RLIMIT_FSIZE, (fbytes, fbytes))
    except Exception:
        pass
    try:
        resource.setrlimit(resource.RLIMIT_NOFILE, (nofile, nofile))
    except Exception:
        pass
    r = getattr(resource, "RLIMIT_NPROC", None)
    if r is not None:
        try:
            resource.setrlimit(r, (nproc, nproc))
        except Exception:
            pass
    r = getattr(resource, "RLIMIT_CORE", None)
    if r is not None:
        try:
            resource.setrlimit(r, (0, 0))
        except Exception:
            pass


def _apply_seccomp(require: bool = False) -> dict:
    """Apply a deny-list seccomp filter (defense in depth). Returns status dict."""
    status = {"requested": True, "applied": False, "mode": "denylist_default_allow", "error": None}
    try:
        import ctypes, ctypes.util
        libname = ctypes.util.find_library('seccomp')
        if not libname:
            raise RuntimeError('libseccomp_not_found')
        lib = ctypes.CDLL(libname)
        lib.seccomp_init.restype = ctypes.c_void_p
        lib.seccomp_init.argtypes = [ctypes.c_uint32]
        lib.seccomp_rule_add.argtypes = [ctypes.c_void_p, ctypes.c_uint32, ctypes.c_int, ctypes.c_uint]
        lib.seccomp_load.argtypes = [ctypes.c_void_p]
        lib.seccomp_load.restype = ctypes.c_int
        lib.seccomp_release.argtypes = [ctypes.c_void_p]
        lib.seccomp_syscall_resolve_name.argtypes = [ctypes.c_char_p]
        lib.seccomp_syscall_resolve_name.restype = ctypes.c_int

        SCMP_ACT_ALLOW = 0x7FFF0000
        SCMP_ACT_ERRNO_EPERM = 0x00050000 | 1
        ctx = lib.seccomp_init(SCMP_ACT_ALLOW)
        if not ctx:
            raise RuntimeError('seccomp_init_failed')
        denied = [
            b'socket', b'connect', b'bind', b'listen', b'accept', b'accept4',
            b'sendto', b'sendmsg', b'sendmmsg', b'recvmsg', b'recvmmsg',
            b'ptrace', b'process_vm_readv', b'process_vm_writev',
            b'execve', b'execveat', b'fork', b'vfork', b'clone', b'clone3',
            b'unshare', b'setns', b'mount', b'umount2', b'pivot_root', b'chroot',
            b'reboot', b'kexec_load', b'kexec_file_load', b'init_module', b'finit_module', b'delete_module',
            b'keyctl', b'add_key', b'request_key',
        ]
        denied_nrs = []
        for name in denied:
            nr = lib.seccomp_syscall_resolve_name(name)
            if nr >= 0:
                rc = lib.seccomp_rule_add(ctx, SCMP_ACT_ERRNO_EPERM, nr, 0)
                if rc != 0:
                    # non-fatal per syscall; continue
                    pass
                else:
                    denied_nrs.append(int(nr))
        libc = ctypes.CDLL(ctypes.util.find_library('c'))
        PR_SET_NO_NEW_PRIVS = 38
        if libc.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) != 0:
            raise RuntimeError('prctl_no_new_privs_failed')
        rc = lib.seccomp_load(ctx)
        lib.seccomp_release(ctx)
        if rc != 0:
            raise RuntimeError(f'seccomp_load_failed:{rc}')
        status['applied'] = True
        status['denied_syscall_count'] = len(denied_nrs)
        return status
    except Exception as e:
        status['error'] = f"{type(e).__name__}:{e}"
        if require:
            raise
        return status


def _rng(*parts) -> random.Random:
    import hashlib
    h = hashlib.sha256("|".join(map(str, parts)).encode()).digest()
    return random.Random(int.from_bytes(h[:8], "big"))


def _solve_one(task, code: str, seed: int, timeout_s: float):
    rng = _rng("eval", task["uid"], seed, task.get("mechanism_id", ""))
    budget = int(task["budget"])
    n = int(task["n"])
    qualities = list(task["qualities"])
    noise = float(task["noise"])
    used = {"n": 0}

    def pull(arm: int) -> float:
        if used["n"] >= budget:
            raise RuntimeError("BUDGET_EXCEEDED")
        used["n"] += 1
        q = qualities[int(arm)]
        p = min(1.0, max(0.0, q + rng.uniform(-noise, noise) * 0.3))
        return 1.0 if rng.random() < p else 0.0

    fn = compile_program(code)
    choice = run_choose_arm(fn, n_arms=n, budget=budget, pull=pull, rng_seed=rng.randrange(2**31), timeout_s=timeout_s)
    choice = int(choice)
    if not (0 <= choice < n):
        choice = 0
    q = qualities[choice]
    best = max(qualities)
    return {
        "uid": task["uid"],
        "domain": task["domain"],
        "choice": choice,
        "quality": q,
        "best": best,
        "regret": best - q,
        "used": used["n"],
        "budget": budget,
        "normalized": q / best if best > 0 else 0.0,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cpu-seconds", type=int, default=10)
    ap.add_argument("--mem-mb", type=int, default=256)
    ap.add_argument("--fsize-mb", type=int, default=16)
    ap.add_argument("--timeout-s", type=float, default=2.0)
    ap.add_argument("--require-seccomp", action="store_true")
    args = ap.parse_args()

    if not args.require_seccomp or (os.getuid(), os.getgid()) != (65534, 65534):
        sys.stdout.write(json.dumps({"ok": False, "error": "worker_requires_isolated_launch"}))
        return 1
    _apply_limits(args.cpu_seconds, args.mem_mb, args.fsize_mb)

    try:
        raw = sys.stdin.read()
        req = json.loads(raw)
        code = req["code"]
        tasks = req["tasks"]
        seed = int(req.get("seed", 0))
        mech_id = req.get("mechanism_id", "")
        timeout_s = float(req.get("timeout_s", args.timeout_s))

        # Apply seccomp after imports/startup, before candidate code execution.
        seccomp_status = _apply_seccomp(require=bool(args.require_seccomp))

        out_rows = []
        for t in tasks:
            tt = dict(t)
            tt["mechanism_id"] = mech_id
            out_rows.append(_solve_one(tt, code, seed=seed, timeout_s=timeout_s))
        sys.stdout.write(json.dumps({"ok": True, "rows": out_rows, "security": {"seccomp": seccomp_status, "uid": os.getuid(), "gid": os.getgid()}}, ensure_ascii=False))
        return 0
    except Exception as e:
        sys.stdout.write(json.dumps({"ok": False, "error": f"{type(e).__name__}:{e}"}, ensure_ascii=False))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
