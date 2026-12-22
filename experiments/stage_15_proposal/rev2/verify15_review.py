"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Offline verifier for the Stage 15 rev2 review package. No oracle runs; checks documents only.
Usage (from a clone root):  python3 -I experiments/stage_15_proposal/rev2/verify15_review.py .
Passing these checks is not experimental evidence and does not validate the science."""
import hashlib, json, os, re, subprocess, sys
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
D = os.path.join(ROOT, "experiments/stage_15_proposal/rev2")
MARK = "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED"
V1_SHA256 = "7f7cbbcc197b5a1e9c292d32fd66512d35f9876e7182ca561cacffc23623b045"  # v1 proposal at 171aca5
STATUS = ["AGI: NOT ESTABLISHED", "RSI: EXPERIMENTAL", "LEVEL E: NOT ESTABLISHED",
          "SECOND-ORDER RSI: NOT SUPPORTED", "INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED"]
checks = []
def check(name, ok, detail=""):
    checks.append({"check": name, "pass": bool(ok), "detail": detail})
def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()
# 1 manifest
man = os.path.join(D, "MANIFEST_SHA256.txt")
entries = {}
for line in open(man, encoding="utf-8"):
    h, f = line.rstrip("\n").split("  ", 1); entries[f] = h
files = sorted(f for f in os.listdir(D) if os.path.isfile(os.path.join(D, f)) and f != "MANIFEST_SHA256.txt"
               and not f.endswith(".pyc"))
bad = [f for f in files if entries.get(f) != sha(os.path.join(D, f))]
check("manifest covers exactly the directory", set(entries) == set(files),
      f"missing={sorted(set(files)-set(entries))} extra={sorted(set(entries)-set(files))}")
check("manifest hashes match", not bad, f"mismatched={bad}")
# 2 markings
unmarked = [f for f in files if f.endswith((".md", ".py")) and MARK not in open(os.path.join(D, f), encoding="utf-8").read()]
check("every document and script carries the review marking", not unmarked, f"unmarked={unmarked}")
# 3 status lines
st = open(os.path.join(D, "00_STATUS.md"), encoding="utf-8").read()
miss = [s for s in STATUS if s not in st]
check("status lines present in 00_STATUS.md", not miss, f"missing={miss}")
# 4 references
refs_bad = []
for f in files:
    if not f.endswith(".md"): continue
    txt = open(os.path.join(D, f), encoding="utf-8").read()
    for r in set(re.findall(r"`([^`\s]+\.(?:md|py|json|txt))`", txt)):
        cands = [os.path.join(D, r), os.path.join(ROOT, r), os.path.normpath(os.path.join(D, r))]
        if r.startswith("experiments/stage_14/"): cands.append(os.path.join(ROOT, r))
        if not any(os.path.exists(c) for c in cands):
            # bare names of Stage 14 artefacts are referenced by name only
            hits = subprocess.run(["git", "-C", ROOT, "ls-files", f"*{os.path.basename(r)}"], capture_output=True, text=True).stdout.strip()
            if not hits: refs_bad.append(f"{f}: {r}")
check("referenced files exist", not refs_bad, f"unresolved={refs_bad}")
# 5 scripts reproduce recorded outputs byte for byte
for script, rec in [("power15.py", "power15_output.txt"), ("audit15_review.py", "audit15_output.json")]:
    out = subprocess.run([sys.executable, "-I", os.path.join(D, script)], capture_output=True, text=True, cwd=D)
    check(f"{script} reproduces {rec}", out.returncode == 0 and out.stdout == open(os.path.join(D, rec), encoding="utf-8").read(),
          f"rc={out.returncode}")
# 6 historical evidence unchanged
v1 = os.path.join(ROOT, "experiments/stage_15_proposal/STAGE_15_PREREG_PROPOSAL.md")
check("v1 proposal unchanged since Stage 14 (171aca5)", os.path.exists(v1) and sha(v1) == V1_SHA256)
s14 = os.path.join(ROOT, "experiments/stage_14/EVIDENCE_SHA256SUMS.txt")
r = subprocess.run(["sha256sum", "-c", "--quiet", s14], capture_output=True, text=True, cwd=ROOT)
check("Stage 14 evidence manifest verifies", r.returncode == 0, (r.stdout + r.stderr)[-300:])
# 7 hygiene
tracked = subprocess.run(["git", "-C", ROOT, "ls-files"], capture_output=True, text=True).stdout.split("\n")
cred = [t for t in tracked if re.search(r"(^|/)(\.git-credentials|\.netrc|id_rsa|id_ed25519)$|\.pem$", t)]
tok = subprocess.run(["git", "-C", ROOT, "grep", "-lE", "gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"], capture_output=True, text=True).stdout.split()
check("no credential files or GitHub tokens tracked", not cred and not tok, f"files={cred} token_hits={tok}")
porc = subprocess.run(["git", "-C", ROOT, "status", "--porcelain"], capture_output=True, text=True).stdout
check("working tree clean", porc.strip() == "", porc[:300])
res = {"verifier": "verify15_review.py", "head": subprocess.run(["git", "-C", ROOT, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip(),
       "passed": sum(c["pass"] for c in checks), "total": len(checks), "checks": checks,
       "note": "Document and reproducibility checks only. Not experimental evidence."}
print(json.dumps(res, indent=1))
sys.exit(0 if res["passed"] == res["total"] else 1)
