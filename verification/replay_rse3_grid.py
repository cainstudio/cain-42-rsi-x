#!/usr/bin/env python3
"""Re-score the recorded RSE-3 Grid2D programs against the published task generator."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys

from verify_release import parse_manifest, regular_file


COMMIT = "2985542a12c2ba4db7b94338df5a2a8884082d55"
MANIFEST_SHA256 = "da86fab220425e7cb2e55381cc598911a957dcc14ae507558fbeb02590f03513"
ARMS = ("GD_G0_FIRSTFIT", "GD_G3_CVMETA")


def parse_program(text):
    stack = [[]]
    for token in re.findall(r"\(|\)|[^\s()]+", text):
        if token == "(":
            stack.append([])
        elif token == ")":
            if len(stack) < 2 or not stack[-1]:
                raise ValueError("unbalanced or empty program")
            node = tuple(stack.pop())
            stack[-1].append(node)
        else:
            stack[-1].append(token)
    if len(stack) != 1 or len(stack[0]) != 1:
        raise ValueError("expected exactly one program")
    return stack[0][0]


def load_domain(root):
    actual = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    if actual != COMMIT:
        raise ValueError("unexpected RSE-3 commit")
    raw = regular_file(root, "SHA256SUMS").read_bytes()
    if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
        raise ValueError("unexpected RSE-3 manifest")
    entries = parse_manifest(raw)
    required = ("engine/domains.py", "raw/rse3_rows.jsonl")
    for path in required:
        file = regular_file(root, path)
        if hashlib.sha256(file.read_bytes()).hexdigest() != entries[path]:
            raise ValueError(f"mismatched RSE-3 input: {path}")
    path = root / required[0]
    spec = importlib.util.spec_from_file_location("rse3_pinned_domains", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module.GRID_2D_DOMAIN


def replay(root):
    grid = load_domain(root)
    tasks = {}
    for seed in range(151, 161):
        _, procedural = grid.generate_procedural(seed=seed, n_per_fam=2)
        for task in procedural + grid.hand_authored_tasks():
            key = seed, task.task_id
            if key in tasks:
                raise ValueError(f"duplicate task: {key}")
            tasks[key] = task
    expected = {(seed, task_id, arm) for seed, task_id in tasks for arm in ARMS}
    seen = set()
    recorded, recomputed = Counter(), Counter()
    differences = []
    with (root / "raw/rse3_rows.jsonl").open(encoding="utf-8") as rows:
        for line in rows:
            row = json.loads(line)
            if row["domain"] != "Grid2DDSL":
                continue
            key = row["seed"], row["task_id"], row["arm"]
            if key in seen or key not in expected:
                raise ValueError(f"duplicate or unknown grid record: {key}")
            seen.add(key)
            task = tasks[key[:2]]
            train_ok = hidden_ok = False
            if row["program"] is not None:
                node = parse_program(row["program"])
                def matches(examples):
                    actual, _ = grid.eval_batch(node, [env for env, _ in examples])
                    return actual == tuple(value for _, value in examples)
                train_ok, hidden_ok = matches(task.train), matches(task.hidden)
            status = 1 if train_ok and hidden_ok else (-1 if train_ok else 0)
            recorded[(key[2], row["status"])] += 1
            recomputed[(key[2], status)] += 1
            if (train_ok, hidden_ok, status) != (row["train_ok"], row["hidden_ok"], row["status"]):
                differences.append({"identity": key, "recorded": [row["train_ok"], row["hidden_ok"], row["status"]],
                                    "recomputed": [train_ok, hidden_ok, status]})
    if seen != expected or len(seen) != 880:
        raise ValueError(f"Grid2D records incomplete: {len(seen)}")
    return {"commit": COMMIT, "manifest_sha256": MANIFEST_SHA256, "grid_rows": len(seen),
            "status_totals": {arm: {str(s): [recorded[arm, s], recomputed[arm, s]] for s in (-1, 0, 1)}
                              for arm in ARMS},
            "totals_order": ["recorded", "recomputed"], "mismatches": differences, "ok": not differences}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rse3", required=True, type=Path)
    args = p.parse_args()
    try:
        result = replay(args.rse3.resolve())
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        result = {"ok": False, "error": str(error)}
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
