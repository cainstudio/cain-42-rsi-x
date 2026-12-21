#!/usr/bin/env python3
"""Stage 10.13 publisher. Replaces publish_10_12.sh, whose defects were:
  * `git push ... || git push || true`  -> a failed push could never stop it;
  * `git commit ... || true`             -> "nothing to commit" looked like success;
  * the success marker (DONE) was written after those swallowed failures;
  * it pushed README changes to main automatically, keyed to a result file.

Rules here:
  * every step is checked; the first failure writes PUBLISH_FAILED.json and exits 1;
  * no force push; refuses to push to main unless --allow-main is given explicitly;
  * after pushing, the remote branch is read back (git ls-remote) and must equal the
    local HEAD; the commit is fetched back and every expected path must exist in it
    with the same blob hash as locally; optionally (--github) each expected path is
    also fetched through the GitHub API at that exact commit and its SHA-256 compared;
  * only then is PUBLISH_OK.json written (marker includes SHA, branch, URLs, checks).
Credentials are never passed on the command line or logged.

Usage:
  publish_stage10_13.py --repo DIR --remote URL --branch NAME --expected-list FILE --log-dir DIR [--github OWNER/REPO]
"""
import argparse
import base64
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path


class PublishError(Exception):
    pass


def run(cmd, log, cwd=None, check=True, timeout=300):
    t = time.time()
    p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    entry = {"cmd": cmd, "rc": p.returncode, "stdout": p.stdout[-4000:], "stderr": p.stderr[-4000:], "t": t}
    log.append(entry)
    if check and p.returncode != 0:
        raise PublishError(f"command failed rc={p.returncode}: {' '.join(cmd)}")
    return p


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--remote", required=True, help="push URL (no credentials embedded)")
    ap.add_argument("--branch", required=True)
    ap.add_argument("--expected-list", required=True, help="file with one repo-relative path per line")
    ap.add_argument("--log-dir", required=True)
    ap.add_argument("--github", help="OWNER/REPO: also verify each expected file via the GitHub API at the pushed SHA")
    ap.add_argument("--allow-main", action="store_true")
    a = ap.parse_args()
    repo, logd = Path(a.repo), Path(a.log_dir)
    logd.mkdir(parents=True, exist_ok=True)
    for m in ("PUBLISH_OK.json", "PUBLISH_FAILED.json"):
        if (logd / m).exists():
            (logd / m).unlink()
    log, checks = [], {}
    started = time.time()
    try:
        if "@" in a.remote.split("//", 1)[-1].split("/", 1)[0]:
            raise PublishError("remote URL must not embed credentials")
        if a.branch in ("main", "master") and not a.allow_main:
            raise PublishError("refusing to push to main without --allow-main")
        status = run(["git", "status", "--porcelain"], log, cwd=repo).stdout.strip()
        checks["working_tree_clean"] = status == ""
        if status:
            raise PublishError("working tree not clean; commit first")
        head = run(["git", "rev-parse", "HEAD"], log, cwd=repo).stdout.strip()
        expected = [l.strip() for l in Path(a.expected_list).read_text().splitlines() if l.strip()]
        if not expected:
            raise PublishError("expected artifact list is empty")
        local_blobs = {}
        for path in expected:
            p = run(["git", "rev-parse", f"HEAD:{path}"], log, cwd=repo, check=False)
            if p.returncode != 0:
                raise PublishError(f"expected artifact not in local commit: {path}")
            local_blobs[path] = p.stdout.strip()
        checks["expected_artifacts_in_local_commit"] = len(local_blobs)

        run(["git", "push", a.remote, f"HEAD:refs/heads/{a.branch}"], log, cwd=repo)  # no --force, ever
        checks["push_rc_0"] = True

        ls = run(["git", "ls-remote", a.remote, f"refs/heads/{a.branch}"], log, cwd=repo).stdout.split()
        remote_sha = ls[0] if ls else None
        checks["remote_branch_sha_equals_local_head"] = remote_sha == head
        if remote_sha != head:
            raise PublishError(f"remote branch at {remote_sha}, local HEAD {head}")

        run(["git", "fetch", "--no-tags", a.remote, f"refs/heads/{a.branch}"], log, cwd=repo)
        fetched = run(["git", "rev-parse", "FETCH_HEAD"], log, cwd=repo).stdout.strip()
        checks["fetched_back_sha_equals_local_head"] = fetched == head
        if fetched != head:
            raise PublishError("fetched-back commit differs from local HEAD")
        missing = []
        for path, blob in local_blobs.items():
            p = run(["git", "rev-parse", f"FETCH_HEAD:{path}"], log, cwd=repo, check=False)
            if p.returncode != 0 or p.stdout.strip() != blob:
                missing.append(path)
        checks["expected_artifacts_in_remote_commit"] = len(local_blobs) - len(missing)
        if missing:
            raise PublishError(f"artifacts missing/different in remote commit: {missing[:10]}")

        urls = {}
        if a.github:
            api_bad = []
            for path in expected:
                p = run(["gh", "api", f"repos/{a.github}/contents/{path}?ref={head}", "--jq", ".content"], log, check=False)
                local = (repo / path).read_bytes()
                try:
                    remote = base64.b64decode(p.stdout) if p.returncode == 0 else None
                except ValueError:
                    remote = None
                if remote is None or hashlib.sha256(remote).hexdigest() != hashlib.sha256(local).hexdigest():
                    api_bad.append(path)
                urls[path] = f"https://github.com/{a.github}/blob/{head}/{path}"
            checks["github_api_sha256_match"] = len(expected) - len(api_bad)
            if api_bad:
                raise PublishError(f"GitHub API content mismatch: {api_bad[:10]}")
            urls["_commit"] = f"https://github.com/{a.github}/commit/{head}"
            urls["_branch"] = f"https://github.com/{a.github}/tree/{a.branch}"
        marker = {"ok": True, "branch": a.branch, "commit_sha": head, "remote_sha": remote_sha, "checks": checks,
                  "urls": urls, "n_expected": len(expected), "started_utc": started, "finished_utc": time.time()}
        (logd / "publish_log.json").write_text(json.dumps(log, indent=2) + "\n")
        (logd / "PUBLISH_OK.json").write_text(json.dumps(marker, indent=2) + "\n")  # written last, only on success
        print(json.dumps({"ok": True, "commit_sha": head, "branch": a.branch, "checks": checks}))
        return 0
    except (PublishError, subprocess.TimeoutExpired, OSError) as e:
        (logd / "publish_log.json").write_text(json.dumps(log, indent=2) + "\n")
        (logd / "PUBLISH_FAILED.json").write_text(json.dumps({"ok": False, "error": str(e), "checks": checks,
                                                              "branch": a.branch, "finished_utc": time.time()}, indent=2) + "\n")
        print(json.dumps({"ok": False, "error": str(e), "checks": checks}), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
