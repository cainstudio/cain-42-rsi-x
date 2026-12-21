"""Stage 10.13 bounded child supervision and FIFO barrier.

Root cause being fixed (Stage 10.12b/c): the parent did `open(fifo, 'r')`, which
blocks in the kernel until some process opens the FIFO for writing. The child died
at import time (SyntaxError in run_rsix.py), so no writer ever came and the parent
waited forever. Its stdout/stderr were PIPEs it never read, so the traceback was
invisible. Nothing watched the child.

Here:
  * the parent opens the FIFO O_RDONLY|O_NONBLOCK *before* spawning (never blocks);
  * it polls the FIFO and the child's liveness every tick, with a hard deadline;
  * child output goes to files on disk, never to undrained pipes;
  * the child runs in its own session and the whole process group is killed on any
    failure or timeout;
  * the child side opens the FIFO O_WRONLY|O_NONBLOCK with a bounded retry and, once
    it has signalled, waits a bounded time for the kill, then exits non-zero.
"""
from __future__ import annotations

import errno
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

TICK = 0.02


class HarnessFailure(Exception):
    def __init__(self, code, **detail):
        super().__init__(code)
        self.code = code
        self.detail = detail


def tail(path, n=2000):
    try:
        b = Path(path).read_bytes()
        return b[-n:].decode(errors="replace")
    except FileNotFoundError:
        return ""


# ------------------------------------------------------------------ child side
def child_barrier(name, info):
    fifo = os.environ.get("RSIX_BARRIER_FIFO")
    max_wait = float(os.environ.get("RSIX_BARRIER_MAX_WAIT_S", "30"))
    if not fifo:
        print(json.dumps({"ok": False, "error": "barrier_fifo_not_configured", "barrier": name}), file=sys.stderr, flush=True)
        raise SystemExit(4)
    deadline = time.monotonic() + max_wait
    while True:
        try:
            fd = os.open(fifo, os.O_WRONLY | os.O_NONBLOCK)
            break
        except OSError as e:
            if e.errno == errno.ENXIO and time.monotonic() < deadline:  # no reader yet
                time.sleep(TICK)
                continue
            print(json.dumps({"ok": False, "error": "barrier_no_reader", "barrier": name, "errno": e.errno}),
                  file=sys.stderr, flush=True)
            raise SystemExit(4)
    try:
        os.write(fd, (json.dumps({"barrier": name, **info}, sort_keys=True) + "\n").encode())
    finally:
        os.close(fd)
    print(f" barrier {name}: signalled, waiting <= {max_wait:.0f}s for supervisor", flush=True)
    release = Path(fifo + ".release")
    while time.monotonic() < deadline:
        if release.exists():
            return
        time.sleep(TICK)
    print(json.dumps({"ok": False, "error": "barrier_release_timeout", "barrier": name}), file=sys.stderr, flush=True)
    raise SystemExit(4)


# ----------------------------------------------------------------- parent side
class BoundedChild:
    def __init__(self, argv, *, env, cwd, log_dir, name, max_lifetime_s):
        self.name = name
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(parents=True, exist_ok=True)
        self.stdout_path = self.log_dir / f"{name}.stdout.log"
        self.stderr_path = self.log_dir / f"{name}.stderr.log"
        self.max_lifetime_s = max_lifetime_s
        self._out = open(self.stdout_path, "wb")
        self._err = open(self.stderr_path, "wb")
        self.t0 = time.monotonic()
        self.started_utc = time.time()
        self.proc = subprocess.Popen(argv, env=env, cwd=cwd, stdin=subprocess.DEVNULL, stdout=self._out,
                                     stderr=self._err, start_new_session=True)
        self.pid = self.proc.pid
        try:
            s = Path(f"/proc/{self.pid}/stat").read_text()
            self.proc_starttime = int(s[s.rindex(")") + 2:].split()[19])
        except (FileNotFoundError, ValueError):
            self.proc_starttime = None
        self.killed_by_harness = None

    def elapsed(self):
        return time.monotonic() - self.t0

    def poll(self):
        return self.proc.poll()

    def kill_group(self, sig=signal.SIGKILL, reason=""):
        if self.proc.poll() is None:
            try:
                os.killpg(self.pid, sig)
                self.killed_by_harness = {"signal": int(sig), "reason": reason, "at_elapsed_s": round(self.elapsed(), 3)}
            except ProcessLookupError:
                pass

    def wait(self, timeout_s=None):
        """Bounded wait. On timeout (or lifetime exceeded) the group is SIGKILLed."""
        limit = self.max_lifetime_s - self.elapsed()
        if timeout_s is not None:
            limit = min(limit, timeout_s)
        try:
            rc = self.proc.wait(timeout=max(0.0, limit))
        except subprocess.TimeoutExpired:
            self.kill_group(reason="max_lifetime_exceeded")
            rc = self.reap()
            raise HarnessFailure("child_lifetime_exceeded", child=self.name, rc=rc, lifetime_s=self.max_lifetime_s,
                                 stderr_tail=tail(self.stderr_path))
        self.close()
        return rc

    def reap(self, timeout_s=10):
        """After kill_group: collect the exit status (bounded), close logs."""
        try:
            rc = self.proc.wait(timeout=timeout_s)
        except subprocess.TimeoutExpired:
            rc = None
        self.close()
        return rc

    def close(self):
        for f in (self._out, self._err):
            if not f.closed:
                f.close()

    def record(self):
        return {"name": self.name, "pid": self.pid, "proc_starttime": self.proc_starttime, "rc": self.proc.returncode,
                "started_utc": self.started_utc, "elapsed_s": round(self.elapsed(), 3), "killed_by_harness": self.killed_by_harness,
                "stdout_log": self.stdout_path.name, "stderr_log": self.stderr_path.name}


def open_barrier_reader(fifo_path):
    p = Path(fifo_path)
    if p.exists():
        p.unlink()
    os.mkfifo(p)
    return os.open(str(p), os.O_RDONLY | os.O_NONBLOCK)  # returns immediately, no writer needed


def wait_for_barrier(child: BoundedChild, fifo_fd, max_wait_s):
    """Return the parsed barrier message, or raise HarnessFailure. Never blocks
    for longer than one TICK at a time; never waits past max_wait_s."""
    deadline = time.monotonic() + max_wait_s
    buf = b""
    while True:
        try:
            chunk = os.read(fifo_fd, 4096)
        except BlockingIOError:
            chunk = b""
        buf += chunk
        if b"\n" in buf:
            line = buf.split(b"\n", 1)[0]
            try:
                return json.loads(line)
            except ValueError:
                child.kill_group(reason="malformed_barrier_message")
                child.reap()
                raise HarnessFailure("malformed_barrier_message", raw=line[:200].decode(errors="replace"))
        rc = child.poll()
        if rc is not None:
            child.close()
            raise HarnessFailure("child_exited_before_barrier", child=child.name, rc=rc,
                                 elapsed_s=round(child.elapsed(), 3), stderr_tail=tail(child.stderr_path))
        if time.monotonic() > deadline:
            child.kill_group(reason="barrier_wait_timeout")
            rc = child.reap()
            raise HarnessFailure("barrier_wait_timeout", child=child.name, waited_s=max_wait_s, rc=rc,
                                 stderr_tail=tail(child.stderr_path))
        if child.elapsed() > child.max_lifetime_s:
            child.kill_group(reason="max_lifetime_exceeded")
            rc = child.reap()
            raise HarnessFailure("child_lifetime_exceeded", child=child.name, rc=rc)
        time.sleep(TICK)
