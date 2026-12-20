#!/usr/bin/env python3
"""Read-only reconciliation: compare ledger/manifest vs actual artifacts."""
import json, sqlite3, sys, hashlib
from pathlib import Path

def sha256(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def reconcile(ledger_db, run_dir):
    run_dir=Path(run_dir)
    c=sqlite3.connect(ledger_db)
    tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    consumptions=[]; manifest=[]
    if 'grant_consumptions' in tables:
        rows=c.execute('SELECT grant_id,operation,target_state,experiment_id,generation,consumed_at_utc_epoch,consumer FROM grant_consumptions ORDER BY id').fetchall()
        cols=['auth_id','operation','target_state','experiment_id','generation','consumed_at','consumer']
        consumptions=[dict(zip(cols,r)) for r in rows]
    if 'artifact_manifest' in tables:
        rows=c.execute('SELECT grant_id,operation,target_state,artifact_path,artifact_sha256,generation,status FROM artifact_manifest ORDER BY id').fetchall()
        cols=['grant_id','operation','target_state','artifact_path','artifact_sha256','generation','status']
        manifest=[dict(zip(cols,r)) for r in rows]
    c.close()

    artifacts=[]
    for p in sorted(run_dir.rglob('*')):
        if p.is_file(): artifacts.append({'path':str(p),'sha256':sha256(p),'bytes':p.stat().st_size})
    artifact_paths={a['path'] for a in artifacts}
    manifest_paths={m['artifact_path'] for m in manifest}

    missing=[m for m in manifest if m['artifact_path'] not in artifact_paths]
    unaccounted=[a for a in artifacts if a['path'] not in manifest_paths]
    hash_mismatch=[]
    for m in manifest:
        if m['artifact_path'] in artifact_paths and m.get('artifact_sha256'):
            actual=sha256(m['artifact_path'])
            if actual!=m['artifact_sha256']:
                hash_mismatch.append({'path':m['artifact_path'],'expected':m['artifact_sha256'],'actual':actual})
    # fallback to coarse targets when no manifest
    coarse_unaccounted=[]
    if not manifest:
        consumed_targets=[r.get('target_state') for r in consumptions if r.get('target_state')]
        coarse_unaccounted=[a for a in artifacts if a['path'] not in consumed_targets]

    ok = len(missing)==0 and len(hash_mismatch)==0 and (len(unaccounted)==0 if manifest else len(coarse_unaccounted)==0)
    return {
        'ok':ok,
        'verdict':'PASS' if ok else 'FAIL',
        'artifacts_count':len(artifacts),
        'consumptions_count':len(consumptions),
        'manifest_count':len(manifest),
        'missing_expected_artifacts':missing[:50],
        'unaccounted_artifacts': (unaccounted if manifest else coarse_unaccounted)[:50],
        'hash_mismatch':hash_mismatch[:50],
        'note':'Per-artifact when manifest exists; coarse fallback otherwise.'
    }

if __name__=='__main__':
    if len(sys.argv)!=3:
        print('usage: reconcile_run.py <ledger_db> <run_dir>'); raise SystemExit(2)
    r=reconcile(sys.argv[1],sys.argv[2])
    print(json.dumps(r,indent=2))
    raise SystemExit(0 if r['ok'] else 1)
