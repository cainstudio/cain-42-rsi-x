import os, json, time, signal, subprocess, sqlite3, shutil, hashlib, sys
from pathlib import Path

ROOT=Path('/root/stage10_13/runs/final_7abde09/deadlock_before_fix/tree_106f5ea_plus_broken_working_copy')
SRC=str(ROOT/'experiments/governed_rsi_42/stage_06/src')

def sha256(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def snap(state_dir, db):
    state_dir=Path(state_dir)
    files={}
    if state_dir.exists():
        for p in sorted(state_dir.rglob('*')):
            if p.is_file(): files[str(p.relative_to(state_dir))]=sha256(p)
    c=sqlite3.connect(db)
    cons=c.execute('SELECT operation,target_state,generation FROM grant_consumptions ORDER BY id').fetchall()
    man=[]
    try: man=c.execute('SELECT artifact_path,generation,status FROM artifact_manifest ORDER BY id').fetchall()
    except: pass
    c.close()
    return {'files':files,'consumptions':cons,'manifest':man}

def make_env(tmp, db, state, keyp, barrier=True):
    env=os.environ.copy()
    env.update({
        'RSIX_REQUIRE_GUARDED_MUTATION':'1','RSIX_GRANT_ID':'g1','RSIX_EXPERIMENT_ID':'exp',
        'RSIX_CONFIG_HASH':'cfg','RSIX_SOURCE_COMMIT':'c1','CAIN42_TRUSTED_LEDGER_PATH':db,
        'CAIN42_TRUSTED_AUTH_KEY_PATH':str(keyp),'RSIX_AUTH_NOW_UTC':'1000','RSIX_AUTH_RECORD_PATH':str(tmp/'auth.json'),
        'PYTHONPATH':SRC
    })
    if barrier:
        env['RSIX_BARRIER_AFTER_GENERATION']='0'
        env['RSIX_BARRIER_FIFO']=str(tmp/'barrier.fifo')
    return env

def run_once(run_id, base_tmp):
    sys.path.insert(0,SRC)
    from grant_ledger import GrantLedger
    tmp=Path(base_tmp)/run_id
    if tmp.exists(): shutil.rmtree(tmp)
    tmp.mkdir(parents=True)
    db=str(tmp/'ledger.db'); state=str(tmp/'run')
    keyp=tmp/'key'; keyp.write_bytes(b'0123456789abcdef0123456789abcdef')
    fifo=str(tmp/'barrier.fifo'); os.mkfifo(fifo)
    gl=GrantLedger(db)
    gl.register_grant({'grant_id':'g1','campaign_id':'camp','scope':'dev','max_operations':10,'max_generations':5,'expires_utc_epoch':4102444800})
    (tmp/'auth.json').write_text(json.dumps({'auth_id':'dummy','target_state':'dummy'}))
    runner=tmp/'run.py'
    runner.write_text(f"import sys\nsys.path.insert(0,{str(ROOT)!r})\nfrom run_rsix import run_all\nfrom pathlib import Path\nrun_all(Path({state!r}))\n")

    # Process 1: run until barrier
    env1=make_env(tmp,db,state,keyp,barrier=True)
    p1=subprocess.Popen([sys.executable,str(runner)], cwd=str(ROOT), env=env1, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    with open(fifo,'r') as f: msg=f.readline().strip()
    snap_barrier=snap(state,db)
    g0_ok = any('generations/G0/lineage.json' in k for k in snap_barrier['files'])
    g1_started = any('generations/G1/' in k for k in snap_barrier['files'])
    os.kill(p1.pid, signal.SIGKILL)
    try: out1,err1=p1.communicate(timeout=10)
    except: p1.kill(); out1,err1=p1.communicate()
    snap_after_kill=snap(state,db)

    # Process 2: fresh restart, no barrier
    env2=make_env(tmp,db,state,keyp,barrier=False)
    p2=subprocess.Popen([sys.executable,str(runner)], cwd=str(ROOT), env=env2, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try: out2,err2=p2.communicate(timeout=300)
    except subprocess.TimeoutExpired:
        p2.kill(); out2,err2=p2.communicate(); 
    snap_after_restart=snap(state,db)

    g0_hashes_intact = all(snap_after_restart['files'].get(k)==v for k,v in snap_barrier['files'].items() if k.startswith('generations/G0/'))
    g1_exists = any('generations/G1/lineage.json' in k for k in snap_after_restart['files'])
    # count G0 consumptions
    g0_consumptions = [c for c in snap_after_restart['consumptions'] if c[2]==0 and c[0]=='commit_generation']
    result={
        'run_id':run_id,
        'p1_pid':p1.pid,'p1_rc':p1.returncode,'p2_pid':p2.pid,'p2_rc':p2.returncode,
        'barrier_msg':msg,
        'g0_committed_at_barrier':g0_ok,'g1_started_at_barrier':g1_started,
        'ledger_unchanged_by_kill':snap_barrier['consumptions']==snap_after_kill['consumptions'],
        'g0_hashes_intact_after_restart':g0_hashes_intact,
        'g1_exists_after_restart':g1_exists,
        'g0_consumption_count':len(g0_consumptions),
        'no_duplicate_g0_consumption':len(g0_consumptions)==1,
        'total_consumptions_after_restart':len(snap_after_restart['consumptions']),
        'files_after_restart':len(snap_after_restart['files']),
        'stderr2_tail':err2[-300:]
    }
    result['ok']= (g0_ok and not g1_started and result['ledger_unchanged_by_kill'] and g0_hashes_intact and g1_exists and result['no_duplicate_g0_consumption'] and p2.returncode in (0,2))
    return result

if __name__=='__main__':
    base=sys.argv[1] if len(sys.argv)>1 else '/tmp/cain_crash10_12'
    results=[run_once(f'run{i+1}',base) for i in range(3)]
    summary={'n':len(results),'all_ok':all(r['ok'] for r in results),'results':results}
    print(json.dumps(summary,indent=2))
    raise SystemExit(0 if summary['all_ok'] else 1)
