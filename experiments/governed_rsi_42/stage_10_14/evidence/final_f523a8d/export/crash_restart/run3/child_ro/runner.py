import sys
sys.path.insert(0, '/srv/cain42-stage10_14/code/f523a8d7ba18875491f577fefba51c839a6de5ca')
from pathlib import Path
from run_rsix import run_all
run_all(Path('/srv/cain42-stage10_14/campaigns/final_f523a8d/runs/crash_restart/run3/out'))
print('RUN_ALL_RETURNED', flush=True)
