import sys
sys.path.insert(0, '/root/stage10_13/repo')
from pathlib import Path
from run_rsix import run_all
run_all(Path('/root/stage10_13/runs/final_7abde09/negative_tests/N10_concurrent_recovery_x5/rep2/out'))
print('RUN_ALL_RETURNED', flush=True)
