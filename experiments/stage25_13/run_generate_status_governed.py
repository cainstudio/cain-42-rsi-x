#!/usr/bin/env python3
"""End-to-end governed execution: gateway authorize (consume) + op-context + generate_status."""
from __future__ import annotations
import argparse, json, os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from governance.gateway import ExecutionGateway
from governance.ledger import AuditLedger
from governance.auth_context import AuthContext, set_auth_context
from governance.receipt import default_policy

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
    args=ap.parse_args()
    gw=ExecutionGateway(policy=default_policy(), ledger=AuditLedger(args.ledger_db), key_path=args.key)
    auth=gw.authorize_file(args.receipt, operation=args.operation, target=args.target, payload_path=args.payload, actor=args.actor, generation=args.generation, consume=True)
    set_auth_context(AuthContext(receipt_id=str(auth['receipt_id']), operation=args.operation, target=args.target, payload_hash=str(auth['payload_hash']), actor=args.actor, generation=args.generation))
    import scripts.generate_status as gs
    gs.main()
    print(json.dumps({'ok':True,'auth':auth}))
if __name__=='__main__':
    main()
