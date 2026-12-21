import sys
sys.path.insert(0, '/srv/cain42-stage10_14/code/10b06e0ac0e7d00c37b9aeaa25eafe74d99cbb70')
from pathlib import Path
from run_rsix import run_all
run_all(Path('/srv/cain42-stage10_14/campaigns/reverify_10b06e0/runs/crash_restart/run3/out'))
print('RUN_ALL_RETURNED', flush=True)
