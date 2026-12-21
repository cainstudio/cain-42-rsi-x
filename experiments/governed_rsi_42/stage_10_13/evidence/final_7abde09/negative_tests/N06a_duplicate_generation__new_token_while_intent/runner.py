import sys
sys.path.insert(0, '/root/stage10_13/repo')
from pathlib import Path
from run_rsix import run_all
run_all(Path('/root/stage10_13/runs/final_7abde09/negative_tests/N06a_duplicate_generation__new_token_while_intent/out'))
print('RUN_ALL_RETURNED', flush=True)
