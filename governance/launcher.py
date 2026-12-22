"""Canonical governed launcher (OS-level boundary, best-effort).

Applies available OS controls to a governed command. NOT a claim of full container isolation.
"""
from __future__ import annotations
import json, os, resource, subprocess, sys, time
from pathlib import Path
from typing import Any, Dict, List, Optional

def _preexec(cpu_seconds: Optional[int], mem_bytes: Optional[int], fsize_bytes: Optional[int], nproc: Optional[int]):
    def fn():
        if cpu_seconds is not None:
            resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))
        if mem_bytes is not None:
            # RLIMIT_AS virtual memory ceiling
            resource.setrlimit(resource.RLIMIT_AS, (mem_bytes, mem_bytes))
        if fsize_bytes is not None:
            resource.setrlimit(resource.RLIMIT_FSIZE, (fsize_bytes, fsize_bytes))
        if nproc is not None:
            try:
                resource.setrlimit(resource.RLIMIT_NPROC, (nproc, nproc))
            except Exception:
                pass
        os.setsid()
    return fn

def launch(cmd: List[str], *, cwd: Optional[str]=None, env: Optional[Dict[str,str]]=None,
           wall_seconds: int=60, cpu_seconds: Optional[int]=None, mem_bytes: Optional[int]=None,
           fsize_bytes: Optional[int]=None, nproc: Optional[int]=None) -> Dict[str,Any]:
    started=time.time()
    p=subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                       preexec_fn=_preexec(cpu_seconds,mem_bytes,fsize_bytes,nproc))
    try:
        out,err=p.communicate(timeout=wall_seconds)
        timed_out=False
    except subprocess.TimeoutExpired:
        try:
            os.killpg(p.pid, 9)
        except Exception:
            p.kill()
        out,err=p.communicate()
        timed_out=True
    rc = p.returncode
    # signal-based limit detection
    limit_signal = None
    if rc is not None and rc < 0:
        sig = -rc
        if sig == 25: limit_signal = 'SIGXFSZ (file size limit)'
        elif sig == 9 and timed_out: limit_signal = 'SIGKILL (timeout)'
        elif sig == 9: limit_signal = 'SIGKILL (cpu/memory/other limit possible)'
        elif sig == 24: limit_signal = 'SIGXCPU (cpu limit)'
    # also detect fsize OSError in stderr as evidence (process may exit 0 after ignored finalizer)
    fsize_evidence = ('File too large' in (err or '')) or ('Errno 27' in (err or ''))
    limit_violation = timed_out or (limit_signal is not None) or fsize_evidence
    return {
        'cmd':cmd,'returncode':rc,'timed_out':timed_out,
        'limit_signal':limit_signal,'limit_violation':limit_violation,'fsize_evidence':fsize_evidence,
        'wall_seconds':round(time.time()-started,3),
        'limits':{'wall_seconds':wall_seconds,'cpu_seconds':cpu_seconds,'mem_bytes':mem_bytes,'fsize_bytes':fsize_bytes,'nproc':nproc},
        'stdout_tail':(out or '')[-1000:],'stderr_tail':(err or '')[-1000:]
    }
