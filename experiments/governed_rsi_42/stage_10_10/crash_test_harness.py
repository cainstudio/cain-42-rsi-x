import os, json, time, signal, subprocess, sqlite3, shutil, hashlib, sys
from pathlib import Path

root='/tmp/opencode/cain-42-rsi-x'
tmp=Path('/tmp/cain_crash_test')
if tmp.exists(): shutil.rmtree(tmp)
tmp.mkdir()
db=str(tmp/'ledger.db'); state=str(tmp/'run')
keyp=tmp/'key'; keyp.write_bytes(b'0123456789abcdef0123456789abcdef')
sys.path.insert(0, root+'/experiments/governed_rsi_42/stage_06/src')
from grant_ledger import GrantLedger
gl=GrantLedger(db)
# budget enough for prereg + G0 + G1 + G2 (so it won't stop naturally before G1)
gl.register_grant({'grant_id':'g1','campaign_id':'camp','scope':'dev','max_operations':4,'max_generations':5,'expires_utc_epoch':4102444800})
(tmp/'auth.json').write_text(json.dumps({'auth_id':'dummy','target_state':'dummy'}))

env=os.environ.copy()
env.update({
 'RSIX_REQUIRE_GUARDED_MUTATION':'1',
 'RSIX_GRANT_ID':'g1',
 'RSIX_EXPERIMENT_ID':'exp',
 'RSIX_CONFIG_HASH':'cfg',
 'RSIX_SOURCE_COMMIT':'c1',
 'CAIN42_TRUSTED_LEDGER_PATH':db,
 'CAIN42_TRUSTED_AUTH_KEY_PATH':str(keyp),
 'RSIX_AUTH_NOW_UTC':'1000',
 'RSIX_AUTH_RECORD_PATH':str(tmp/'auth.json'),
 'PYTHONPATH': root+'/experiments/governed_rsi_42/stage_06/src'
})
# runner script
runner=tmp/'run.py'
runner.write_text(f"""
import sys, os
sys.path.insert(0,{root!r})
from run_rsix import run_all
from pathlib import Path
run_all(Path({str(state)!r}))
""")
p=subprocess.Popen([sys.executable,str(runner)], cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
# wait for G0 lineage to appear (means G0 committed)
g0_lineage=Path(state)/'generations'/'G0'/'lineage.json'
deadline=time.time()+120
while time.time()<deadline:
    if g0_lineage.exists():
        # give a tiny moment to ensure commit finished
        time.sleep(0.2)
        break
    if p.poll() is not None:
        break
    time.sleep(0.2)
terminated=False
if p.poll() is None:
    p.send_signal(signal.SIGKILL)
    terminated=True
try:
    out,err=p.communicate(timeout=10)
except Exception:
    p.kill(); out,err=p.communicate()
# snapshot
def snap():
    c=sqlite3.connect(db)
    rows=c.execute('SELECT operation,target_state,generation FROM grant_consumptions ORDER BY id').fetchall()
    man=c.execute('SELECT artifact_path,generation,status FROM artifact_manifest ORDER BY id').fetchall() if 'artifact_manifest' in [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()] else []
    c.close()
    files=[str(x.relative_to(state)) for x in sorted(Path(state).rglob('*')) if x.is_file()] if Path(state).exists() else []
    return {'consumptions':rows,'manifest':man,'files':files}
s=snap()
result={'pid':p.pid,'terminated':terminated,'returncode':p.returncode,'g0_lineage_existed_at_kill':g0_lineage.exists(),'snapshot':s,'stdout_tail':out[-500:],'stderr_tail':err[-500:]}
print(json.dumps(result,indent=2))
