#!/usr/bin/env python3
"""Stage 17 Phase 3: corrected replacement for one assertion of the rev5 verifier.

The published rev5 verifier (experiments/stage_15_proposal/rev5_handoff/verify15_rev5.py, line 184, unchanged) asserts
    remote: main unchanged (7a138be)   ==   heads["main"] == "7a138be..."
That tests the *current identity* of a living branch. Any legitimate later documentation commit on main makes it fail.

This check separates four cases:
  1. immutable history: review branches must equal their pinned commits exactly (unchanged from rev5);
  2. expected main change: main still descends from 7a138be and only allow-listed documentation paths changed;
  3. unexpected change: main history rewritten, or any non-documentation path changed, or a review branch moved;
  4. docs-only update that alters the public status: rejected by a content check.

Usage: python3 -I -B protected_refs_check.py <repo> [--heads FILE.json]   (default: git ls-remote origin)
Standard library + git. Exit 0 only if PASS.
"""
import fnmatch, json, subprocess, sys
sys.dont_write_bytecode = True

MAIN_BASE = "7a138bed36880f92a1f70f0ff16bd1a6be408a74"
PROTECTED = {"campaign-governed-rsi-stage15-rev5-handoff-2026-12-22": "e96baed1957b8867a09781d3c510ecd1bcb1f74b",
             "campaign-governed-rsi-stage15-rev4-review-2026-12-22": "884c80cf8c3eda6ea85860d928e393a90295d89d",
             "campaign-governed-rsi-stage15-review-2026-12-21": "111107e78ef323bd7726e0e29b871917e8608242",
             "campaign-governed-rsi-stage14-2026-12-21": "171aca5dc2006e7901f456578753026236a63076"}
DOC_ALLOW = ["README.md", "EVIDENCE_INDEX.md", "investors/*.md", "verification/SHA256SUMS.txt"]
# Non-documentation files allowed on main only with this exact content (git blob id): the README audit-badge workflow.
PINNED_EXTRA = {".github/workflows/independent-audit.yml": "fb35c5b006a3b2422af5d53e3391f0aa9d3da354"}
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED"
STATUS_FILES = ["README.md", "investors/README.md"]


def git(repo, *a):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True)


def evaluate(repo, heads, main_base=MAIN_BASE, protected=PROTECTED, pinned_extra=PINNED_EXTRA):
    checks, cls = [], []

    def chk(name, ok, detail=None):
        checks.append({"check": name, "pass": bool(ok), **({"detail": detail} if detail is not None and not ok else {})})
        return ok
    for b, c in protected.items():
        if not chk(f"protected branch {b} equals pinned {c[:7]}", heads.get(b) == c, heads.get(b)):
            cls.append("PROTECTED_BRANCH_CHANGED")
    main = heads.get("main")
    if not chk("main exists on the remote", bool(main)):
        return {"result": "FAIL", "classification": cls + ["MAIN_MISSING"], "checks": checks}
    have = git(repo, "cat-file", "-e", main + "^{commit}").returncode == 0
    if not chk("current main commit is present locally (fetch all branches first)", have, main):
        return {"result": "FAIL", "classification": cls + ["MAIN_NOT_FETCHED"], "checks": checks}
    anc = git(repo, "merge-base", "--is-ancestor", main_base, main).returncode == 0
    if not chk(f"main still descends from {main_base[:7]} (history not rewritten)", anc, main):
        cls.append("HISTORY_REWRITTEN")
        return {"result": "FAIL", "classification": cls, "checks": checks}
    changed = [l for l in git(repo, "diff", "--name-only", main_base, main).stdout.splitlines() if l]
    blob = lambda p: git(repo, "rev-parse", "-q", "--verify", f"{main}:{p}").stdout.strip()
    bad = [p for p in changed if not any(fnmatch.fnmatchcase(p, g) for g in DOC_ALLOW) and not (p in pinned_extra and blob(p) == pinned_extra[p])]
    if not chk("every path changed on main since the base is on the documentation allow-list, or is a pinned-content file with exactly its pinned blob", not bad, bad):
        cls.append("UNEXPECTED_MAIN_CHANGE")
    for f in STATUS_FILES:
        r = git(repo, "show", f"{main}:{f}")
        ok = r.returncode == 0 and STATUS in r.stdout
        if not chk(f"main:{f} carries the exact public status line", ok, "missing file" if r.returncode else "status line absent or altered"):
            cls.append("STATUS_CHANGED")
    if not cls:
        cls.append("MAIN_UNCHANGED" if main == main_base else "MAIN_DOCS_ONLY_UPDATE")
    return {"result": "PASS" if all(c["pass"] for c in checks) else "FAIL", "classification": sorted(set(cls)), "main": main,
            "main_paths_changed_since_base": changed, "checks": checks}


def original_assertion(heads, main_base=MAIN_BASE):
    """The rev5 assertion, reproduced verbatim in logic for comparison."""
    return heads.get("main") == main_base


if __name__ == "__main__":
    repo = sys.argv[1] if len(sys.argv) > 1 else "."
    if "--heads" in sys.argv:
        heads = json.load(open(sys.argv[sys.argv.index("--heads") + 1]))
    else:
        heads = {l.split()[1].replace("refs/heads/", ""): l.split()[0] for l in git(repo, "ls-remote", "origin").stdout.splitlines() if "refs/heads/" in l}
    out = evaluate(repo, heads)
    out["original_rev5_assertion_main_equals_7a138be"] = original_assertion(heads)
    print(json.dumps(out, indent=1, ensure_ascii=False))
    sys.exit(0 if out["result"] == "PASS" else 1)
