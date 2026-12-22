"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Dedicated offline verifier for the Stage 15 rev3 review package (written for rev3; not adapted from rev2).
Usage (from a clone root):  python3 -I experiments/stage_15_proposal/rev3/verify15_rev3.py .
Runtime about 8 minutes, because it re-runs every calculation script and compares output byte for byte.
Passing these checks is document and reproducibility evidence only. It is not experimental evidence and
does not validate the science."""
import hashlib, json, os, re, subprocess, sys, time

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else ".")
P15 = os.path.join(ROOT, "experiments/stage_15_proposal")
D = os.path.join(P15, "rev3")
MARK = "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED"
STATUS = ["AGI: NOT ESTABLISHED", "RSI: EXPERIMENTAL", "LEVEL E: NOT ESTABLISHED",
          "SECOND-ORDER RSI: NOT SUPPORTED", "INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED"]
EXPECTED = {
    "00_STATUS.md", "01_CHANGES_FROM_REV2.md", "02_STAGE_15_PREREG_PROPOSAL_rev3.md", "03_HYPOTHESIS_TEST_MATRIX.md",
    "04_STATISTICAL_ANALYSIS_PLAN.md", "05_RESOURCE_BUDGET.md", "06_UNRESOLVED_METHODOLOGICAL_RISKS.md",
    "07_CLAIM_EVIDENCE_REQUIREMENTS.md", "09_POWER_ANALYSIS_rev3.md", "10_DONOR_THRESHOLD.md",
    "11_SEALED_DOMAINS_AND_INDEPENDENT_OPERATOR.md", "12_EXTERNAL_REVIEW_PACKAGE.md", "13_UNRESOLVED_BLOCKERS.md",
    "14_AUDIT_rev3.md",
    "power15_rev3.py", "power15_rev3_output.json", "donor_threshold15.py", "donor_threshold15_output.json",
    "stage13_D_feasibility.py", "stage13_D_feasibility_output.json", "audit15_rev3.py", "audit15_rev3_output.json",
    "test_numerics15.py", "test_numerics15_output.json", "verify15_rev3.py", "MANIFEST_SHA256.txt"}
# Machine-generated data files cannot carry a prose marking without changing their bytes. They are marked
# through their generating script (which is checked) and through 00_STATUS.md.
MARK_EXEMPT = {"power15_rev3_output.json", "donor_threshold15_output.json", "stage13_D_feasibility_output.json",
               "audit15_rev3_output.json", "test_numerics15_output.json", "MANIFEST_SHA256.txt"}
SCRIPTS = [  # (script, recorded output, extra args, expected exit code)
    ("power15_rev3.py", "power15_rev3_output.json", [], 0),
    ("donor_threshold15.py", "donor_threshold15_output.json", [], 0),
    ("stage13_D_feasibility.py", "stage13_D_feasibility_output.json", [ROOT], 0),
    ("audit15_rev3.py", "audit15_rev3_output.json", [ROOT], 0),
    ("test_numerics15.py", "test_numerics15_output.json", [], 0)]
checks = []
def check(name, ok, detail=""):
    checks.append({"check": name, "pass": bool(ok), "detail": detail if isinstance(detail, str) else json.dumps(detail)})
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def git(*a): return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)
def read(f): return open(os.path.join(D, f), encoding="utf-8").read()

# 1 inventory
present = {f for f in os.listdir(D)}
check("rev3 inventory is exactly the expected file set (no extra files, no __pycache__)", present == EXPECTED,
      {"missing": sorted(EXPECTED - present), "extra": sorted(present - EXPECTED)})
# 2 manifest
man = {}
for line in open(os.path.join(D, "MANIFEST_SHA256.txt"), encoding="utf-8"):
    h, f = line.rstrip("\n").split("  ", 1); man[f] = h
check("manifest lists every rev3 file except itself", set(man) == EXPECTED - {"MANIFEST_SHA256.txt"},
      {"missing": sorted(EXPECTED - {"MANIFEST_SHA256.txt"} - set(man)), "extra": sorted(set(man) - EXPECTED)})
bad = [f for f, h in man.items() if not os.path.isfile(os.path.join(D, f)) or sha(os.path.join(D, f)) != h]
check("manifest SHA-256 values match", not bad, {"mismatched": bad})
# 3 markings
unmarked = [f for f in sorted(EXPECTED - MARK_EXEMPT) if f in present and MARK not in read(f)]
check("every document and script carries the review marking", not unmarked, {"unmarked": unmarked})
# 4 status declarations
need = {"00_STATUS.md", "02_STAGE_15_PREREG_PROPOSAL_rev3.md", "07_CLAIM_EVIDENCE_REQUIREMENTS.md"}
miss = {f: [s for s in STATUS if s not in read(f)] for f in need}
check("all five status lines present in 00, 02 and 07", not any(miss.values()), miss)
forbidden = re.compile(r"(?<!NOT )\b(AGI|LEVEL E|INDEPENDENT EXTERNAL REPLICATION|RSI): ESTABLISHED|SECOND-ORDER RSI: SUPPORTED")
pos = [f"{f}: {m.group(0)}" for f in sorted(EXPECTED) if f.endswith(".md") for m in forbidden.finditer(read(f))]
check("no positive status claim anywhere", not pos, {"hits": pos})
# 5 references
refs_bad = []
for f in sorted(x for x in EXPECTED if x.endswith(".md")):
    txt = read(f)
    for r in set(re.findall(r"`([^`\s]+\.(?:md|py|json|txt))`", txt)):
        if r.startswith("search12.") or r.startswith("core12."): continue
        ok = any(os.path.exists(p) for p in (os.path.normpath(os.path.join(D, r)), os.path.join(ROOT, r)))
        if not ok and "/" not in r:
            ok = bool(git("ls-files", f"*{r}").stdout.strip())
        if not ok: refs_bad.append(f"{f}: {r}")
    for n in set(re.findall(r"`(0\d|1[0-4])`", txt)):
        if not any(x.startswith(n + "_") for x in EXPECTED): refs_bad.append(f"{f}: doc {n}")
check("all referenced files and numbered documents exist", not refs_bad, {"unresolved": refs_bad})
s12 = open(os.path.join(ROOT, "experiments/stage_13/src/search12.py"), encoding="utf-8").read()
c12 = open(os.path.join(ROOT, "experiments/stage_13/src/core12.py"), encoding="utf-8").read()
sym = {"shrink_meta_for_inheritance": "def shrink_meta_for_inheritance" in s12,
       "MUT_OPS guard": "if op_p not in MUT_OPS:" in s12, "expr_probe_vec": "def expr_probe_vec" in c12,
       "probe vec uses 6 probes x (argmax, argmin)": "PROBE_ENVS[:6]" in c12.split("def expr_probe_vec")[1][:600]}
check("referenced code symbols exist with the stated behaviour", all(sym.values()), sym)
commits = {c: git("cat-file", "-e", c + "^{commit}").returncode == 0 for c in ("171aca5", "ee7ca8a", "33cfe2d", "8a0a6f8", "11ea7d6")}
check("referenced commits exist in history", all(commits.values()), commits)
# 6 recorded outputs reproduce byte for byte
timing = {}
for script, rec, args, rc_want in SCRIPTS:
    t0 = time.time()
    r = subprocess.run([sys.executable, "-I", "-B", os.path.join(D, script)] + args, capture_output=True, text=True, cwd=D)
    timing[script] = round(time.time() - t0, 1)
    check(f"{script} reproduces {rec} byte for byte (exit {rc_want})",
          r.returncode == rc_want and r.stdout == read(rec), {"rc": r.returncode, "seconds": timing[script], "stderr": r.stderr[-200:]})
num = json.loads(read("test_numerics15_output.json"))
check("numerical validation: all tests pass", num["passed"] == num["tests"], {"passed": num["passed"], "tests": num["tests"]})
# 7 key numbers consistent between documents and outputs
prop, pj, dj, aj = read("02_STAGE_15_PREREG_PROPOSAL_rev3.md"), json.loads(read("power15_rev3_output.json")), \
    json.loads(read("donor_threshold15_output.json")), json.loads(read("audit15_rev3_output.json"))
cons = {
    "n82 in proposal": "**n = 82 replicates**" in prop, "n88 in proposal": "**n = 88 replicates**" in prop,
    "n131 in proposal": "**n = 131 donors**" in prop, "n103 in proposal": "**n = 103**" in prop,
    "tau in proposal": "**τ = 0.147**" in prop, "tau code": dj["tau_calibration"]["tau"] == 0.147,
    "tau audit MC": aj["tau"]["tau_independent_multinomial_mc"] == 0.147,
    "tau audit asymptotic within 0.002": abs(aj["tau"]["tau_asymptotic_noncentral_chi2"] - 0.147) <= 0.002,
    "H2 n required 82 (both methods)": pj["H2"]["n_needed_eff0.01_power0.8"] == 82 and aj["power"]["H2_n_required_power0.8"] == 82,
    "Part II n 88 (audit exact t)": aj["power"]["II_n_required_per_test_0.928"] == 88,
    "Part III n 131 (audit)": aj["power"]["III_n_required_per_test_0.928"] == 131,
    "reproduction n 103 (audit)": aj["power"]["R_n_required_per_test_0.928_alpha0.05"] == 103,
    "H8 n 362 (both methods)": pj["transplantation"]["n_needed"]["H8_power0.8"] == 362 and aj["power"]["H8_n_required_0.8"] == 362,
    "H8 power < 0.8 at n131 (insufficiently testable)": aj["power"]["H8_power_n131_eff0.15"] < 0.8,
    "budget Part I 21.45": pj["budget"]["initial_experiment_Part_I_only"]["with_scoring_M"] == 21.45,
    "budget full 56.80": pj["budget"]["full_programme_required"]["with_scoring_M"] == 56.8,
    "budget doc Part I": "**21.45 M**" in read("05_RESOURCE_BUDGET.md"),
    "budget doc full": "**56.80 M**" in read("05_RESOURCE_BUDGET.md"),
    "overlap threshold 1/12 in proposal": "d(u, v) ≤ 1/12" in prop,
    "T-scrambled derangement in proposal": "**derangement**" in prop}
check("key numbers and rules consistent across documents and recorded outputs", all(cons.values()),
      {k: v for k, v in cons.items() if not v} or "all consistent")
# 8 H8 / R6 classification and reproduction scope
mat = read("03_HYPOTHESIS_TEST_MATRIX.md")
h8 = [l for l in mat.split("\n") if l.startswith("| H8 |")]
h9 = [l for l in mat.split("\n") if l.startswith("| H9 |")]
scope = {"H8 row says INSUFFICIENTLY TESTABLE and estimation only": bool(h8) and "INSUFFICIENTLY TESTABLE" in h8[0] and "Estimation only" in h8[0],
         "H9 row limited to H6a–c": bool(h9) and "Independent reproduction of H6a–c |" in h9[0],
         "proposal §8 limited to H6a–c / R5": "Part III's core 4 cells (H6a–c)" in prop and "R5 in rev3" in prop,
         "R6 cannot result from Stage 15 (02, 07)": "no R6 claim can result from Stage 15" in prop and "cannot produce an R6 claim" in read("07_CLAIM_EVIDENCE_REQUIREMENTS.md"),
         "budget reproduction is R5 core": "Reproduction of R5 core" in read("05_RESOURCE_BUDGET.md")}
check("H8/R6 classification and reproduction scope as documented", all(scope.values()), scope)
# 9 open blockers remain open; no claim of an identified operator or completed review
blk = read("13_UNRESOLVED_BLOCKERS.md")
rows = {x: next((l for l in blk.split("\n") if l.startswith(f"| {x} |")), "") for x in ("X1", "X2", "X3", "X4", "X6", "X7", "X11")}
st = read("00_STATUS.md")
blockers = {**{f"{x} OPEN": "| OPEN" in r for x, r in rows.items()},
            "00 says no external review yet": "none has reviewed it yet" in st,
            "11 says no operator identified": "**No independent operator has been identified.**" in read("11_SEALED_DOMAINS_AND_INDEPENDENT_OPERATOR.md"),
            "12 says external review NOT done": "External review (NOT done)" in read("12_EXTERNAL_REVIEW_PACKAGE.md")}
check("open blockers are still OPEN; no claim of an identified operator or completed review", all(blockers.values()), blockers)
# 10 tau rule committed before the learned-state feasibility measurement
def first_add(path):
    o = git("log", "--format=%H", "--diff-filter=A", "--", path).stdout.split(); return o[-1] if o else None
c_rule, c_feas = first_add("experiments/stage_15_proposal/rev3/donor_threshold15.py"), first_add("experiments/stage_15_proposal/rev3/stage13_D_feasibility_output.json")
order = bool(c_rule and c_feas and c_rule != c_feas and git("merge-base", "--is-ancestor", c_rule, c_feas).returncode == 0)
rule_unchanged = bool(c_rule) and git("diff", "--quiet", c_rule, "HEAD", "--", "experiments/stage_15_proposal/rev3/donor_threshold15.py").returncode == 0
check("tau rule committed strictly before the learned-state measurement, and unchanged since", order and rule_unchanged,
      {"rule_commit": c_rule, "feasibility_commit": c_feas, "rule_file_unchanged": rule_unchanged})
# 11 history preserved
hist = os.path.join(P15, "rev3_audit_history")
run1 = os.path.join(hist, "test_numerics15_run1_FAIL_output.json")
h_ok = os.path.isfile(run1) and json.load(open(run1))["passed"] < json.load(open(run1))["tests"] and os.path.isfile(os.path.join(hist, "test_numerics15_run1.py"))
check("audit history preserved (failed numerical run 1 and its script)", h_ok)
# 12 Stage 14, v1 and rev2 unchanged
s14 = subprocess.run(["sha256sum", "-c", "--quiet", "experiments/stage_14/EVIDENCE_SHA256SUMS.txt"], capture_output=True, text=True, cwd=ROOT)
check("Stage 14 evidence manifest verifies", s14.returncode == 0, (s14.stdout + s14.stderr)[-300:])
check("Stage 14 tree identical to 171aca5", git("diff", "--quiet", "171aca5", "HEAD", "--", "experiments/stage_14").returncode == 0)
v1 = os.path.join(P15, "STAGE_15_PREREG_PROPOSAL.md")
check("v1 proposal unchanged (hash recorded at 171aca5)", os.path.isfile(v1) and sha(v1) == "7f7cbbcc197b5a1e9c292d32fd66512d35f9876e7182ca561cacffc23623b045")
r2 = subprocess.run(["sha256sum", "-c", "--quiet", "MANIFEST_SHA256.txt"], capture_output=True, text=True, cwd=os.path.join(P15, "rev2"))
check("rev2 manifest verifies and rev2 is identical to 8a0a6f8",
      r2.returncode == 0 and git("diff", "--quiet", "8a0a6f8", "HEAD", "--", "experiments/stage_15_proposal/rev2").returncode == 0,
      (r2.stdout + r2.stderr)[-300:])
changed = [l for l in git("diff", "--name-only", "171aca5", "HEAD").stdout.split("\n") if l]
outside = [l for l in changed if not l.startswith("experiments/stage_15_proposal/rev2/") and not l.startswith("experiments/stage_15_proposal/rev3")]
check("since 171aca5, only experiments/stage_15_proposal/rev2*, rev3* paths changed", not outside, {"outside": outside})
# 13 hygiene
tracked = [t for t in git("ls-files").stdout.split("\n") if t]
cred = [t for t in tracked if re.search(r"(^|/)(\.git-credentials|\.netrc|\.env|id_rsa|id_ed25519|hosts\.yml|settings\.local\.json)$|\.pem$|(^|/)\.claude/", t)]
tok = git("grep", "-lE", r"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----").stdout.split()
check("no credentials, private keys or private configuration tracked", not cred and not tok, {"files": cred, "token_or_key_hits": tok})
porc = git("status", "--porcelain").stdout
check("working tree clean", porc.strip() == "", porc[:300])

res = {"verifier": "verify15_rev3.py", "head": git("rev-parse", "HEAD").stdout.strip(),
       "passed": sum(c["pass"] for c in checks), "total": len(checks), "script_seconds": timing, "checks": checks,
       "note": "Document and reproducibility checks only. Not experimental evidence. Not independent verification."}
print(json.dumps(res, indent=1))
sys.exit(0 if res["passed"] == res["total"] else 1)
