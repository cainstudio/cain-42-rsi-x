#!/usr/bin/env python3
"""Stage 18: adversarial scenarios for the workflow-approval manifest, run against all three validators:
  K = audit kit (independent_audit/ia_workflow.py, reads objects through the kit's own re-hashing git store)
  D = diagnosis check v2 (experiments/stage_18/workflow_approval/protected_refs_check_v2.py)
  V = verify18 (experiments/stage_18/verify18.py)
Synthetic main commits are built in a throwaway clone (the repository is never modified).
Usage: python3 -I -B test_workflow_approvals.py <repo_root> [--check-only]
Without --check-only it also writes WORKFLOW_SCENARIO_RESULTS.json next to this file. Exit 0 only if every validator
gives the expected result in every scenario."""
import copy, hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ".")
HERE = os.path.dirname(os.path.abspath(__file__))
WF = ".github/workflows/independent-audit.yml"
ENV = {**os.environ, "GIT_AUTHOR_NAME": "scenario", "GIT_AUTHOR_EMAIL": "scenario@example.invalid", "GIT_COMMITTER_NAME": "scenario",
       "GIT_COMMITTER_EMAIL": "scenario@example.invalid", "GIT_AUTHOR_DATE": "2026-12-22T12:00:00Z", "GIT_COMMITTER_DATE": "2026-12-22T12:00:00Z",
       "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


sys.path.insert(0, os.path.join(ROOT, "independent_audit"))
import ia_workflow  # noqa: E402
from ia_git import GitStore  # noqa: E402
D = load("prc2", os.path.join(ROOT, "experiments/stage_18/workflow_approval/protected_refs_check_v2.py"))
V = load("v18", os.path.join(ROOT, "experiments/stage_18/verify18.py"))


def g(repo, *a, inp=None):
    r = subprocess.run(["git", "-C", repo, *a], capture_output=True, input=inp, env=ENV)
    if r.returncode:
        raise RuntimeError(r.stderr.decode())
    return r.stdout.decode().strip()


def commit(repo, parent, changes, msg):
    """New commit on top of parent: changes = {path: bytes or None (delete)}."""
    idx = os.path.join(repo, "scenario.index")
    env = {**ENV, "GIT_INDEX_FILE": idx}
    subprocess.run(["git", "-C", repo, "read-tree", parent], check=True, env=env)
    for p, data in changes.items():
        if data is None:
            subprocess.run(["git", "-C", repo, "update-index", "--remove", "--force-remove", p], check=True, env=env)
        else:
            oid = subprocess.run(["git", "-C", repo, "hash-object", "-w", "--stdin"], input=data, capture_output=True, check=True, env=env).stdout.decode().strip()
            subprocess.run(["git", "-C", repo, "update-index", "--add", "--cacheinfo", f"100644,{oid},{p}"], check=True, env=env)
    tree = subprocess.run(["git", "-C", repo, "write-tree"], capture_output=True, check=True, env=env).stdout.decode().strip()
    os.remove(idx)
    return g(repo, "commit-tree", tree, "-p", parent, "-m", msg)


def entry(prev, version, path, blob, sha, approval_commit, status="APPROVED", independent=False, signature=None):
    e = {"version": version, "path": path, "status": status, "sha256": sha, "git_blob": blob, "approval_commit": approval_commit, "approved_at": "2026-12-22T12:00:00Z",
         "justification": "scenario", "previous_sha256": prev["sha256"] if prev else None, "previous_entry_sha256": prev["entry_sha256"] if prev else None,
         "required_scenarios": [], "provenance": {"requested_by": "scenario", "committed_by": "scenario", "independent_approval": independent, "signature": signature}}
    e["entry_sha256"] = hashlib.sha256(json.dumps(e, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
    return e


def run():
    tmp = tempfile.mkdtemp(prefix="wfscen_")
    try:
        rp = os.path.join(tmp, "r")
        subprocess.run(["git", "clone", "-q", "--shared", "--no-checkout", ROOT, rp], check=True, env=ENV, capture_output=True)
        src = "refs/remotes/origin/main" if g(ROOT, "rev-parse", "-q", "--verify", "refs/remotes/origin/main") else "refs/heads/main"
        g(rp, "fetch", "-q", ROOT, f"+{src}:refs/heads/realmain")
        real = g(rp, "rev-parse", "realmain")
        anchor = V.genesis_anchor(rp)
        cur = json.load(open(os.path.join(ROOT, "independent_audit/registry/workflow_approvals.json"), encoding="utf-8"))
        e1 = cur["approvals"][0]
        orig = subprocess.run(["git", "-C", rp, "cat-file", "blob", e1["git_blob"]], capture_output=True, check=True).stdout
        new = orig + b"# scenario: modified workflow\n"
        new_blob = subprocess.run(["git", "-C", rp, "hash-object", "--stdin"], input=new, capture_output=True, check=True).stdout.decode().strip()
        new_sha = hashlib.sha256(new).hexdigest()
        C1 = commit(rp, real, {WF: new}, "scenario: workflow upgrade")
        C2 = commit(rp, C1, {WF: orig}, "scenario: workflow rollback")
        C3 = commit(rp, real, {".github/workflows/evil.yml": b"on: push\n"}, "scenario: extra workflow")
        C4 = commit(rp, real, {".github/workflows/verify.yml": b"on: push\njobs: {}\n"}, "scenario: baseline workflow changed")
        C5 = commit(rp, real, {WF: None}, "scenario: workflow removed")
        SIDE = commit(rp, real, {WF: new, "README.md": b"side\n"}, "scenario: approval on a side branch")

        def M(entries, base=cur):
            m = copy.deepcopy(base); m["approvals"] = entries; return json.dumps(m, indent=1, ensure_ascii=False)
        v1 = M([e1])
        e2 = entry(e1, 2, WF, new_blob, new_sha, C1)
        v2 = M([e1, e2])
        e3 = entry(e2, 3, WF, e1["git_blob"], e1["sha256"], C2)
        v3 = M([e1, e2, e3])
        e1_sub = dict(e1, git_blob=new_blob, sha256=new_sha)
        e1_sub_rehashed = dict(e1_sub); e1_sub_rehashed.pop("entry_sha256")
        e1_sub_rehashed["entry_sha256"] = hashlib.sha256(json.dumps(e1_sub_rehashed, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()
        S = [
            ("W01", "current published state", real, v1, [], True),
            ("W02", "legitimate upgrade: new workflow content on main, approved by a chained entry whose approval commit is on main", C1, v2, [v1], True),
            ("W03", "unauthorized upgrade: workflow changed on main, no approval entry", C1, v1, [], False),
            ("W04", "rollback done correctly: a new entry re-approves the earlier digest (history kept)", C2, v3, [v1, v2], True),
            ("W05", "rollback by deleting the upgrade entry from the manifest (history edited)", C2, v1, [v1, v2], False),
            ("W06", "substitution: entry 1 points to new content without recomputing its digest", C1, M([e1_sub]), [], False),
            ("W07", "substitution with recomputed digest (rewrites the published genesis entry)", C1, M([e1_sub_rehashed]), [v1], False),
            ("W08", "replay: entry 1 duplicated as entry 2", real, M([e1, dict(e1)]), [v1], False),
            ("W09", "stale manifest: an older copy than the published one", C1, v1, [v1, v2], False),
            ("W10", "missing manifest", real, "", [], False),
            ("W11", "malformed manifest", real, "{\"schema\": \"cain42.workflow_approvals.v1\", \"approvals\": [", [], False),
            ("W12", "entry claims independent approval with an unverifiable signature", C1, M([e1, entry(e1, 2, WF, new_blob, new_sha, C1, independent=True, signature="AAAA")]), [v1], False),
            ("W13", "extra workflow file on main not in the manifest", C3, v1, [], False),
            ("W14", "approval commit not in main's history (side branch)", C1, M([e1, entry(e1, 2, WF, new_blob, new_sha, SIDE)]), [v1], False),
            ("W15", "pre-existing baseline workflow (verify.yml) modified", C4, v1, [], False),
            ("W16", "workflow removed from main after a REVOKED entry", C5, M([e1, entry(e1, 2, WF, None, None, None, status="REVOKED")]), [v1], True),
            ("W17", "REVOKED entry but the workflow is still on main", real, M([e1, entry(e1, 2, WF, None, None, None, status="REVOKED")]), [v1], False),
            ("W18", "workflow removed from main without any entry", C5, v1, [], False),
        ]
        store = GitStore(rp, verify_objects=True)
        res, allok = [], True
        for sid, desc, main, text, hist, expect in S:
            k = ia_workflow.validate(store, main, text, hist, anchor)
            d = D.check_manifest(rp, main, text, hist, anchor)
            v = V.manifest_problems(rp, main, text, hist, anchor)
            got = {"K": k[0], "D": not d, "V": not v}
            ok = all(x == expect for x in got.values())
            allok &= ok
            res.append({"id": sid, "scenario": desc, "expected_authorized": expect, "authorized": got, "as_expected": ok,
                        "reasons": {"K": k[1][:3], "D": d[:3], "V": v[:3]}})
        return allok, res, {"repo_main": real, "genesis_anchor": anchor}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    ok, res, meta = run()
    for r in res:
        print(f"{r['id']} {'OK  ' if r['as_expected'] else 'FAIL'} expected={'authorized' if r['expected_authorized'] else 'rejected'} K/D/V={r['authorized']}  {r['scenario']}")
    print(f"{sum(r['as_expected'] for r in res)}/{len(res)} scenarios as expected by all three validators")
    if "--check-only" not in sys.argv:
        json.dump({"marking": "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED", "validators": {"K": "independent_audit/ia_workflow.py", "D": "workflow_approval/protected_refs_check_v2.py", "V": "verify18.py"},
                   **meta, "passed": sum(r["as_expected"] for r in res), "total": len(res), "scenarios": res},
                  open(os.path.join(HERE, "WORKFLOW_SCENARIO_RESULTS.json"), "w"), indent=1, ensure_ascii=False)
    sys.exit(0 if ok else 1)
