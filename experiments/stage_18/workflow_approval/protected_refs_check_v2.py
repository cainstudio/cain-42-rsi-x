#!/usr/bin/env python3
"""Stage 18: v2 of the Stage 17 corrected protected-refs check (published v1: diagnosis branch a014527, unchanged).

Change from v1: the audit-badge workflow is no longer a pinned constant in this file. Workflow files on main are
accepted only as the workflow-approval manifest (independent_audit/registry/workflow_approvals.json) allows, and the
manifest itself is validated here by code written independently of the audit kit's and verify18's validators.

Usage: python3 -I -B protected_refs_check_v2.py <repo> [--manifest FILE] [--heads FILE.json]
Exit 0 only if PASS.
"""
import fnmatch, hashlib, json, os, subprocess, sys
sys.dont_write_bytecode = True

MAIN_BASE = "7a138bed36880f92a1f70f0ff16bd1a6be408a74"
PROTECTED = {"campaign-governed-rsi-stage15-rev5-handoff-2026-12-22": "e96baed1957b8867a09781d3c510ecd1bcb1f74b",
             "campaign-governed-rsi-stage15-rev4-review-2026-12-22": "884c80cf8c3eda6ea85860d928e393a90295d89d",
             "campaign-governed-rsi-stage15-review-2026-12-21": "111107e78ef323bd7726e0e29b871917e8608242",
             "campaign-governed-rsi-stage14-2026-12-21": "171aca5dc2006e7901f456578753026236a63076"}
DOC_ALLOW = ["README.md", "EVIDENCE_INDEX.md", "investors/*.md", "verification/SHA256SUMS.txt"]
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED"
STAGE17_HEAD = "dd2822cd455eafd53d36bf2e22943068df656682"   # genesis anchor source (historical, never changes)
MANIFEST_PATH = "independent_audit/registry/workflow_approvals.json"


def run(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True)


def blob_of(repo, commit, path):
    r = run(repo, "rev-parse", "-q", "--verify", f"{commit}:{path}")
    return r.stdout.strip() if r.returncode == 0 else None


def anchor_from_stage17(repo):
    t = run(repo, "show", f"{STAGE17_HEAD}:experiments/stage_17/verify17.py").stdout
    for line in t.splitlines():
        if line.startswith("PINNED_EXTRA"):
            return line.split('"')[3]
    return None


def check_manifest(repo, main, text, history, anchor):
    """Independent validator. Returns list of problems (empty = valid)."""
    errs = []
    try:
        doc = json.loads(text)
        entries = doc["approvals"]
        assert doc["schema"] == "cain42.workflow_approvals.v1" and isinstance(entries, list) and entries
    except Exception as e:
        return [f"manifest unusable: {type(e).__name__}"]
    last_digest = None
    for n, ent in enumerate(entries, start=1):
        if ent.get("version") != n:
            errs.append(f"v{n}: wrong version number {ent.get('version')}")
        stripped = dict(ent); stripped.pop("entry_sha256", None)
        digest = hashlib.sha256(json.dumps(stripped, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
        if digest != ent.get("entry_sha256"):
            errs.append(f"v{n}: digest mismatch")
        if ent.get("previous_entry_sha256") != last_digest:
            errs.append(f"v{n}: chain broken")
        last_digest = ent.get("entry_sha256")
        if ent.get("status") not in {"APPROVED", "REVOKED"}:
            errs.append(f"v{n}: bad status")
        pv = ent.get("provenance") or {}
        if pv.get("independent_approval") is not False or pv.get("signature") is not None:
            errs.append(f"v{n}: unverifiable independent approval/signature")
        if ent.get("status") == "APPROVED":
            c = ent.get("approval_commit") or ""
            if run(repo, "merge-base", "--is-ancestor", c, main).returncode != 0:
                errs.append(f"v{n}: approval commit not in main's history")
            else:
                b = blob_of(repo, c, ent.get("path", ""))
                if b != ent.get("git_blob"):
                    errs.append(f"v{n}: approval commit lacks the approved blob")
                else:
                    content = subprocess.run(["git", "-C", repo, "cat-file", "blob", b], capture_output=True).stdout
                    if hashlib.sha256(content).hexdigest() != ent.get("sha256"):
                        errs.append(f"v{n}: sha256 mismatch")
    if entries[0].get("git_blob") != anchor:
        errs.append("v1 is not the Stage 17 genesis anchor")
    for k, old in enumerate(history, start=1):
        try:
            prior = json.loads(old)["approvals"]
        except Exception:
            errs.append(f"history {k}: unreadable"); continue
        if entries[:len(prior)] != prior:
            errs.append(f"history {k}: rewritten (not a prefix)")
    latest = {}
    for ent in entries:
        latest[ent.get("path")] = ent
    names = [l for l in run(repo, "ls-tree", "--name-only", f"{main}:.github/workflows").stdout.splitlines() if l]
    base = doc.get("baseline_workflows", {})
    for name in names:
        p = ".github/workflows/" + name
        b = blob_of(repo, main, p)
        if p in latest:
            if latest[p].get("status") != "APPROVED" or b != latest[p].get("git_blob"):
                errs.append(f"{p}: content not approved")
        elif not (p in base.get("paths", []) and b == blob_of(repo, base.get("commit", ""), p)):
            errs.append(f"{p}: unapproved workflow")
    for p, ent in latest.items():
        if ent.get("status") == "APPROVED" and p[len(".github/workflows/"):] not in names:
            errs.append(f"{p}: approved but missing on main")
    return errs


def evaluate(repo, heads, manifest_text, history, anchor, main_base=MAIN_BASE, protected=PROTECTED):
    checks, cls = [], []

    def chk(name, ok, detail=None):
        checks.append({"check": name, "pass": bool(ok), **({"detail": detail} if detail is not None and not ok else {})}); return ok
    for b, c in protected.items():
        if not chk(f"protected branch {b} equals {c[:7]}", heads.get(b) == c, heads.get(b)):
            cls.append("PROTECTED_BRANCH_CHANGED")
    main = heads.get("main")
    if not chk("main present locally", bool(main) and run(repo, "cat-file", "-e", f"{main}^{{commit}}").returncode == 0, main):
        return {"result": "FAIL", "classification": cls + ["MAIN_NOT_AVAILABLE"], "checks": checks}
    if not chk(f"main descends from {main_base[:7]}", run(repo, "merge-base", "--is-ancestor", main_base, main).returncode == 0, main):
        return {"result": "FAIL", "classification": cls + ["HISTORY_REWRITTEN"], "checks": checks}
    changed = [l for l in run(repo, "diff", "--name-only", main_base, main).stdout.splitlines() if l]
    other = [p for p in changed if not any(fnmatch.fnmatchcase(p, g) for g in DOC_ALLOW) and not p.startswith(".github/workflows/")]
    if not chk("non-workflow changes on main are documentation only", not other, other):
        cls.append("UNEXPECTED_MAIN_CHANGE")
    errs = check_manifest(repo, main, manifest_text, history, anchor)
    if not chk("workflow files on main match the validated approval manifest", not errs, errs):
        cls.append("WORKFLOW_NOT_APPROVED")
    for f in ("README.md", "investors/README.md"):
        t = run(repo, "show", f"{main}:{f}")
        if not chk(f"main:{f} carries the exact status line", t.returncode == 0 and STATUS in t.stdout):
            cls.append("STATUS_CHANGED")
    if not cls:
        cls.append("MAIN_UNCHANGED" if main == main_base else "MAIN_DOCS_ONLY_UPDATE")
    return {"result": "PASS" if all(c["pass"] for c in checks) else "FAIL", "classification": sorted(set(cls)), "main": main, "checks": checks}


def manifest_history(repo, path=MANIFEST_PATH, ref="HEAD"):
    """Earlier committed versions of the manifest, oldest first, excluding the version at ref."""
    commits = [c for c in run(repo, "log", "--format=%H", "--reverse", ref, "--", path).stdout.split() if c]
    texts = [run(repo, "show", f"{c}:{path}").stdout for c in commits]
    cur = run(repo, "show", f"{ref}:{path}").stdout
    return [t for t in texts if t != cur] if texts else []


if __name__ == "__main__":
    repo = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "."
    mpath = sys.argv[sys.argv.index("--manifest") + 1] if "--manifest" in sys.argv else os.path.join(repo, MANIFEST_PATH)
    heads = json.load(open(sys.argv[sys.argv.index("--heads") + 1])) if "--heads" in sys.argv else \
        {l.split()[1].replace("refs/heads/", ""): l.split()[0] for l in run(repo, "ls-remote", "origin").stdout.splitlines() if "refs/heads/" in l}
    text = open(mpath, encoding="utf-8").read() if os.path.isfile(mpath) else ""
    out = evaluate(repo, heads, text, manifest_history(repo), anchor_from_stage17(repo))
    print(json.dumps(out, indent=1, ensure_ascii=False))
    sys.exit(0 if out["result"] == "PASS" else 1)
