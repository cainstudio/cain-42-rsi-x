#!/usr/bin/env python3
"""Read-only reconciliation: compare ledger consumptions vs actual artifacts."""
import json, sqlite3, sys, hashlib
from pathlib import Path

def sha256(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def reconcile(ledger_db, run_dir):
    run_dir=Path(run_dir)
    c=sqlite3.connect(ledger_db)
    # support both ledger schemas
    tables=[r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()]
    rows=[]
    if 'grant_consumptions' in tables:
        rows=c.execute('SELECT grant_id,operation,target_state,experiment_id,generation,consumed_at_utc_epoch,consumer FROM grant_consumptions ORDER BY id').fetchall()
        cols=['auth_id','operation','target_state','experiment_id','generation','consumed_at','consumer']
    elif 'authorizations' in tables:
        rows=c.execute('SELECT auth_id,operation,experiment_id,consumed_at_utc_epoch,consumed_by FROM authorizations WHERE consumed_at_utc_epoch IS NOT NULL ORDER BY consumed_at_utc_epoch').fetchall()
        cols=['auth_id','operation','experiment_id','consumed_at','consumer']
    c.close()
    consumed=[dict(zip(cols,r)) for r in rows]

    artifacts=[]
    for p in sorted(run_dir.rglob('*')):
        if p.is_file():
            artifacts.append({'path':str(p),'sha256':sha256(p),'bytes':p.stat().st_size})

    consumed_targets=[r.get('target_state') for r in consumed if r.get('target_state')]
    artifact_paths=[a['path'] for a in artifacts]

    missing_artifacts=[t for t in consumed_targets if not Path(t).exists()]
    unaccounted=[a for a in artifacts if a['path'] not in consumed_targets]
    duplicates={}
    for t in consumed_targets:
        duplicates[t]=duplicates.get(t,0)+1
    duplicate_targets=[k for k,v in duplicates.items() if v>1]

    verdict='PASS' if (not missing_artifacts and not duplicate_targets) else 'FAIL'
    # unaccounted artifacts are a warning (some writes may be post-run batch or unguarded) but flagged
    return {
        'ok': verdict=='PASS' and len(unaccounted)==0,
        'verdict': verdict,
        'artifacts_count': len(artifacts),
        'consumptions_count': len(consumed),
        'missing_artifacts': missing_artifacts,
        'unaccounted_artifacts': unaccounted[:50],
        'duplicate_targets': duplicate_targets,
        'artifacts': artifacts,
        'consumptions': consumed,
        'note':'unaccounted artifacts indicate writes without matching ledger consumption (or coarse batch accounting).'
    }

if __name__=='__main__':
    if len(sys.argv)!=3:
        print('usage: reconcile_run.py <ledger_db> <run_dir>'); raise SystemExit(2)
    r=reconcile(sys.argv[1],sys.argv[2])
    print(json.dumps(r,indent=2))
    raise SystemExit(0 if r['ok'] else 1)
