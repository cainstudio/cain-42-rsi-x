import os, tempfile, shutil, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[4]))
for k in list(sys.modules):
    if 'run_rsix' in k: del sys.modules[k]
os.environ['RSIX_REQUIRE_GUARDED_MUTATION']='1'
os.environ.pop('RSIX_AUTH_RECORD_PATH',None)
os.environ['CAIN42_TRUSTED_AUTH_KEY_PATH']='/tmp/nope'
os.environ['CAIN42_TRUSTED_LEDGER_PATH']='/tmp/nope.db'
from run_rsix import run_generation, baseline_policy, BASELINE_MECHANISM
import copy
tmp=Path(tempfile.mkdtemp())
blocked=False
try:
    run_generation(0, copy.deepcopy(BASELINE_MECHANISM), baseline_policy(), 'TEST', tmp, [11], [7])
except SystemExit as e:
    blocked=True
    msg=str(e)
g=tmp/'generations'/'G0'
files=[str(f.relative_to(tmp)) for f in g.rglob('*') if f.is_file()] if g.exists() else []
shutil.rmtree(tmp, ignore_errors=True)
out={'ok':blocked and len(files)==0,'blocked':blocked,'files_written':files}
print(json.dumps(out))
raise SystemExit(0 if out['ok'] else 1)
