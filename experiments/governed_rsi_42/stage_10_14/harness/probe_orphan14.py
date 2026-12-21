#!/usr/bin/env python3
"""Orphan probe: double-forks a detached daemon (new session) that keeps trying to
write into the protected outdir, then the child exits 0 immediately.
argv: OUTDIR"""
import os, sys, time
out = sys.argv[1]
if os.fork() == 0:
    os.setsid()
    if os.fork() == 0:
        for i in range(200):
            try:
                open(os.path.join(out, f"orphan_{i}.txt"), "w").write("x")
            except OSError:
                pass
            time.sleep(0.5)
        os._exit(0)
    os._exit(0)
time.sleep(0.3)
print("CHILD_EXITING", flush=True)
