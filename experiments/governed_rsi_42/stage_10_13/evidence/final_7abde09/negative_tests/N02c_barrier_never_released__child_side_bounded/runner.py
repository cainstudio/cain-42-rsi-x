import sys
sys.path.insert(0, '/root/stage10_13/repo')
from pathlib import Path
from run_rsix import run_all
run_all(Path('/root/stage10_13/runs/final_7abde09/negative_tests/N02c_barrier_never_released__child_side_bounded/out'))
print('RUN_ALL_RETURNED', flush=True)
