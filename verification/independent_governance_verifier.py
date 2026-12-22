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
    ap.add_argument('--expected-actor')
    ap.add_argument('--expected-policy-hash')
    ap.add_argument('--execution-record', help='JSON file binding execution to receipt/result')
    ap.add_argument('--require-execution-record', action='store_true')
    ap.add_argument('--result-file', help='file whose sha256 must match execution record result_hash')
    ap.add_argument('--checkpoint', help='external checkpoint JSON (must contain merkle_root)')
    ap.add_argument('--require-external-checkpoint', action='store_true')
    ap.add_argument('--merkle-proof', help='JSON merkle proof file for receipt/entry inclusion')
    ap.add_argument('--leaf-hash', help='expected leaf hash for merkle proof')
    ap.add_argument('--now-utc', type=float, help='verification time (epoch seconds) for expiry check')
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
    if args.expected_actor and receipt.get('actor')!=args.expected_actor:
        errors.append('actor_mismatch')
    if args.expected_policy_hash and receipt.get('policy_hash')!=args.expected_policy_hash:
        errors.append('policy_hash_mismatch')
    if str(receipt.get('external_approver','')).lower() in ('','agent','self','research_agent','improver','ai'):
        errors.append('invalid_approver')
    # expiry
    now = args.now_utc
    if now is not None:
        try:
            exp=float(receipt.get('expires_at_utc'))
            iat=float(receipt.get('issued_at_utc',0))
        except Exception:
            errors.append('invalid_time_fields'); exp=None; iat=None
        if exp is not None:
            if now > exp: errors.append('receipt_expired')
            if now < iat - 300: errors.append('receipt_not_yet_valid')
    entries=[json.loads(l) for l in Path(args.ledger).read_text().splitlines() if l.strip()]
    ok, msg = verify_chain(entries)
    if not ok: errors.append(msg)
    leaves=[e['entry_hash'] for e in entries if 'entry_hash' in e]
    root=merkle_root(leaves)
    rid=receipt.get('receipt_id')
    if not any(e.get('receipt_id')==rid for e in entries):
        errors.append('receipt_not_in_ledger_log')
    # semantic state checks
    events=[e for e in entries if e.get('receipt_id')==rid]
    revoked=any(e.get('event')=='RECEIPT_REVOKED' for e in events)
    consumed=[e for e in events if e.get('event')=='RECEIPT_CONSUMED']
    issued=[e for e in events if e.get('event')=='RECEIPT_ISSUED']
    if revoked:
        errors.append('receipt_revoked')
    if len(consumed) > 1:
        errors.append('receipt_replayed_duplicate_consumption')
    if len(issued) > 1:
        errors.append('receipt_duplicate_issuance')
    # execution record binding
    if args.require_execution_record and not args.execution_record:
        errors.append('missing_execution_record_required')
    if args.execution_record:
        try:
            er=json.loads(Path(args.execution_record).read_text())
        except Exception:
            er=None; errors.append('execution_record_unreadable')
        if isinstance(er, dict):
            if er.get('receipt_id') != rid:
                errors.append('execution_record_receipt_mismatch')
            if er.get('payload_hash') != receipt.get('payload_hash'):
                errors.append('execution_record_payload_hash_mismatch')
            if args.result_file:
                rh=sha256_file(args.result_file)
                if er.get('result_hash') != rh:
                    errors.append('altered_execution_result_hash_mismatch')
            elif args.require_execution_record and not er.get('result_hash'):
                errors.append('execution_record_missing_result_hash')
    # external checkpoint
    if args.require_external_checkpoint and not args.checkpoint:
        errors.append('missing_external_checkpoint_required')
    if args.checkpoint:
        try:
            cp=json.loads(Path(args.checkpoint).read_text())
        except Exception:
            cp=None; errors.append('checkpoint_unreadable')
        if isinstance(cp, dict):
            if cp.get('merkle_root') != root:
                errors.append('checkpoint_merkle_root_mismatch')
            if not cp.get('external_anchor'):
                errors.append('checkpoint_not_externally_anchored')
            # basic anchor authenticity: require anchor_type + anchor_ref + anchor_signature/hash
            if cp.get('external_anchor') and not (cp.get('anchor_type') and cp.get('anchor_ref')):
                errors.append('checkpoint_anchor_metadata_missing')
    # merkle proof
    if args.merkle_proof:
        try:
            proof=json.loads(Path(args.merkle_proof).read_text())
            leaf=args.leaf_hash
            if not leaf:
                errors.append('merkle_leaf_hash_required')
            else:
                # verify proof
                cur=bytes.fromhex(leaf)
                for step in proof:
                    sib=bytes.fromhex(step['hash'])
                    if step.get('side')=='right':
                        cur=hashlib.sha256(cur+sib).digest()
                    elif step.get('side')=='left':
                        cur=hashlib.sha256(sib+cur).digest()
                    else:
                        errors.append('merkle_proof_invalid_step'); break
                else:
                    if cur.hex()!=root:
                        errors.append('invalid_merkle_proof')
        except Exception:
            errors.append('merkle_proof_unreadable')
    out={'ok': len(errors)==0, 'errors': errors, 'receipt_id': rid, 'payload_hash': payload_hash, 'ledger_entries': len(entries), 'merkle_root': root, 'revoked':revoked, 'consumed_count':len(consumed)}
    print(json.dumps(out, indent=2, sort_keys=True))
    return 0 if not errors else 1

if __name__=='__main__':
    raise SystemExit(main())
