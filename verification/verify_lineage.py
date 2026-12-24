#!/usr/bin/env python3
"""Data-only consistency verifier for the historical G0–G10 artifact schema."""
import argparse
import hashlib
import json
import math
import os
import re
import stat
from pathlib import Path


def require(condition, label):
    if not condition:
        raise ValueError(label)


def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def finite_token(token):
    raise ValueError("nonfinite JSON value: " + token)


def load_bytes(root, path, limit=8 << 20):
    parts = path.split("/")
    require(all(re.fullmatch(r"[a-zA-Z0-9_.-]+", part) and part not in {".", ".."} for part in parts),
            "invalid artifact path")
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with os.fdopen(os.open(parts[-1], flags, dir_fd=fd), "rb") as artifact:
            require(stat.S_ISREG(os.fstat(artifact.fileno()).st_mode), "nonregular artifact")
            data = artifact.read(limit + 1)
            require(len(data) <= limit, "oversized artifact")
            return data
    finally:
        os.close(fd)


def load(root, path):
    return json.loads(load_bytes(root, path).decode("utf-8"), object_pairs_hook=unique, parse_constant=finite_token)


def number(value):
    require(type(value) in (int, float) and abs(value) <= 1, "invalid bounded score")
    return value


def same(a, b):
    return json.dumps(a, sort_keys=True, allow_nan=False) == json.dumps(b, sort_keys=True, allow_nan=False)


def inspect(root):
    checked = []
    previous = None
    scores = []
    for g in range(11):
        prefix = f"generations/G{g}/"
        def artifact(name):
            return load(root, prefix + name + ".json")

        config, mechanism, lineage = (artifact(name) for name in ("config", "mechanism", "lineage"))
        before, after, evaluation = (artifact(name) for name in ("policy_before", "policy_after", "evaluation"))
        require(type(config["generation"]) is type(lineage["generation"]) is int
                and config["generation"] == lineage["generation"] == g
                and same(lineage["parent_generation"], g - 1 if g else None), f"G{g}: generation order")
        require(same(config["mechanism"], mechanism) and same(config["policy"], after)
                and lineage["adopted_mechanism"] == mechanism["id"] and lineage["adopted_policy"] == after["id"],
                f"G{g}: adopted object mismatch")
        sealed = evaluation["sealed"]
        require(sealed["mechanism_id"] == mechanism["id"], f"G{g}: evaluation identity")
        require(type(sealed["n_evals"]) is int and sealed["n_evals"] > 0, f"G{g}: empty evaluation")
        scores.append(number(sealed["mean_quality"]))
        if g:
            old_mechanism, old_policy = previous
            require(same(before, old_policy) and lineage["inherited_policy"] == before["id"]
                    and lineage["inherited_mechanism"] == old_mechanism["id"]
                    and config["parent_policy_id"] == before["id"]
                    and config["parent_mechanism_id"] == old_mechanism["id"],
                    f"G{g}: parent binding")
            manifest = evaluation["manifest"]
            require(manifest["generation"] == g and manifest["adopted_mechanism"] == mechanism["id"]
                    and manifest["parent_mechanism"] == old_mechanism["id"]
                    and manifest["policy_before"] == before["id"] and manifest["policy_after"] == after["id"]
                    and same(manifest["sealed_quality_mean"], sealed["mean_quality"])
                    and evaluation["parent_sealed"]["mechanism_id"] == old_mechanism["id"],
                    f"G{g}: evaluation summary binding")
            changed = not same(old_mechanism, mechanism)
            require(lineage["mechanism_changed"] is changed and manifest["mechanism_adopted"] is changed
                    and (number(manifest["best_hold_quality"]) > number(manifest["parent_hold_quality"])) == changed,
                    f"G{g}: mechanism decision")
            policy_changed = not same(before, after)
            require(lineage["policy_changed"] is policy_changed and manifest["policy_adopted"] is policy_changed,
                    f"G{g}: policy decision")
            history = artifact("candidates")
            require(type(history) is list and len(history) == manifest["n_candidates_evaluated"]
                    and len(history) <= before["discovery_budget"], f"G{g}: candidate coverage or budget")
            for record in history:
                number(record["dev_score"])
                number(record["delta_vs_incumbent"])
            if changed:
                selected = [record for record in history if record["candidate_id"] == mechanism["id"]]
                require(len(selected) == 1 and selected[0]["accepted"] is True, f"G{g}: selected candidate missing")
                if mechanism["kind"] == "program":
                    digest = hashlib.sha256(mechanism["code"].encode("utf-8")).hexdigest()
                    require(selected[0]["code_sha256"] == digest, f"G{g}: adopted code mismatch")
        previous = mechanism, after
        checked.append(f"G{g}")
    summary = load(root, "reports/summary.json")
    require(math.isclose(number(summary["g0_mean"]), scores[0], rel_tol=0, abs_tol=1e-12)
            and math.isclose(number(summary["g5_mean"]), scores[5], rel_tol=0, abs_tol=1e-12),
            "reported summary disagrees with evaluation")
    return checked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args()
    scope = "historical_semantic_consistency_only"
    try:
        print(json.dumps({"ok": True, "scope": scope, "generations": inspect(args.root),
                          "external_authentication": False}))
        return 0
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        print(json.dumps({"ok": False, "scope": scope, "error": str(exc)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
