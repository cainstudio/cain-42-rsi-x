#!/usr/bin/env python3
"""Validate claim registry and evidence manifest bindings.

Rules enforced:
- every claim has repo, commit, artifact_path, artifact_sha256, verification_result, verification_level
- artifact exists and sha256 matches
- verification_level is one of L0-L5 (no jumps encoded by policy; levels must be declared)
- no dashboard-only numbers: manifest verification numbers must come from real result files
- every cited commit exists, belongs to this branch's history, and contains the artifact with the stated SHA-256
- the Stage 20 evidence inventory is complete, unmodified, and does not claim more than it can support
Needs a clone with full history: a commit that cannot be read is an error, not a skip.
"""
from __future__ import annotations
import json, hashlib, re, subprocess, sys, tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]

def sha(p: Path): return hashlib.sha256(p.read_bytes()).hexdigest()

def load(rel): return json.loads((root/rel).read_text())

SHA40 = re.compile(r"[0-9a-f]{40}")
STAGE20 = "evidence/rsix/stage20"
CLASSES = {"IMPLEMENTED", "TESTED", "VERIFIED LOCALLY", "CLEAN-CHECKOUT VERIFIED", "PUBLISHED", "CI-CONFIRMED",
           "INDEPENDENTLY AUDITED", "SCIENTIFICALLY REPLICATED", "PARTIAL", "NOT ESTABLISHED", "NOT PERFORMED", "NOT INTEGRATED"}
FIELDS = {"path", "type", "sha256", "commit", "increment", "source", "evidence_date", "verification_method",
          "verification_result", "publication_status", "classification", "claim", "limitations"}

def git(*args, cwd=None):
    return subprocess.run(["git", "--no-replace-objects", "-C", str(cwd or root), *args], check=True,
                          capture_output=True, timeout=60).stdout

def is_ancestor(commit, of="HEAD"):
    try:
        git("merge-base", "--is-ancestor", commit, of)
        return True
    except subprocess.SubprocessError:
        return False

def pin_error(commit, path, expected):
    """None when `path` at `commit`, an ancestor of HEAD, has the expected SHA-256."""
    if not isinstance(commit, str) or not SHA40.fullmatch(commit):
        return f"not a full commit id: {commit}"
    if not isinstance(path, str) or path.startswith("/") or any(p in ("", ".", "..") for p in path.split("/")):
        return f"invalid path: {path}"
    if not is_ancestor(commit):
        return f"commit does not exist in this branch's history: {commit}"
    try:
        actual = hashlib.sha256(git("cat-file", "blob", f"{commit}:{path}")).hexdigest()
    except subprocess.SubprocessError:
        return f"{path} does not exist at {commit}"
    return None if actual == expected else f"{path} at {commit}: expected={expected} actual={actual}"

def check_checkpoint(cp, ok):
    """The bundle holds the named commit, the patch rebuilds its tree, and it is not merged here."""
    ok("stage20.checkpoint.marked_not_integrated", cp["integrated"] is False)
    ok("stage20.checkpoint.not_an_ancestor", not is_ancestor(cp["commit"]), "checkpoint is in this branch's history")
    try:
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", str(root), tmp], check=True, capture_output=True, timeout=120)
            git("fetch", "-q", str(root/cp["bundle"]), f"{cp['ref']}:refs/heads/checkpoint-review", cwd=tmp)
            tip = git("rev-parse", "refs/heads/checkpoint-review", cwd=tmp).decode().strip()
            ok("stage20.checkpoint.bundle_tip", tip == cp["commit"], tip)
            ok("stage20.checkpoint.base", git("merge-base", tip, "HEAD", cwd=tmp).decode().strip() == cp["base"])
            git("read-tree", cp["base"], cwd=tmp)
            git("apply", "--cached", "--whitespace=nowarn", str(root/cp["patch"]), cwd=tmp)
            ok("stage20.checkpoint.patch_rebuilds_tree", git("write-tree", cwd=tmp) == git("rev-parse", f"{tip}^{{tree}}", cwd=tmp))
            names = git("diff", "--name-only", "--no-renames", cp["base"], tip, cwd=tmp).decode().split()
            ok("stage20.checkpoint.changed_files_complete", names == [f["path"] for f in cp["changed_files"]])
            for f in cp["changed_files"]:
                ok(f"stage20.checkpoint.blob.{f['path']}", git("rev-parse", f"{tip}:{f['path']}", cwd=tmp).decode().strip() == f["blob"])
    except subprocess.SubprocessError as exc:
        ok("stage20.checkpoint.readable", False, f"{exc} {getattr(exc, 'stderr', b'') or b''}")

def check_stage20(ok):
    try:
        inv = load(f"{STAGE20}/evidence_inventory.json")
        artifacts, base, head = inv["artifacts"], inv["published_range"]["base"], inv["published_range"]["head"]
        ok("stage20.schema", inv["schema"] == "rsix.stage20_evidence_inventory.v1")
        ok("stage20.count", inv["artifact_count"] == len(artifacts))
        bounds = inv["claim_boundaries"]
        ok("stage20.boundaries", all(bounds[k] == "NOT ESTABLISHED" for k in ("AGI", "Scientific RSI", "Level E"))
           and bounds["independent_scientific_replications"] == 0
           and bounds["independent_security_audit_of_this_increment"] == "NOT PERFORMED")
        seen = set()
        for a in artifacts:
            path = a.get("path")
            name = f"stage20.{path}"
            missing = FIELDS - a.keys()
            ok(f"{name}.fields", not missing, f"missing {sorted(missing)}")
            if missing:
                continue
            key = (path, a["commit"])
            ok(f"{name}.unique", key not in seen); seen.add(key)
            classes = set(a["classification"])
            ok(f"{name}.classification", classes and classes <= CLASSES, sorted(classes - CLASSES))
            ok(f"{name}.no_external_assurance_claimed", not classes & {"INDEPENDENTLY AUDITED", "SCIENTIFICALLY REPLICATED"})
            ok(f"{name}.partial_has_limits", "PARTIAL" not in classes or a["limitations"])
            if "CI-CONFIRMED" in classes:
                ci = a.get("ci") or {}
                ok(f"{name}.ci", bool(ci.get("runs")) and is_ancestor(a["commit"], str(ci.get("head_sha"))), "CI run is not for a commit that contains this artifact")
            if a["commit"] is None:
                p = root/path
                ok(f"{name}.location", path.startswith(f"{STAGE20}/") and ".." not in path.split("/"))
                ok(f"{name}.sha256", p.is_file() and not p.is_symlink() and sha(p) == a["sha256"], "missing or modified")
                if "/stage20.24-checkpoint/" in path:
                    ok(f"{name}.not_integrated", "NOT INTEGRATED" in classes and "NOT INTEGRATED" in a["publication_status"]
                       and a.get("checkpoint_commit") == inv["checkpoint"]["commit"])
            else:
                error = pin_error(a["commit"], path, a["sha256"])
                ok(f"{name}.pin", error is None, error)
        # each range counts only pins inside it: a later pin of the same file must not hide a missing earlier one
        older = {c for c in {c for _, c in seen if c} if is_ancestor(c, head)}
        published = set(git("diff", "--name-only", base, head).decode().split())
        pinned = {p for p, c in seen if c in older}
        ok("stage20.covers_published_changes", published <= pinned, sorted(published - pinned))
        for stage, start in (("stage20_31_code", head), ("stage20_32_code", inv["stage20_31_code"]["commit"]), ("stage20_33_code", inv["stage20_32_code"]["commit"]), ("stage20_33m_code", inv["stage20_33_code"]["commit"]), ("stage20_34_code", inv["stage20_33m_code"]["commit"])):
            code = inv[stage]
            changed = set(git("diff", "--name-only", "--diff-filter=AM", start, code["commit"], "--", *code["paths"]).decode().split())
            pinned = {p for p, c in seen if c == code["commit"]}
            ok(f"stage20.covers_{stage}", bool(changed) and changed <= pinned, sorted(changed - pinned))
        skip = {f"{STAGE20}/evidence_inventory.json", f"{STAGE20}/STAGE20_27_PUBLICATION_REPORT.md"}
        files = {p.relative_to(root).as_posix() for p in (root/STAGE20).rglob("*") if p.is_file() and "__pycache__" not in p.parts}
        ok("stage20.covers_release_files", files - skip == {p for p, c in seen if c is None}, sorted((files - skip) ^ {p for p, c in seen if c is None}))
        check_checkpoint(inv["checkpoint"], ok)
    except (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError) as exc:
        ok("stage20.readable", False, f"{type(exc).__name__}: {exc}")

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
    import re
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
        error = pin_error(commit, c.get('artifact_path'), c.get('artifact_sha256'))
        ok(f"{cid}.artifact.pin", error is None, error)
        # no level jump heuristic: L4/L5 require auditor/replication status not NOT_PERFORMED/NOT_ESTABLISHED? keep simple
        if c.get('verification_level') in {"L4","L5"}:
            ok(f"{cid}.high_level_has_support", c.get('claim_status') not in {"NOT_PERFORMED","NOT_ESTABLISHED"}, "L4/L5 cannot be NOT_PERFORMED/NOT_ESTABLISHED")

    # manifest bindings
    for name, item in manifest.get('evidence',{}).items():
        p = root/item['artifact_path']
        ok(f"manifest.{name}.exists", p.exists(), item['artifact_path'])
        if p.exists():
            ok(f"manifest.{name}.sha256", sha(p)==item['artifact_sha256'])
        # "SAME_COMMIT": the file is published together with the manifest that names it
        if item.get('commit') != "SAME_COMMIT":
            error = pin_error(item.get('commit'), item['artifact_path'], item['artifact_sha256'])
            ok(f"manifest.{name}.pin", error is None, error)

    # manifest numbers must match source verification file
    vr = load(manifest['verification']['offline_verifier']['artifact_path'])
    ok('manifest.verifier.checks_match', manifest['verification']['offline_verifier']['checks'] == vr['offline_verifier']['n_checks'])
    ok('manifest.tamper.cases_match', manifest['verification']['tamper_suite']['cases_total'] == sum(1 for k in vr['tamper_tests'] if k.startswith('tamper_')))

    check_stage20(ok)

    result = {"ok": len(errors)==0, "n_checks": len(checks), "n_errors": len(errors), "errors": errors}
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['ok'] else 1)

if __name__ == '__main__':
    main()
