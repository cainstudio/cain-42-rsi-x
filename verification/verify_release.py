#!/usr/bin/env python3
"""Verify a pinned RSI-X evidence snapshot without executing its contents."""
import argparse
import hashlib
import hmac
import json
import math
from pathlib import Path, PurePosixPath
import re


MANIFEST = "verification/SHA256SUMS.txt"
MIN_GENERATION_COUNT = 11  # G0-G10 required baseline
SNAPSHOTS = ("lineage", "policy_before", "policy_after", "config", "mechanism")
DIGEST = re.compile(r"[0-9a-f]{64}")


def regular_file(root, name):
    p = PurePosixPath(name)
    if p.is_absolute() or ".." in p.parts or p.as_posix() != name or name == ".":
        raise ValueError(f"invalid evidence path: {name!r}")
    path = root / p
    if path.resolve(strict=True) != path or not path.is_file():
        raise ValueError(f"not an ordinary evidence file: {name!r}")
    return path


def parse_manifest(raw):
    entries = {}
    for row in raw.decode("utf-8").splitlines():
        digest, separator, name = row.partition("  ")
        if not (separator and DIGEST.fullmatch(digest) and name and name not in entries):
            raise ValueError("invalid or duplicate manifest entry")
        entries[name] = digest
    return entries


def load_json(path):
    def object_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError(f"duplicate JSON key: {path.name}")
            result[key] = value
        return result

    def parse_number(text):
        value = float(text)
        if not math.isfinite(value):
            raise ValueError(f"non-finite JSON number: {path.name}")
        return value

    obj = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=object_pairs,
                     parse_float=parse_number, parse_constant=parse_number)
    if not isinstance(obj, dict):
        raise ValueError(f"expected a JSON object: {path.name}")
    return obj


def validate_policy(policy):
    for field in ("discovery_budget", "eval_budget", "invention_quota"):
        value = policy[field]
        if type(value) is not int or value < (0 if field == "invention_quota" else 1):
            raise ValueError(f"invalid policy integer: {field}")
    if policy["invention_quota"] > policy["discovery_budget"]:
        raise ValueError("invention quota exceeds discovery budget")
    if not isinstance(policy["id"], str) or not policy["id"]:
        raise ValueError("invalid policy identity")


def check_generation(g, lineage, before, after, config, mechanism, preceding):
    validate_policy(before)
    validate_policy(after)
    parent = g - 1 if g else None
    if (type(lineage["generation"]) is not int or lineage["generation"] != g
            or type(config["generation"]) is not int or config["generation"] != g
            or type(lineage["parent_generation"]) is not type(parent)
            or lineage["parent_generation"] != parent):
        raise ValueError(f"G{g}: incorrect generation or parent")
    if config["policy"] != after or config["mechanism"] != mechanism:
        raise ValueError(f"G{g}: configuration and adopted snapshots disagree")
    if lineage["adopted_policy"] != after["id"] or lineage["adopted_mechanism"] != mechanism["id"]:
        raise ValueError(f"G{g}: adopted identifiers do not match snapshots")
    if not g:
        if before != after or lineage["inherited_policy"] is not None or lineage["inherited_mechanism"] is not None:
            raise ValueError("G0: invalid root lineage")
        return
    previous_lineage, previous_policy = preceding
    inherited = (lineage["inherited_policy"], lineage["inherited_mechanism"])
    if inherited != (previous_lineage["adopted_policy"], previous_lineage["adopted_mechanism"]):
        raise ValueError(f"G{g}: inherited identifiers disagree with parent")
    if before != previous_policy:
        raise ValueError(f"G{g}: inherited policy bytes differ in meaning from the parent snapshot")
    policy_changed = after["id"] != before["id"]
    if ((after != before) != policy_changed or lineage["policy_changed"] is not policy_changed
            or (policy_changed and after.get("parent") != before["id"])):
        raise ValueError(f"G{g}: inconsistent policy transition")
    mechanism_changed = mechanism["id"] != inherited[1]
    if lineage["mechanism_changed"] is not mechanism_changed:
        raise ValueError(f"G{g}: inconsistent mechanism transition")


def verify(root, expected):
    raw = regular_file(root, MANIFEST).read_bytes()
    if not hmac.compare_digest(hashlib.sha256(raw).hexdigest(), expected):
        raise ValueError("manifest does not match the reviewer-supplied digest")
    entries = parse_manifest(raw)
    # Determine generation count from actual present dirs, but require at least G0-G10.
    listed = {PurePosixPath(n).parts[1] for n in entries if n.startswith("generations/")}
    present = {p.name for p in (root / "generations").iterdir() if p.is_dir()}
    gen_names = listed | present
    gen_nums = []
    for name in gen_names:
        if not name.startswith("G") or not name[1:].isdigit():
            raise ValueError(f"unexpected generation: {name}")
        gen_nums.append(int(name[1:]))
    if not gen_nums:
        raise ValueError("no generations found")
    generation_count = max(gen_nums) + 1
    if generation_count < MIN_GENERATION_COUNT:
        raise ValueError(f"expected at least G0-G{MIN_GENERATION_COUNT-1}")
    expected_names = {f"G{g}" for g in range(generation_count)}
    if unexpected := (gen_names - expected_names):
        raise ValueError(f"unexpected generation: {', '.join(sorted(unexpected))}")
    # Ensure contiguous 0..N
    if set(gen_nums) != set(range(generation_count)):
        raise ValueError(f"non-contiguous generations: {sorted(gen_nums)}")

    # Require manifest coverage for G0-G10 at minimum; also require coverage for any
    # additional generations that are present (no unverified generation snapshots).
    required = {f"generations/G{g}/{name}.json"
                for g in range(generation_count) for name in SNAPSHOTS}
    if missing := required - entries.keys():
        raise ValueError(f"manifest does not cover required snapshots: {', '.join(sorted(missing))}")
    for name, digest in entries.items():
        with regular_file(root, name).open("rb") as stream:
            got = hashlib.file_digest(stream, "sha256").hexdigest()
        if not hmac.compare_digest(got, digest):
            raise ValueError(f"digest mismatch: {name}")
    preceding = None
    for g in range(generation_count):
        loaded = [load_json(regular_file(root, f"generations/G{g}/{name}.json")) for name in SNAPSHOTS]
        check_generation(g, *loaded, preceding)
        preceding = loaded[0], loaded[2]
    return {"ok": True, "manifest_sha256": expected, "verified_entries": len(entries),
            "verified_policy_generations": generation_count}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--manifest-sha256", required=True, help="independently obtained lowercase SHA-256 pin")
    args = parser.parse_args()
    if not DIGEST.fullmatch(args.manifest_sha256):
        parser.error("--manifest-sha256 must be a lowercase SHA-256 digest")
    try:
        report = verify(args.root.resolve(), args.manifest_sha256)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as error:
        print(json.dumps({"ok": False, "error": str(error)}))
        return 1
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
