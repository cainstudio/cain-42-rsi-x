#!/usr/bin/env python3
"""Validate CAIN42_PUBLICATION_STATUS.json against live public GitHub state.

This script queries the public GitHub API (no auth required for public repos).
It checks claims in the status JSON that can be verified remotely.
It does NOT establish scientific validity or independent replication.
"""
from __future__ import annotations
import json, sys, urllib.request, urllib.error
from pathlib import Path

API = "https://api.github.com"

def get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "cain42-publication-validator"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read().decode())

def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("CAIN42_PUBLICATION_STATUS.json")
    status = json.loads(path.read_text())
    checks = []
    def ok(name, cond, detail=""):
        checks.append({"check": name, "ok": bool(cond), "detail": detail})
        print(("PASS" if cond else "FAIL") + f"  {name}: {detail}")
    for repo_name, repo in status.get("repos", {}).items():
        owner_repo = repo["url"].rstrip("/").split("github.com/")[1]
        try:
            live = get_json(f"{API}/repos/{owner_repo}")
            ok(f"{repo_name}.exists", True, f"repo reachable")
            ok(f"{repo_name}.visibility_public", live.get("visibility") == "public", f"visibility={live.get('visibility')}")
            ok(f"{repo_name}.default_branch", live.get("default_branch") == repo["default_branch"], f"remote={live.get('default_branch')} expected={repo['default_branch']}")
            # default branch head
            branch = get_json(f"{API}/repos/{owner_repo}/branches/{repo['default_branch']}")
            head = branch["commit"]["sha"]
            ok(f"{repo_name}.default_branch_head_sha", head == repo["published_default_branch_head_sha"],
               f"remote={head} expected={repo['published_default_branch_head_sha']}")
            # research branches
            for bname, expected_sha in repo.get("research_branches", {}).items():
                try:
                    b = get_json(f"{API}/repos/{owner_repo}/branches/{bname}")
                    sha = b["commit"]["sha"]
                    ok(f"{repo_name}.branch.{bname}", sha == expected_sha, f"remote={sha} expected={expected_sha}")
                except Exception as e:
                    ok(f"{repo_name}.branch.{bname}", False, f"error={e}")
            # prs
            prs = get_json(f"{API}/repos/{owner_repo}/pulls?state=open&per_page=20")
            ok(f"{repo_name}.open_pr_count", len(prs) == len(repo.get("open_prs", [])),
               f"remote={len(prs)} expected={len(repo.get('open_prs',[]))}")
            # releases
            rels = get_json(f"{API}/repos/{owner_repo}/releases?per_page=10")
            ok(f"{repo_name}.release_count", len(rels) == len(repo.get("releases", [])),
               f"remote={len(rels)} expected={len(repo.get('releases',[]))}")
        except Exception as e:
            ok(f"{repo_name}.reachable", False, f"error={e}")
    # Check evidence entry point URLs (HEAD/GET)
    for repo_name, repo in status.get("repos", {}).items():
        for label, url in repo.get("evidence_entry_points", {}).items():
            # Convert blob URL to raw or just check via API contents where possible; use simple GET
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "cain42-publication-validator"})
                with urllib.request.urlopen(req, timeout=30) as r:
                    code = r.status
                    ok(f"{repo_name}.evidence_url.{label}", 200 <= code < 400, f"http={code} url={url}")
            except Exception as e:
                ok(f"{repo_name}.evidence_url.{label}", False, f"error={e} url={url}")

    # scientific status guard
    sci = status.get("scientific_status", {})
    ok("scientific_status.agi_not_established", sci.get("AGI") == "NOT_ESTABLISHED", str(sci.get("AGI")))
    ok("scientific_status.rsi_experimental", sci.get("RSI") == "EXPERIMENTAL", str(sci.get("RSI")))
    ok("scientific_status.no_real_world_crypton_break", sci.get("crypton_real_world_break_claim") == "NONE", str(sci.get("crypton_real_world_break_claim")))

    passed = sum(1 for c in checks if c["ok"])
    total = len(checks)
    print(f"\nSUMMARY passed={passed} failed={total-passed} total={total}")
    out = {"ok": passed == total, "passed": passed, "failed": total-passed, "total": total, "checks": checks}
    print(json.dumps({"ok": out["ok"], "passed": passed, "failed": total-passed, "total": total}, indent=2))
    return 0 if out["ok"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
