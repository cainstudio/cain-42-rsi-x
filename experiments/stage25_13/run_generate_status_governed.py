#!/usr/bin/env python3
"""End-to-end governed execution: gateway authorize (consume) + durable execution-state + op-context + generate_status."""
from __future__ import annotations
import argparse, hashlib, json, os, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from governance.gateway import ExecutionGateway
from governance.ledger import AuditLedger
from governance.auth_context import AuthContext, set_auth_context
from governance.receipt import default_policy
from governance.execution_state import create_execution, transition_execution, get_execution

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
    args=ap.parse_args()
    gw=ExecutionGateway(policy=default_policy(), ledger=AuditLedger(args.ledger_db), key_path=args.key)
    auth=gw.authorize_file(args.receipt, operation=args.operation, target=args.target, payload_path=args.payload, actor=args.actor, generation=args.generation, consume=True)
    execution_id = args.execution_id or f"exec-{auth['receipt_id']}-{int(time.time())}"
    create_execution(args.ledger_db, execution_id=execution_id, receipt_id=str(auth['receipt_id']), operation=args.operation,
                     target=args.target, payload_hash=str(auth['payload_hash']), actor=args.actor, generation_identity=args.generation, state='CONSUMED')
    set_auth_context(AuthContext(receipt_id=str(auth['receipt_id']), operation=args.operation, target=args.target, payload_hash=str(auth['payload_hash']), actor=args.actor, generation=args.generation))
    target_path = Path(args.target)
    if not target_path.is_absolute():
        target_path = (Path.cwd() / target_path)
    before = sha256_path(target_path)
    transition_execution(args.ledger_db, execution_id=execution_id, to_state='STARTED', detail='child_process_started')
    try:
        import scripts.generate_status as gs
        gs.main()
        after = sha256_path(target_path)
        if after is None:
            raise RuntimeError('protected_output_missing_after_execution')
        # basic verified effect: output exists (and for this op, content may or may not change; existence is required)
        transition_execution(args.ledger_db, execution_id=execution_id, to_state='COMPLETED', exit_code=0,
                             evidence_hash=after, detail=json.dumps({'before':before,'after':after}))
        print(json.dumps({'ok':True,'auth':auth,'execution_id':execution_id,'execution_state':get_execution(args.ledger_db,execution_id)}))
    except Exception as e:
        try:
            transition_execution(args.ledger_db, execution_id=execution_id, to_state='FAILED', exit_code=1,
                                 detail=f'{type(e).__name__}:{str(e)[:200]}')
        except Exception:
            pass
        raise
if __name__=='__main__':
    main()
