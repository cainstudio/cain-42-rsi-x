import sys
sys.path.insert(0, '/root/stage10_13/repo')
from pathlib import Path
from run_rsix import run_all
run_all(Path('/root/stage10_13/runs/final_7abde09/negative_tests/N04b_invalid_authorization__unsigned_field_change/out'))
print('RUN_ALL_RETURNED', flush=True)
