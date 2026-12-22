#!/usr/bin/env python3
"""CLI: launch a governed command under OS resource limits.
Usage: PYTHONPATH=. python3 -m governance.governed_run --wall 60 --cpu 30 -- <cmd...>
Authorization is still required inside the command (fail-closed).
"""
from __future__ import annotations
import argparse, json, os, sys
from .launcher import launch

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--wall', type=int, default=60)
    ap.add_argument('--cpu', type=int, default=None)
    ap.add_argument('--mem-bytes', type=int, default=None)
    ap.add_argument('--fsize-bytes', type=int, default=None)
    ap.add_argument('--nproc', type=int, default=None)
    ap.add_argument('--cwd', default=os.getcwd())
    ap.add_argument('cmd', nargs=argparse.REMAINDER)
    args=ap.parse_args()
    cmd=args.cmd
    if cmd and cmd[0]=='--': cmd=cmd[1:]
    if not cmd:
        print(json.dumps({'ok':False,'error':'no_command'})); raise SystemExit(2)
    r=launch(cmd,cwd=args.cwd,env=os.environ.copy(),wall_seconds=args.wall,cpu_seconds=args.cpu,mem_bytes=args.mem_bytes,fsize_bytes=args.fsize_bytes,nproc=args.nproc)
    print(json.dumps({'ok':r['returncode']==0 and not r['limit_violation'],'result':r}, sort_keys=True))
    raise SystemExit(r['returncode'] if r['returncode'] is not None else 1)

if __name__=='__main__':
    main()
