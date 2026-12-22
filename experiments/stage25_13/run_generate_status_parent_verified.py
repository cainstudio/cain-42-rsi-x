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
    args=ap.parse_args()
    execution_id = args.execution_id or f"exec-parent-{int(time.time())}"
    target_path = Path(args.target)
    if not target_path.is_absolute(): target_path = (Path.cwd()/target_path)
    before = sha256_path(target_path)
    cmd=[sys.executable,'experiments/stage25_13/run_generate_status_governed.py',
         '--receipt',args.receipt,'--ledger-db',args.ledger_db,'--key',args.key,'--payload',args.payload,
         '--operation',args.operation,'--target',args.target,'--actor',args.actor,'--generation',args.generation,
         '--execution-id',execution_id]
    env=os.environ.copy(); env['PYTHONPATH']='.'
    r=launch(cmd,cwd=os.getcwd(),env=env,wall_seconds=args.wall,cpu_seconds=args.cpu)
    # independent parent verification
    after = sha256_path(target_path)
    ex = get_execution(args.ledger_db, execution_id)
    child_report = None
    for line in (r.get('stdout_tail','') or '').splitlines():
        line=line.strip()
        if line.startswith('{'):
            try: child_report=json.loads(line)
            except Exception: pass
    verified = (r['returncode']==0 and not r['limit_violation'] and after is not None and child_report is not None and child_report.get('ok') is True and child_report.get('execution_id')==execution_id)
    if verified:
        # parent records COMPLETED only after independent checks
        try:
            transition_execution(args.ledger_db, execution_id=execution_id, to_state='COMPLETED', exit_code=0,
                                 evidence_hash=after, detail=json.dumps({'parent_verified':True,'before':before,'after':after,'child_reported_after':child_report.get('after')}))
        except Exception as e:
            print(json.dumps({'ok':False,'error':'parent_completion_record_failed','detail':str(e),'child_report':child_report}))
            raise SystemExit(1)
    else:
        # do not mark completed; record failure if execution exists and is in STARTED
        if ex and ex.get('state')=='STARTED':
            try:
                transition_execution(args.ledger_db, execution_id=execution_id, to_state='FAILED', exit_code=r.get('returncode'),
                                     detail=json.dumps({'parent_verified':False,'before':before,'after':after,'rc':r.get('returncode')}))
            except Exception:
                pass
    final=get_execution(args.ledger_db, execution_id)
    print(json.dumps({'ok':verified,'execution_id':execution_id,'parent_verified':verified,'child_rc':r.get('returncode'),'before':before,'after':after,'final_state':(final or {}).get('state'),'child_report':child_report}))
    raise SystemExit(0 if verified else 1)
if __name__=='__main__':
    main()
