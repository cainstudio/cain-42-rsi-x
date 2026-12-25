"""The same salt must give the same search in every process."""
import os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CODE = """
import json, random, run_rsix
from improver.self_modification.self_modify import propose_policy_mutation
from improver.candidate_generation.generator import generate_candidates
from improver.adaptive_selection.selector import AdaptiveSelector
from improver.improvement_engine import engine, memory
policy = run_rsix.baseline_policy(); rng = random.Random(1)
policies = propose_policy_mutation(policy, rng, 20)
print(json.dumps([policies, generate_candidates(run_rsix.BASELINE_MECHANISM, rng, n=20, policy=policies[0], adaptive=AdaptiveSelector(policy)),
                  engine._templates(20, memory.weights(memory.empty()), rng, "s", engine._Pool({}))]))
"""


def test_search_does_not_depend_on_the_hash_seed():
    runs = {subprocess.run([sys.executable, "-B", "-c", CODE], cwd=ROOT, env={**os.environ, "PYTHONHASHSEED": seed},
                           check=True, capture_output=True, text=True).stdout for seed in ("0", "1", "2", "3")}
    assert len(runs) == 1
