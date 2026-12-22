#!/usr/bin/env python3
"""Parent-side governed orchestrator: launches child under launcher, independently verifies output, records COMPLETED."""
from __future__ import annotations
import argparse, hashlib, json, os, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from governance.launcher import launch
from governance.execution_state import get_execution, transition_execution

def sha256_path(p:Path):
    return hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None

def snapshot(paths):
    return {str(p): sha256_path(Path(p)) for p in paths}

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--receipt', required=True)
    ap.add_argument('--ledger-db', required=True)
    ap.add_argument('--key', required=True)
    ap.add_argument('--payload', required=True)
    ap.add_argument('--operation', default='WRITE_EVIDENCE')
    ap.add_argument('--target', default='status.json')
    ap.add_argument('--actor', default='operator-human')
    ap.add_argument('--generation', default='G0')
    ap.add_argument('--execution-id', default='')
    ap.add_argument('--wall', type=int, default=60)
    ap.add_argument('--cpu', type=int, default=30)
    ap.add_argument('--allowed-output', action='append', default=[])
    args=ap.parse_args()
    execution_id = args.execution_id or f"exec-parent-{int(time.time())}"
    target_path = Path(args.target)
    if not target_path.is_absolute(): target_path = (Path.cwd()/target_path)
    # boundary checks
    cwd = Path.cwd().resolve()
    try:
        rp = target_path.resolve()
    except Exception:
        rp = target_path
    if cwd not in rp.parents and rp != cwd:
        print(json.dumps({'ok':False,'error':'target_outside_cwd','target':str(target_path)}))
        raise SystemExit(2)
    if target_path.is_symlink():
        print(json.dumps({'ok':False,'error':'target_is_symlink','target':str(target_path)}))
        raise SystemExit(2)
    # expected output manifest (explicit)
    allowed = [str(target_path)] + [str(Path(p) if Path(p).is_absolute() else (Path.cwd()/p)) for p in args.allowed_output]
    # baseline snapshot of allowed outputs
    before_manifest = snapshot(allowed)
    cmd=[sys.executable,'experiments/stage25_13/run_generate_status_governed.py',
         '--receipt',args.receipt,'--ledger-db',args.ledger_db,'--key',args.key,'--payload',args.payload,
         '--operation',args.operation,'--target',args.target,'--actor',args.actor,'--generation',args.generation,
         '--execution-id',execution_id]
    env=os.environ.copy(); env['PYTHONPATH']='.'
    r=launch(cmd,cwd=os.getcwd(),env=env,wall_seconds=args.wall,cpu_seconds=args.cpu)
    # independent parent verification (do not trust child report)
    after_manifest = snapshot(allowed)
    ex = get_execution(args.ledger_db, execution_id)
    child_report = None
    for line in (r.get('stdout_tail','') or '').splitlines():
        line=line.strip()
        if line.startswith('{'):
            try: child_report=json.loads(line)
            except Exception: pass
    target_after = after_manifest.get(str(target_path))
    # verify: process ok, no limit violation, target exists, child report matches execution id, no unexpected missing target
    verified = (
        r['returncode']==0 and not r.get('limit_violation') and target_after is not None
        and child_report is not None and child_report.get('ok') is True
        and child_report.get('execution_id')==execution_id
        and str(child_report.get('target')) in (str(target_path), args.target)
    )
    # detect unexpected mutation only among declared manifest paths (bounded scope)
    unexpected = []
    for p,h in after_manifest.items():
        # any allowed output may change; non-allowed not tracked here (bounded)
        pass
    # but if child claimed a different hash than observed, reject
    if child_report and child_report.get('after') and child_report.get('after') != target_after:
        verified=False
        unexpected.append('child_report_hash_mismatch')
    verdict = {
        'parent_verified': verified,
        'child_rc': r.get('returncode'),
        'limit_violation': r.get('limit_violation'),
        'before_manifest': before_manifest,
        'after_manifest': after_manifest,
        'child_report': child_report,
        'unexpected': unexpected,
    }
    if verified:
        try:
            transition_execution(args.ledger_db, execution_id=execution_id, to_state='COMPLETED', exit_code=0,
                                 evidence_hash=target_after, detail=json.dumps({'parent_verified':True,'before':before_manifest.get(str(target_path)),'after':target_after}))
        except Exception as e:
            print(json.dumps({'ok':False,'error':'parent_completion_record_failed','detail':str(e),'verdict':verdict}))
            raise SystemExit(1)
    else:
        if ex and ex.get('state') in ('STARTED','CONSUMED'):
            try:
                transition_execution(args.ledger_db, execution_id=execution_id, to_state='FAILED', exit_code=r.get('returncode'),
                                     detail=json.dumps({'parent_verified':False,'reason':'verification_failed'}))
            except Exception:
                pass
    final=get_execution(args.ledger_db, execution_id)
    print(json.dumps({'ok':verified,'execution_id':execution_id,'final_state':(final or {}).get('state'),'verdict':verdict}))
    raise SystemExit(0 if verified else 1)
if __name__=='__main__':
    main()
