#!/usr/bin/env python3
"""Publisher self-test against local bare repositories (no network):
  1. normal push                       -> PUBLISH_OK.json, no FAILED marker
  2. remote rejects push (hook)        -> PUBLISH_FAILED.json, NO OK marker
  3. remote does not exist             -> PUBLISH_FAILED.json, NO OK marker
  4. expected artifact not committed   -> PUBLISH_FAILED.json, NO OK marker, nothing pushed
  5. push to main without --allow-main -> refused
  6. stale OK marker from earlier run + failing push -> stale marker removed, FAILED written
"""
import json, subprocess, sys, tempfile
from pathlib import Path
PUB = Path(__file__).resolve().parent / "publish_stage10_13.py"

def sh(*c, cwd=None): subprocess.run(c, cwd=cwd, check=True, capture_output=True)

def pub(repo, remote, branch, lst, logd, *extra):
    r = subprocess.run([sys.executable, str(PUB), "--repo", str(repo), "--remote", remote, "--branch", branch,
                        "--expected-list", str(lst), "--log-dir", str(logd), *extra], capture_output=True, text=True)
    return r.returncode, (logd / "PUBLISH_OK.json").exists(), (logd / "PUBLISH_FAILED.json").exists()

def main():
    res = []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); repo = td / "work"; repo.mkdir()
        sh("git", "init", "-q", cwd=repo); sh("git", "config", "user.email", "t@t", cwd=repo); sh("git", "config", "user.name", "t", cwd=repo)
        (repo / "a.txt").write_text("a\n"); sh("git", "add", ".", cwd=repo); sh("git", "commit", "-qm", "x", cwd=repo)
        lst = td / "list.txt"; lst.write_text("a.txt\n")
        good = td / "good.git"; sh("git", "init", "-q", "--bare", str(good))
        bad = td / "bad.git"; sh("git", "init", "-q", "--bare", str(bad))
        hook = bad / "hooks/pre-receive"; hook.write_text("#!/bin/sh\necho rejected >&2\nexit 1\n"); hook.chmod(0o755)
        cases = [("normal_push", str(good), "b1", lst, (0, True, False)),
                 ("remote_rejects", str(bad), "b1", lst, (1, False, True)),
                 ("remote_missing", str(td / "nope.git"), "b1", lst, (1, False, True))]
        lst2 = td / "list2.txt"; lst2.write_text("a.txt\nnot_committed.txt\n")
        cases.append(("expected_artifact_missing", str(good), "b2", lst2, (1, False, True)))
        cases.append(("main_without_allow", str(good), "main", lst, (1, False, True)))
        for name, remote, br, l, exp in cases:
            got = pub(repo, remote, br, l, td / f"log_{name}")
            res.append({"case": name, "expect": exp, "got": got, "ok": got == exp})
        logd = td / "log_stale"; logd.mkdir(); (logd / "PUBLISH_OK.json").write_text("{}")
        got = pub(repo, str(bad), "b1", lst, logd)
        res.append({"case": "stale_ok_marker_then_failure", "expect": (1, False, True), "got": got, "ok": got == (1, False, True)})
        b2_pushed = subprocess.run(["git", "ls-remote", str(good), "refs/heads/b2"], capture_output=True, text=True).stdout.strip()
        res.append({"case": "nothing_pushed_when_precheck_fails", "ok": b2_pushed == ""})
    for r in res: print(("OK  " if r["ok"] else "BAD ") + r["case"])
    s = {"n": len(res), "n_ok": sum(r["ok"] for r in res), "all_ok": all(r["ok"] for r in res), "results": res}
    print(json.dumps({k: s[k] for k in ("n", "n_ok", "all_ok")}))
    if len(sys.argv) > 1: Path(sys.argv[1]).write_text(json.dumps(s, indent=2) + "\n")
    return 0 if s["all_ok"] else 1

if __name__ == "__main__": sys.exit(main())
