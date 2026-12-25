#!/usr/bin/env python3
"""Validate claim registry and evidence manifest bindings.

Rules enforced:
- every claim has repo, commit, artifact_path, artifact_sha256, verification_result, verification_level
- artifact exists and sha256 matches
- verification_level is one of L0-L5 (no jumps encoded by policy; levels must be declared)
- no dashboard-only numbers: manifest verification numbers must come from real result files
"""
from __future__ import annotations
import json, hashlib, re, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]

def sha(p: Path): return hashlib.sha256(p.read_bytes()).hexdigest()

def load(rel): return json.loads((root/rel).read_text())

def revision_digest(commit, path):
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit):
        return None
    if not isinstance(path, str) or Path(path).is_absolute() or ".." in Path(path).parts:
        return None
    obj = f"{commit}:{path}"
    kind = subprocess.run(["git", "cat-file", "-t", obj], cwd=root, capture_output=True)
    if kind.returncode or kind.stdout != b"blob\n":
        return None
    blob = subprocess.run(["git", "cat-file", "blob", obj], cwd=root, capture_output=True)
    return None if blob.returncode else hashlib.sha256(blob.stdout).hexdigest()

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
    sha40 = re.compile(r'^[0-9a-f]{40}$')
    seen_ids = set()
    for c in reg.get('claims',[]):
        cid = c.get('claim_id','<missing>')
        ok(f"{cid}.unique", cid not in seen_ids, f"duplicate claim_id {cid}")
        seen_ids.add(cid)
        for f in required:
            ok(f"{cid}.{f}.present", f in c and c[f] not in (None,""), f"missing {f}")
        ok(f"{cid}.level.valid", c.get('verification_level') in allowed_levels, c.get('verification_level'))
        commit = c.get('commit','')
        ok(f"{cid}.commit.sha40", bool(sha40.fullmatch(str(commit))), f"commit must be 40-hex sha: {commit}")
        repo = c.get('repo','')
        ok(f"{cid}.repo.format", isinstance(repo,str) and repo.startswith('https://github.com/'), repo)
        ap = c.get('artifact_path')
        if ap:
            digest = revision_digest(commit, ap)
            ok(f"{cid}.artifact.exists", digest is not None, f"{commit}:{ap}")
            ok(f"{cid}.artifact.sha256", digest is not None and digest == c.get('artifact_sha256'))
        # no level jump heuristic: L4/L5 require auditor/replication status not NOT_PERFORMED/NOT_ESTABLISHED? keep simple
        if c.get('verification_level') in {"L4","L5"}:
            ok(f"{cid}.high_level_has_support", c.get('claim_status') not in {"NOT_PERFORMED","NOT_ESTABLISHED"}, "L4/L5 cannot be NOT_PERFORMED/NOT_ESTABLISHED")

    # manifest bindings
    for name, item in manifest.get('evidence',{}).items():
        digest = revision_digest(item.get('commit'), item['artifact_path'])
        ok(f"manifest.{name}.exists", digest is not None, item['artifact_path'])
        ok(f"manifest.{name}.sha256", digest is not None and digest == item['artifact_sha256'])

    # manifest numbers must match source verification file
    vr = load(manifest['verification']['offline_verifier']['artifact_path'])
    ok('manifest.verifier.checks_match', manifest['verification']['offline_verifier']['checks'] == vr['offline_verifier']['n_checks'])
    ok('manifest.tamper.cases_match', manifest['verification']['tamper_suite']['cases_total'] == sum(1 for k in vr['tamper_tests'] if k.startswith('tamper_')))

    result = {"ok": len(errors)==0, "n_checks": len(checks), "n_errors": len(errors), "errors": errors}
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['ok'] else 1)

if __name__ == '__main__':
    main()
