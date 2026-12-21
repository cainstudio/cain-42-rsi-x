import os, json, time, signal, subprocess, sqlite3, shutil, hashlib, sys, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
SRC=str(ROOT/'experiments/governed_rsi_42/stage_06/src')

def sha256(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def snap(state_dir, db):
    state_dir=Path(state_dir)
    files={}
    if state_dir.exists():
        for p in sorted(state_dir.rglob('*')):
            if p.is_file(): files[str(p.relative_to(state_dir))]=sha256(p)
    c=sqlite3.connect(db)
    cons=c.execute('SELECT operation,target_state,generation,consumed_at_utc_epoch FROM grant_consumptions ORDER BY id').fetchall()
    man=c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    manifest=[]
    if any(m[0]=='artifact_manifest' for m in man):
        manifest=c.execute('SELECT artifact_path,generation,status FROM artifact_manifest ORDER BY id').fetchall()
    c.close()
    return {'files':files,'consumptions':cons,'manifest':manifest}

def run_once(run_id, base_tmp):
    sys.path.insert(0,SRC)
    from grant_ledger import GrantLedger
    tmp=Path(base_tmp)/run_id
    if tmp.exists(): shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    db=str(tmp/'ledger.db'); state=str(tmp/'run')
    keyp=tmp/'key'; keyp.write_bytes(b'0123456789abcdef0123456789abcdef')
    fifo=str(tmp/'barrier.fifo')
    os.mkfifo(fifo)
    gl=GrantLedger(db)
    gl.register_grant({'grant_id':'g1','campaign_id':'camp','scope':'dev','max_operations':10,'max_generations':5,'expires_utc_epoch':4102444800})
    (tmp/'auth.json').write_text(json.dumps({'auth_id':'dummy','target_state':'dummy'}))
    env=os.environ.copy()
    env.update({
        'RSIX_REQUIRE_GUARDED_MUTATION':'1','RSIX_GRANT_ID':'g1','RSIX_EXPERIMENT_ID':'exp',
        'RSIX_CONFIG_HASH':'cfg','RSIX_SOURCE_COMMIT':'c1','CAIN42_TRUSTED_LEDGER_PATH':db,
        'CAIN42_TRUSTED_AUTH_KEY_PATH':str(keyp),'RSIX_AUTH_NOW_UTC':'1000','RSIX_AUTH_RECORD_PATH':str(tmp/'auth.json'),
        'PYTHONPATH':SRC,'RSIX_BARRIER_AFTER_GENERATION':'0','RSIX_BARRIER_FIFO':fifo
    })
    runner=tmp/'run.py'
    runner.write_text(f"import sys\nsys.path.insert(0,{str(ROOT)!r})\nfrom run_rsix import run_all\nfrom pathlib import Path\nrun_all(Path({state!r}))\n")
    p=subprocess.Popen([sys.executable,str(runner)], cwd=str(ROOT), env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    # wait for barrier signal
    with open(fifo,'r') as f:
        msg=f.readline().strip()
    # verify G0 committed, G1 not present
    snap_at_barrier=snap(state,db)
    g0_ok = any('generations/G0/lineage.json' in k for k in snap_at_barrier['files'])
    g1_started = any('generations/G1/' in k for k in snap_at_barrier['files'])
    # kill
    os.kill(p.pid, signal.SIGKILL)
    try: out,err=p.communicate(timeout=10)
    except: p.kill(); out,err=p.communicate()
    snap_after_kill=snap(state,db)
    # restart fresh process (no barrier - should continue? but our code needs auth; budget remains)
    # For this experiment we only prove crash+state preservation, not resume continuation.
    result={
        'run_id':run_id,'pid':p.pid,'returncode':p.returncode,'barrier_msg':msg,
        'g0_committed_at_barrier':g0_ok,'g1_present_at_barrier':g1_started,
        'consumptions_at_barrier':len(snap_at_barrier['consumptions']),
        'consumptions_after_kill':len(snap_after_kill['consumptions']),
        'files_at_barrier':len(snap_at_barrier['files']),
        'files_after_kill':len(snap_after_kill['files']),
        'g0_hashes_intact':all(snap_after_kill['files'].get(k)==v for k,v in snap_at_barrier['files'].items() if k.startswith('generations/G0/')),
        'no_g1_after_kill':not any('generations/G1/' in k for k in snap_after_kill['files']),
        'ledger_unchanged_by_kill':snap_at_barrier['consumptions']==snap_after_kill['consumptions'],
        'manifest_unchanged_by_kill':snap_at_barrier['manifest']==snap_after_kill['manifest'],
    }
    result['ok']=result['g0_committed_at_barrier'] and (not result['g1_present_at_barrier']) and result['g0_hashes_intact'] and result['no_g1_after_kill'] and result['ledger_unchanged_by_kill'] and result['manifest_unchanged_by_kill']
    return result

if __name__=='__main__':
    base=sys.argv[1] if len(sys.argv)>1 else '/tmp/cain_crash10_11'
    results=[run_once(f'run{i+1}',base) for i in range(3)]
    summary={'n':len(results),'all_ok':all(r['ok'] for r in results),'results':results}
    print(json.dumps(summary,indent=2))
    raise SystemExit(0 if summary['all_ok'] else 1)
