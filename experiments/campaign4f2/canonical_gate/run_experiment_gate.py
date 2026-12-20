#!/usr/bin/env python3
"""Runner gate demo: refuses to execute confirmatory work without valid authorization."""
from __future__ import annotations
import argparse, json, hashlib
from pathlib import Path
from authorization_gate import authorize

def sha256_file(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--mode', choices=['development','confirmatory'], required=True)
    ap.add_argument('--experiment-id', required=True)
    ap.add_argument('--prereg', required=True)
    ap.add_argument('--config', required=True)
    ap.add_argument('--requested-budget', type=float, required=True)
    ap.add_argument('--auth-record')
    ap.add_argument('--now', type=float)
    args=ap.parse_args()
    prereg_sha=sha256_file(args.prereg)
    config_sha=sha256_file(args.config)
    if args.mode=='development':
        print(json.dumps({'ok':True,'mode':'development','executed':False,'note':'dev mode allowed; no confirmatory claims'}))
        return 0
    # confirmatory: hard gate
    if not args.auth_record:
        print(json.dumps({'ok':False,'error':'confirmatory_requires_auth_record'}))
        return 2
    rec=json.loads(Path(args.auth_record).read_text())
    res=authorize(rec, experiment_id=args.experiment_id, prereg_sha256=prereg_sha, config_sha256=config_sha,
                  requested_budget=args.requested_budget, now=args.now)
    if not res['ok']:
        print(json.dumps({'ok':False,'error':'AUTHORIZATION_DENIED','details':res}))
        return 3
    # would execute here
    print(json.dumps({'ok':True,'mode':'confirmatory','authorized':True,'auth_id':res['auth_id'],'executed':False,'note':'gate passed; execution not performed in this audit'}))
    return 0

if __name__=='__main__':
    raise SystemExit(main())
