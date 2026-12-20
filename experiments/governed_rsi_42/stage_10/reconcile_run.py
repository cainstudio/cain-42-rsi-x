import json, sqlite3, sys
from pathlib import Path
def reconcile(ledger_db, run_dir):
    run_dir=Path(run_dir)
    c=sqlite3.connect(ledger_db)
    rows=c.execute('SELECT operation,target_state,generation,consumed_at_utc_epoch FROM grant_consumptions ORDER BY id').fetchall()
    c.close()
    # collect artifacts
    artifacts=[]
    for p in run_dir.rglob('*'):
        if p.is_file(): artifacts.append(str(p))
    consumed_targets=[r[1] for r in rows]
    missing=[a for a in artifacts if a not in consumed_targets and not a.name.endswith('.tmp')]
    extra=[t for t in consumed_targets if not Path(t).exists()]
    return {'ok':len(missing)==0 and len(extra)==0,'artifacts':len(artifacts),'consumptions':len(rows),'artifacts_without_consumption':missing[:20],'consumptions_without_artifact':extra[:20]}
if __name__=='__main__':
    print(json.dumps(reconcile(sys.argv[1],sys.argv[2]),indent=2))
