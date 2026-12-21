#!/usr/bin/env python3
"""Stage 10.14 publisher gate.

  stage   : python3 publish14.py stage  --campaign DIR --repo REPO --source-commit SHA
  push    : python3 publish14.py push   --repo REPO --branch BRANCH --log-dir DIR

Gate (stage) refuses unless ALL hold:
  G1 source commit is a real commit in REPO, is an ancestor of HEAD, and is not DEV
  G2 every exported run re-verifies with the standalone verifier (from the committed
     tree, not the campaign) against TRUSTED_KEYS.json; a FAIL verdict is accepted only
     for runs whose harness record declares expected.verifier == "FAIL" (detection tests)
     and only with the declared failing checks
  G3 adversarial, crash/restart and tamper result files report passed == total
  G4 secret scan of every file to be committed is clean: GitHub token formats, PEM
     private keys, *.key files, fingerprints of the known compromised tokens, and
     (since the post-82195df fix) secret_detector14 exact matching against the
     PRIVATE secret registry (--secret-registry / $CAIN42_SECRET_REGISTRY). G4 fails
     closed if the registry is missing or malformed, on any detector finding, and on
     any unparseable secret-bearing line, except in files pinned by SHA-256 in
     publish/DETECTOR_PARSE_ALLOWLIST.txt (exact matching still applies to them).
     The 82195df word-vs-line password comparison was defective and is removed.
  G5 nothing is written outside REPO/experiments/governed_rsi_42/stage_10_14/evidence/<campaign>
Push refuses main/master, pushes only the named branch with --no-force semantics,
then fetches back and compares the remote ref with local HEAD; PUBLISH_OK is written
only after that comparison succeeds. Any failure writes PUBLISH_FAILED and exits 1.
Credentials are never read, printed or stored by this script; git uses whatever
helper the operator configured.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

STAGE_REL = "experiments/governed_rsi_42/stage_10_14"
ALLOWED_BRANCH_PREFIX = "campaign-governed-rsi-stage10-14-"
TOKEN_RE = re.compile(rb"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})")
PEM_RE = re.compile(rb"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----")
# Truncated SHA-256 fingerprints of secrets known to be compromised (non-secret values).
KNOWN_TOKEN_FPR12 = {"4cac0b32ba64", "b41536467fcc", "d9c8e890e258", "099e730788c4", "5cdf10d60a98"}
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import secret_detector14 as SD  # noqa: E402
ALLOWLIST = HERE / "DETECTOR_PARSE_ALLOWLIST.txt"
DEFAULT_REGISTRY = "/root/.cain42-incident/secret_registry.json"
SPLIT_RE = re.compile(rb"[\s\"'=:,;()\[\]{}<>`]+")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def git(repo, *a, check=True):
    return subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True, check=check).stdout.strip()


def load_allowlist():
    out = {}
    if ALLOWLIST.exists():
        for line in ALLOWLIST.read_text().splitlines():
            line = line.split("#", 1)[0].strip()
            if line:
                digest, rel = line.split(None, 1)
                out[rel] = digest
    return out


def secret_scan(paths, registry_path=None, base=None):
    """Returns a list of (path, reason). Never returns secret values."""
    hits = []
    try:
        reg = SD.load_registry(registry_path or os.environ.get("CAIN42_SECRET_REGISTRY", DEFAULT_REGISTRY))
    except SD.RegistryError as e:
        return [("<registry>", f"secret registry unusable (fail closed): {e}")]
    allow = load_allowlist()
    for p in paths:
        b = Path(p).read_bytes()
        fnd, errs = SD.scan_bytes(b, reg)
        for eid, kind, how in fnd:
            hits.append((str(p), f"known-compromised-{kind} id={eid} via {how}"))
        if errs:
            rel = None
            try:
                rel = str(Path(p).resolve().relative_to((base or HERE.parent).resolve()))
            except ValueError:
                pass
            if not (rel in allow and allow[rel] == sha(b)):
                hits.append((str(p), f"detector-error (fail closed): {errs}"))
        if Path(p).name.endswith(".key"):
            hits.append((str(p), "private-key-file"))
        if PEM_RE.search(b):
            hits.append((str(p), "pem-private-key"))
        for m in TOKEN_RE.finditer(b):
            hits.append((str(p), "github-token-format fpr=" + sha(m.group(0))[:12]))
        for w in SPLIT_RE.split(b):
            if 6 <= len(w) <= 128:
                f = sha(w)
                if f[:12] in KNOWN_TOKEN_FPR12:
                    hits.append((str(p), "known-compromised-token fpr=" + f[:12]))
    return hits


def stage(a):
    repo = Path(a.repo).resolve()
    camp = Path(a.campaign).resolve()
    fails = []
    # G1
    if a.source_commit.startswith("DEV"):
        fails.append("G1: DEV (uncommitted) campaign cannot be published as evidence")
    else:
        if subprocess.run(["git", "-C", str(repo), "cat-file", "-e", a.source_commit + "^{commit}"]).returncode != 0:
            fails.append("G1: source commit not in repo")
        elif subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", a.source_commit, "HEAD"]).returncode != 0:
            fails.append("G1: source commit is not an ancestor of HEAD")
    # G2
    verifier = repo / STAGE_REL / "verifier/verify14.py"
    if subprocess.run(["git", "-C", str(repo), "diff", "--quiet", "HEAD", "--", f"{STAGE_REL}/verifier/verify14.py"]).returncode != 0:
        fails.append("G2: working-tree verifier differs from committed verifier")
    tk = camp / "export/TRUSTED_KEYS.json"
    runs = sorted(p.parent for p in (camp / "export").rglob("harness_record.json"))
    verdicts = {}
    for r in runs:
        p = subprocess.run([sys.executable, "-I", str(verifier), str(r), "--trusted-keys", str(tk)], capture_output=True, text=True, timeout=600)
        rep = json.loads(p.stdout)
        exp = json.loads((r / "harness_record.json").read_text()).get("expected", {})
        want = exp.get("verifier", "PASS")
        ok = rep["verdict"] == want and set(exp.get("verifier_fail_includes", [])) <= set(rep["failed_checks"])
        verdicts[str(r.relative_to(camp))] = {"verdict": rep["verdict"], "expected": want, "failed_checks": rep["failed_checks"], "ok": ok}
        if not ok:
            fails.append(f"G2: {r.name} verifier {rep['verdict']} (expected {want}) {rep['failed_checks']}")
    if not runs:
        fails.append("G2: no exported runs")
    # G3
    for name in ("adversarial_results.json", "crash_restart_results.json", "tamper_results.json"):
        f = camp / name
        if not f.exists():
            fails.append(f"G3: {name} missing")
            continue
        d = json.loads(f.read_text())
        if d.get("passed") != d.get("total") or not d.get("total"):
            fails.append(f"G3: {name} {d.get('passed')}/{d.get('total')}")
        if d.get("dev"):
            fails.append(f"G3: {name} came from a DEV run")
    # stage into the repo
    dest = repo / STAGE_REL / "evidence" / camp.name
    if dest.exists():
        fails.append(f"G5: {dest} already exists (historical evidence is never overwritten)")
    files = [p for p in camp.rglob("*") if p.is_file() and "runs" not in p.relative_to(camp).parts[:1]]
    # G4
    hits = secret_scan(files + [p for p in (repo / STAGE_REL).rglob("*") if p.is_file() and "evidence" not in p.relative_to(repo / STAGE_REL).parts[:1]
                                and "__pycache__" not in p.parts], registry_path=a.secret_registry, base=repo / STAGE_REL)
    if hits:
        fails.append(f"G4: secret scan hits: {hits[:20]}")
    report = {"gate": "publish14.stage", "campaign": camp.name, "source_commit": a.source_commit, "runs_verified": len(runs),
              "verdicts": verdicts, "secret_scan_files": len(files), "secret_scan_hits": len(hits), "failures": fails,
              "result": "REFUSED" if fails else "STAGED", "ts": time.time()}
    if not fails:
        for p in files:
            rel = p.relative_to(camp)
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, dest / rel)
        (dest / "PUBLISH_GATE_REPORT.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "verdicts"}, indent=2))
    return 0 if not fails else 1


def push(a):
    repo = Path(a.repo).resolve()
    log = Path(a.log_dir)
    log.mkdir(parents=True, exist_ok=True)
    for m in ("PUBLISH_OK", "PUBLISH_FAILED"):
        if (log / m).exists():
            print(f"refusing: {log/m} exists from a previous attempt; use a new log dir")
            return 1

    def fail(msg):
        (log / "PUBLISH_FAILED").write_text(json.dumps({"error": msg, "ts": time.time()}) + "\n")
        print("PUBLISH_FAILED:", msg)
        return 1
    br = a.branch
    if br in ("main", "master") or not br.startswith(ALLOWED_BRANCH_PREFIX):
        return fail(f"branch {br!r} not allowed")
    if git(repo, "rev-parse", "--abbrev-ref", "HEAD") != br:
        return fail("HEAD is not on the branch to publish")
    if git(repo, "status", "--porcelain"):
        return fail("working tree not clean")
    head = git(repo, "rev-parse", "HEAD")
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    p = subprocess.run(["git", "-C", str(repo), "push", "origin", f"HEAD:refs/heads/{br}"], capture_output=True, text=True, env=env, timeout=600)
    (log / "push.stdout.log").write_text(p.stdout)
    (log / "push.stderr.log").write_text(re.sub(r"https://[^@\s]+@", "https://REDACTED@", p.stderr))
    if p.returncode != 0:
        return fail(f"git push rc={p.returncode}")
    ls = subprocess.run(["git", "-C", str(repo), "ls-remote", "origin", f"refs/heads/{br}"], capture_output=True, text=True, env=env, timeout=300)
    remote = ls.stdout.split()[0] if ls.stdout.split() else ""
    if remote != head:
        return fail(f"remote ref {remote!r} != local HEAD {head}")
    f = subprocess.run(["git", "-C", str(repo), "fetch", "origin", br], capture_output=True, text=True, env=env, timeout=300)
    if f.returncode != 0 or git(repo, "rev-parse", "FETCH_HEAD") != head:
        return fail("fetch-back mismatch")
    (log / "PUBLISH_OK").write_text(json.dumps({"branch": br, "commit": head, "verified": ["ls-remote", "fetch-back"], "ts": time.time()}) + "\n")
    print("PUBLISH_OK", head)
    return 0


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("stage"); s.add_argument("--campaign", required=True); s.add_argument("--repo", required=True); s.add_argument("--source-commit", required=True)
    s.add_argument("--secret-registry", default=None, help="private registry (default $CAIN42_SECRET_REGISTRY or %s)" % DEFAULT_REGISTRY)
    p = sp.add_parser("push"); p.add_argument("--repo", required=True); p.add_argument("--branch", required=True); p.add_argument("--log-dir", required=True)
    a = ap.parse_args()
    return stage(a) if a.cmd == "stage" else push(a)


if __name__ == "__main__":
    sys.exit(main())
