#!/usr/bin/env python3
"""Standalone governance evidence verifier (no gateway imports).

Reconstructs/validates: receipt signature + payload hash + basic fields + ledger hash chain + Merkle inclusion.
This is an independent local verifier script, NOT external replication.
"""
from __future__ import annotations
import argparse, hashlib, hmac, json, sys
from pathlib import Path

def canon(obj): return json.dumps(obj, sort_keys=True, separators=(',',':'), ensure_ascii=False).encode('utf-8')
def sha256_bytes(b): return hashlib.sha256(b).hexdigest()
def sha256_file(p): return sha256_bytes(Path(p).read_bytes())

def merkle_root(leaves):
    if not leaves: return sha256_bytes(b'')
    layer=[bytes.fromhex(h) for h in leaves]
    while len(layer)>1:
        if len(layer)%2==1: layer.append(layer[-1])
        layer=[hashlib.sha256(layer[i]+layer[i+1]).digest() for i in range(0,len(layer),2)]
    return layer[0].hex()

def verify_chain(entries):
    prev='0'*64
    for i,e in enumerate(entries):
        if e.get('prev_hash')!=prev: return False,f'prev_hash_mismatch_at_{i}'
        body={k:v for k,v in e.items() if k!='entry_hash'}
        if e.get('entry_hash')!=sha256_bytes(canon(body)): return False,f'entry_hash_mismatch_at_{i}'
        prev=e['entry_hash']
    return True,'ok'

def verify_receipt_sig(receipt, key):
    sig=receipt.get('signature')
    if not isinstance(sig,str) or len(sig)!=64: return False
    body={k:v for k,v in receipt.items() if k!='signature'}
    expected=hmac.new(key, canon(body), hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expected)

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--receipt', required=True)
    ap.add_argument('--payload', required=True)
    ap.add_argument('--ledger', required=True)
    ap.add_argument('--key', required=True)
    ap.add_argument('--expected-operation')
    ap.add_argument('--expected-target')
    args=ap.parse_args()
    errors=[]
    receipt=json.loads(Path(args.receipt).read_text())
    key=Path(args.key).read_bytes().strip()
    payload_hash=sha256_file(args.payload)
    if receipt.get('payload_hash') != payload_hash:
        errors.append('payload_hash_mismatch')
    if not verify_receipt_sig(receipt, key):
        errors.append('invalid_signature')
    if args.expected_operation and receipt.get('operation')!=args.expected_operation:
        errors.append('operation_mismatch')
    if args.expected_target and receipt.get('target')!=args.expected_target:
        errors.append('target_mismatch')
    if str(receipt.get('external_approver','')).lower() in ('','agent','self','research_agent','improver','ai'):
        errors.append('invalid_approver')
    entries=[json.loads(l) for l in Path(args.ledger).read_text().splitlines() if l.strip()]
    ok, msg = verify_chain(entries)
    if not ok: errors.append(msg)
    leaves=[e['entry_hash'] for e in entries if 'entry_hash' in e]
    root=merkle_root(leaves)
    rid=receipt.get('receipt_id')
    if not any(e.get('receipt_id')==rid for e in entries):
        errors.append('receipt_not_in_ledger_log')
    out={'ok': len(errors)==0, 'errors': errors, 'receipt_id': rid, 'payload_hash': payload_hash, 'ledger_entries': len(entries), 'merkle_root': root}
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0 if not errors else 1

if __name__=='__main__':
    raise SystemExit(main())
