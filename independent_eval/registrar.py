"""Candidate intake: validates submissions, rejects duplicates, assigns blinded identities.

Submissions are parsed, never executed, here.
"""
from __future__ import annotations

import ast
import json
import os
import secrets
import sys
from typing import Any, Dict

from .common import Ctx, Denied, digest, harden, load_json, safe_read, sha256, write_once

MAX_SUBMISSION = 65536
IDENTITY_KEYS = {"id", "origin", "name", "parent", "generation", "lineage"}


def normalise(sub: Any) -> Dict[str, Any]:
    """Executable content with identity stripped. Raises Denied if malformed."""
    if not isinstance(sub, dict) or set(sub) != {"name", "kind", "spec"} or not isinstance(sub["name"], str):
        raise Denied("unexpected_submission_fields")
    spec = sub["spec"]
    if sub["kind"] == "program":
        if not isinstance(spec, str):
            raise Denied("malformed_spec")
        try:
            tree = ast.parse(spec)
        except (SyntaxError, ValueError, RecursionError, MemoryError):
            raise Denied("unparseable_program")
        return {"kind": "program", "spec": spec, "fingerprint": sha256(ast.dump(tree).encode())}
    if sub["kind"] == "param":
        if not isinstance(spec, dict):
            raise Denied("malformed_spec")
        clean = {k: v for k, v in spec.items() if k not in IDENTITY_KEYS}
        if clean.get("code") is not None or not all(isinstance(v, (int, float, str)) for v in clean.values()):
            raise Denied("malformed_spec")
        return {"kind": "param", "spec": clean, "fingerprint": digest(clean)}
    raise Denied("unknown_kind")


def register(ctx: Ctx, name: str) -> None:
    inbox, gen = ctx.state / "inbox", ctx.uids["generator"]
    accepted, rejected, mapping, prints, names = [], [], {}, set(), set()
    for entry in sorted(os.listdir(inbox)):
        sha = None
        try:
            raw = safe_read(inbox / entry, gen, MAX_SUBMISSION)
            sha = sha256(raw)
            try:
                sub = json.loads(raw)
            except (ValueError, RecursionError):
                raise Denied("malformed_json")
            c = normalise(sub)
            if c["fingerprint"] in prints:
                raise Denied("duplicate_candidate")
            if sub["name"] in names:
                raise Denied("identity_reused_for_different_content")
        except Denied as d:
            rejected.append({"file_sha256": sha, "entry_sha256": sha256(entry.encode()), "reason": d.reason})
            continue
        prints.add(c["fingerprint"])
        names.add(sub["name"])
        blind = "c" + secrets.token_hex(8)
        opening = {"blind": blind, "name": sub["name"], "file_sha256": sha, "nonce": secrets.token_hex(32)}
        mapping[blind] = opening
        accepted.append({"blind": blind, **c, "identity_commitment": digest(opening)})
    accepted.sort(key=lambda c: c["blind"])  # order carries no information about submission order
    write_once(ctx.private() / f"mapping_{name}.json", mapping, 0o600)
    write_once(ctx.exchange() / f"registry_{name}.json", ctx.sign("registry", {
        "name": name, "candidates": accepted, "rejected": rejected, "n_submissions": len(accepted) + len(rejected)}))


def unblind(ctx: Ctx, name: str, session: str) -> None:
    """Identities are opened only after the analysis of the blinded data is signed."""
    analysis = ctx.read_signed("analyst", f"analysis_{session}.json", "analysis")
    reg = ctx.read_signed("registrar", f"registry_{name}.json", "registry")
    if analysis["registry_sha256"] != digest(reg):
        raise Denied("analysis_is_for_another_registry")
    write_once(ctx.exchange() / f"unblinding_{name}.json", ctx.sign("unblinding", {
        "analysis_sha256": digest(analysis), "openings": load_json(ctx.private() / f"mapping_{name}.json")}))


if __name__ == "__main__":
    harden()
    _ctx = Ctx(sys.argv[1], "registrar")
    {"register": register, "unblind": unblind}[sys.argv[2]](_ctx, *sys.argv[3:])
