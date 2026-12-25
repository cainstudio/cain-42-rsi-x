#!/usr/bin/env python3
"""Validate claim registry and evidence manifest bindings.

Rules enforced:
- every claim has repo, commit, artifact_path, artifact_sha256, verification_result, verification_level
- the artifact at the declared Git commit exists and its SHA256 matches
- verification_level is one of L0-L5 (no jumps encoded by policy; levels must be declared)
- no dashboard-only numbers: manifest verification numbers must come from real result files
"""
from __future__ import annotations
import json, hashlib, re, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
REPO = "https://github.com/cainstudio/cain-42-rsi-x"
SHA40 = re.compile(r"[0-9a-f]{40}")

def sha(p: Path): return hashlib.sha256(p.read_bytes()).hexdigest()

def load(rel): return json.loads((root/rel).read_text())

def pinned_sha(repo, commit, path):
    if repo != REPO:
        raise ValueError("repository has no configured local object store")
    if not isinstance(commit, str) or not SHA40.fullmatch(commit):
        raise ValueError("invalid commit ID")
    if not isinstance(path, str) or any(c in path for c in ("\0", "\n", "\\")) or any(
        part in ("", ".", "..") for part in path.split("/")
    ):
        raise ValueError("invalid repository-relative artifact path")
    try:
        git = ["git", "--no-replace-objects", "-C", str(root), "cat-file"]
        kind = subprocess.run([*git, "-t", commit], check=True, capture_output=True, timeout=10).stdout
        if kind != b"commit\n":
            raise ValueError("pin does not identify a commit")
        blob = subprocess.run([*git, "blob", f"{commit}:{path}"], check=True, capture_output=True, timeout=10).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError(f"artifact unavailable at {commit}:{path}; use a clone with full history") from exc
    return hashlib.sha256(blob).hexdigest()

def main():
    reg = load('evidence/claim_registry.json')
    manifest = load('evidence/investor_evidence_manifest.json')
    errors = []
    checks = []
    def ok(name, cond, detail=""):
        checks.append({"name":name,"ok":bool(cond),"detail":detail})
        if not cond: errors.append(f"{name}: {detail}")

    allowed_levels = {"L0","L1","L2","L3","L4","L5"}
    required = ["repo","commit","artifact_path","artifact_sha256","verification_result","verification_level"]
    seen_ids = set()
    for c in reg.get('claims',[]):
        cid = c.get('claim_id','<missing>')
        ok(f"{cid}.unique", cid not in seen_ids, f"duplicate claim_id {cid}")
        seen_ids.add(cid)
        for f in required:
            ok(f"{cid}.{f}.present", f in c and c[f] not in (None,""), f"missing {f}")
        ok(f"{cid}.level.valid", c.get('verification_level') in allowed_levels, c.get('verification_level'))
        commit = c.get('commit','')
        ok(f"{cid}.commit.sha40", bool(SHA40.fullmatch(str(commit))), f"commit must be 40-hex sha: {commit}")
        repo = c.get('repo','')
        ok(f"{cid}.repo.configured", repo == REPO, repo)
        expected = c.get('artifact_sha256')
        try:
            actual = pinned_sha(repo, commit, c.get('artifact_path'))
        except ValueError as exc:
            ok(f"{cid}.artifact.pin", False, str(exc))
        else:
            ok(f"{cid}.artifact.pin", actual == expected, f"expected={expected} actual={actual}")
        # no level jump heuristic: L4/L5 require auditor/replication status not NOT_PERFORMED/NOT_ESTABLISHED? keep simple
        if c.get('verification_level') in {"L4","L5"}:
            ok(f"{cid}.high_level_has_support", c.get('claim_status') not in {"NOT_PERFORMED","NOT_ESTABLISHED"}, "L4/L5 cannot be NOT_PERFORMED/NOT_ESTABLISHED")

    # manifest bindings
    for name, item in manifest.get('evidence',{}).items():
        try:
            actual = pinned_sha(REPO, item.get("commit"), item.get("artifact_path"))
        except ValueError as exc:
            ok(f"manifest.{name}.pin", False, str(exc))
            continue
        ok(f"manifest.{name}.pin", actual == item["artifact_sha256"],
           f"expected={item['artifact_sha256']} actual={actual}")
        p = root/item['artifact_path']
        ok(f"manifest.{name}.exists", p.exists(), item['artifact_path'])
        if p.exists():
            ok(f"manifest.{name}.sha256", sha(p)==item['artifact_sha256'])

    # manifest numbers must match source verification file
    vr = load(manifest['verification']['offline_verifier']['artifact_path'])
    ok('manifest.verifier.checks_match', manifest['verification']['offline_verifier']['checks'] == vr['offline_verifier']['n_checks'])
    ok('manifest.tamper.cases_match', manifest['verification']['tamper_suite']['cases_total'] == sum(1 for k in vr['tamper_tests'] if k.startswith('tamper_')))

    result = {"ok": len(errors)==0, "n_checks": len(checks), "n_errors": len(errors), "errors": errors}
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['ok'] else 1)

if __name__ == '__main__':
    main()
