"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev4: dedicated offline verifier for the rev4 review package. Written for rev4; not adapted from rev3.

Usage: python3 -I -B experiments/stage_15_proposal/rev4/verify15_rev4.py <repo_root> [--remote]
  --remote  also compares the checked-out commit with the GitHub branch heads (needs network; read-only).
Prints a JSON report; exit code 0 only if every check passes. Runtime about 8-10 minutes (all analysis
scripts are re-executed). Run as root for the custody OS-permission tests; otherwise that check fails as NOT RUN.
A pass shows the package is intact, consistent and reproducible. It does not show that any hypothesis is true."""
import hashlib, json, os, re, subprocess, sys, time
sys.dont_write_bytecode = True

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ".")
REMOTE = "--remote" in sys.argv
R4 = os.path.join(ROOT, "experiments/stage_15_proposal/rev4")
MARK = "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED"
BASE = "111107e78ef323bd7726e0e29b871917e8608242"
STAGE14 = "171aca5dc2006e7901f456578753026236a63076"
MAIN_AT_START = "7a138bed36880f92a1f70f0ff16bd1a6be408a74"
BRANCH = "campaign-governed-rsi-stage15-rev4-review-2026-12-22"
STATUS_LINES = ["AGI: NOT ESTABLISHED", "RSI: EXPERIMENTAL", "LEVEL E: NOT ESTABLISHED", "SECOND-ORDER RSI: NOT SUPPORTED",
                "INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED"]
STATUS_WORDS = ["VERIFIED", "PROPOSED", "OPEN", "NOT TESTABLE", "NOT AUTHORIZED"]
DOCS = ["STAGE15_REV4_EXECUTIVE_REVIEW.md", "STAGE15_BLOCKER_REGISTER.md", "STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md",
        "STAGE15_SEALED_DOMAIN_CUSTODY.md", "STAGE15_OPERATOR_REQUIREMENTS.md", "STAGE15_EXTERNAL_REVIEW_PACKAGE.md",
        "STAGE15_GATE_CALIBRATION_PROTOCOL.md", "STAGE15_PILOT_PROTOCOL.md", "STAGE15_DECISION_RULE_COMPARISON.md",
        "STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md"]
SCRIPTS = [  # (script, output, needs repo root argument)
    ("test_numerics_rev4.py", "test_numerics_rev4_output.json", False),
    ("stat_audit15_rev4.py", "stat_audit15_rev4_output.json", True),
    ("decision_rules15_rev4.py", "decision_rules15_rev4_output.json", False),
    ("threshold_sensitivity15_rev4.py", "threshold_sensitivity15_rev4_output.json", True),
    ("signature15_rev4.py", "signature15_rev4_output.json", True),
    ("gate_calibration15_rev4.py", "gate_calibration15_rev4_output.json", False),
    ("test_custody15.py", "test_custody15_output.json", False),
    ("test_x7_contracts15.py", "test_x7_contracts15_output.json", False),
    ("build_record15_rev4.py", "STAGE15_REV4_RECORD.json", False),
]
EXPECTED = set(DOCS) | {"STAGE15_REV4_RECORD.json", "STAGE15_REV4_SHA256SUMS.txt", "numerics_rev4.py", "custody15.py",
                        "x7_contracts15.py", "verify15_rev4.py", "phase1/PHASE1_STATE_RECORD.json",
                        "phase1/rev3_verifier_anonymous_clone_111107e.json", "phase1/phase1_console_log.txt"}
EXPECTED |= {s for s, _, _ in SCRIPTS} | {o for _, o, _ in SCRIPTS}

checks = []


def check(name, ok, detail=""):
    checks.append({"check": name, "pass": bool(ok), **({"detail": str(detail)[:600]} if detail and not ok else {})})


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)


def rd(rel):
    return open(os.path.join(R4, rel), encoding="utf-8").read()


def J(rel):
    return json.load(open(os.path.join(R4, rel)))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


t0 = time.time()
# 1. inventory
found = set()
for dp, dn, fn in os.walk(R4):
    for f in fn:
        found.add(os.path.relpath(os.path.join(dp, f), R4))
check("rev4 inventory is exactly the expected file set (no extra files, no __pycache__)", found == EXPECTED,
      {"missing": sorted(EXPECTED - found), "extra": sorted(found - EXPECTED)})
# 2. manifest
man = {}
for ln in rd("STAGE15_REV4_SHA256SUMS.txt").splitlines():
    if ln.strip():
        h, f = ln.split(None, 1); man[f.strip()] = h
check("manifest lists every rev4 file except itself", set(man) == EXPECTED - {"STAGE15_REV4_SHA256SUMS.txt"},
      {"missing": sorted(EXPECTED - {"STAGE15_REV4_SHA256SUMS.txt"} - set(man)), "extra": sorted(set(man) - EXPECTED)})
bad = [f for f, h in man.items() if not os.path.exists(os.path.join(R4, f)) or sha(os.path.join(R4, f)) != h]
check("manifest SHA-256 values match", not bad, bad)
# 3. markings, status words, status lines, no positive claims
nomark = [f for f in sorted(found) if f.endswith((".md", ".py")) and MARK not in rd(f)]
nomark += [f for f, _ in [(o, 0) for _, o, _ in SCRIPTS] if J(f).get("marking") != MARK]
check("every document, script and generated output carries the review marking", not nomark, nomark)
miss = {d: [w for w in STATUS_WORDS if w not in rd(d)] for d in DOCS}
miss = {d: w for d, w in miss.items() if w}
check("every rev4 document uses all five status words", not miss, miss)
nostat = [d for d in DOCS if not all(s in rd(d) for s in STATUS_LINES)]
check("all five public status lines present in every rev4 document", not nostat, nostat)
POS = re.compile(r"(AGI|SECOND-ORDER RSI|LEVEL E|INDEPENDENT EXTERNAL REPLICATION|RSI)\s*:\s*(ESTABLISHED|SUPPORTED|ACHIEVED|DEMONSTRATED|VERIFIED)\b")
posh = [(f, m.group(0)) for f in sorted(found) if f.endswith(".md") for m in POS.finditer(rd(f))]
check("no positive status claim anywhere", not posh, posh)
NEG = [("STAGE15_OPERATOR_REQUIREMENTS.md", "No independent operator has been identified."),
       ("STAGE15_BLOCKER_REGISTER.md", "No independent operator has been identified."),
       ("STAGE15_EXTERNAL_REVIEW_PACKAGE.md", "No external human has reviewed this package."),
       ("STAGE15_EXTERNAL_REVIEW_PACKAGE.md", "No external review has taken place."),
       ("STAGE15_SEALED_DOMAIN_CUSTODY.md", "No sealed evaluation domain exists."),
       ("STAGE15_BLOCKER_REGISTER.md", "No blocker was closed in rev4."),
       ("STAGE15_OPERATOR_REQUIREMENTS.md", "Records signed so far: none."),
       ("STAGE15_PILOT_PROTOCOL.md", "No pilot execution without explicit authorization."),
       ("STAGE15_DECISION_RULE_COMPARISON.md", "No rule is chosen")]
check("required negative statements present (no operator, no external review, no sealed domain, nothing closed)",
      all(s in rd(d) for d, s in NEG), [x for x in NEG if x[1] not in rd(x[0])])
# 4. references
refs = set()
for d in DOCS:
    for m in re.finditer(r"`([A-Za-z0-9_./-]+\.(?:md|py|json|jsonl|txt))`", rd(d)):
        refs.add(m.group(1))
def resolve(r):
    for base in (R4, ROOT):
        if os.path.exists(os.path.normpath(os.path.join(base, r))):
            return True
    return False
unres = sorted(r for r in refs if not resolve(r) and not r.startswith("rev4_audit_history"))
check("all backticked file references resolve", not unres, unres)
# 5. script reproduction
for s, o, needs in SCRIPTS:
    cmd = [sys.executable, "-I", "-B", s] + ([ROOT] if needs else [])
    if s == "test_custody15.py" and os.geteuid() != 0:
        check(f"{s} reproduces {o} byte for byte", False, "NOT RUN: needs root for the OS-permission tests")
        continue
    p = subprocess.run(cmd, cwd=R4, capture_output=True)
    same = p.stdout == open(os.path.join(R4, o), "rb").read()
    check(f"{s} reproduces {o} byte for byte (exit {p.returncode})", same and p.returncode == 0, p.stderr.decode()[-400:])
# 6. test outcomes
nm, cu, x7 = J("test_numerics_rev4_output.json"), J("test_custody15_output.json"), J("test_x7_contracts15_output.json")
check("numerical primitives: all tests pass", nm["n_pass"] == nm["n_tests"] > 0, f'{nm["n_pass"]}/{nm["n_tests"]}')
check("custody mechanism: all tests pass, none skipped", cu["n_pass"] == cu["n_tests"] > 0 and cu["n_not_run"] == 0, f'{cu["n_pass"]}/{cu["n_tests"]}')
check("X7: every stub fails safe and no component is claimed as implemented",
      x7["fail_safe_pass"] == x7["n_components"] and x7["contracts_implemented_and_passing"] == 0, x7)
# 7. cross-document consistency
sa, dr, ts, sg, gc = (J("stat_audit15_rev4_output.json"), J("decision_rules15_rev4_output.json"), J("threshold_sensitivity15_rev4_output.json"),
                      J("signature15_rev4_output.json"), J("gate_calibration15_rev4_output.json"))
rec = J("STAGE15_REV4_RECORD.json")
f3 = lambda v: f"{v:.3f}"
pct = lambda v: f"{100 * v:.1f}%"
st, jp = sa["single_test_power"], sa["joint_power"]["sd_x1.0"]
real = sg["stage13_library_primitives"]
EXP = [
    ("STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md", f3(st["H2b_second_or_later_retains"]["sd_x1.0"]["power_exact_sim"])),
    ("STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md", f3(jp["H5_three_controls_n88"])),
    ("STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md", f"{f3(jp['R4_H2a_and_H2b_n82_bounds'][0])}–{f3(jp['R4_H2a_and_H2b_n82_bounds'][1])}"),
    ("STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md", f3(sa["multiplicity"]["least_favourable_directional_bound"])),
    ("STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md", f3(sa["multiplicity"]["mc_directional_any_false_claim_global_null_independent"])),
    ("STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md", f3(sa["missing_data"]["missing_0.025"]["H2a_n82"]["both_required"])),
    ("STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md", f3(sa["missing_data"]["missing_0.05"]["H2a_n82"]["both_required"])),
    ("STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md", f3(sa["sample_size_escalation"]["prohibited_optional_stopping_type1"]["type1"])),
    ("STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md", f3(sa["sample_size_escalation"]["true_sd_x1.0"][1]["p_n_exceeds_cap"])),
    ("STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md", f3(sa["H8"]["power_n131_exact_sim"])),
    ("STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md", f'{sa["H8"]["n_for_0.8"]} donors needed'),
    ("STAGE15_INDEPENDENT_STATISTICAL_AUDIT.md", f'{sa["donor_eligibility_and_attrition"]["k_min_for_cp_lower_ge_0.5"]["131"]} of 131'),
    ("STAGE15_BLOCKER_REGISTER.md", f3(st["H2b_second_or_later_retains"]["sd_x1.0"]["power_exact_sim"])),
    ("STAGE15_BLOCKER_REGISTER.md", f3(sa["H8"]["power_n131_exact_sim"])),
    ("STAGE15_BLOCKER_REGISTER.md", pct(gc["worst_P_accept_at_p0.05_with_clustering"]["naive"])),
    ("STAGE15_BLOCKER_REGISTER.md", pct(real["old_rule_d_le_1_of_12"]["false_match_share_of_predicted_dups"])),
    ("STAGE15_BLOCKER_REGISTER.md", f'{J("test_custody15_output.json")["n_pass"]}/{J("test_custody15_output.json")["n_tests"]} tests'),
    ("STAGE15_BLOCKER_REGISTER.md", f'**{x7["contracts_implemented_and_passing"]}/{x7["n_components"]} implemented**'),
    ("STAGE15_GATE_CALIBRATION_PROTOCOL.md", pct(gc["worst_P_accept_at_p0.05_with_clustering"]["naive"])),
    ("STAGE15_GATE_CALIBRATION_PROTOCOL.md", pct(gc["worst_P_accept_at_p0.05_with_clustering"]["deff"])),
    ("STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md", pct(real["old_rule_d_le_1_of_12"]["false_match_share_of_predicted_dups"])),
    ("STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md", pct(real["old_rule_d_le_1_of_12"]["false_separation_share_of_functional_dups"])),
    ("STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md", pct(real["hi_res_rule"]["false_match_share_of_predicted_dups"])),
    ("STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md", pct(real["hi_res_rule"]["false_separation_share_of_functional_dups"])),
    ("STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md", f'({real["n_items"]};'),
    ("STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md", "**τ = 0.147 stays PROPOSED.**"),
    ("STAGE15_REV4_EXECUTIVE_REVIEW.md", f3(st["H2b_second_or_later_retains"]["sd_x1.0"]["power_exact_sim"])),
    ("STAGE15_REV4_EXECUTIVE_REVIEW.md", f'{nm["n_pass"]}/{nm["n_tests"]}'),
    ("STAGE15_REV4_EXECUTIVE_REVIEW.md", f'{cu["n_pass"]}/{cu["n_tests"]} tests'),
    ("STAGE15_REV4_EXECUTIVE_REVIEW.md", f'**{x7["contracts_implemented_and_passing"]}/{x7["n_components"]} implemented**'),
]
bad = [(d, s) for d, s in EXP if s not in rd(d)]
check("key numbers in documents match the recorded outputs", not bad, bad)
# tolerance checks: tau table (rounded by hand to 3 decimals)
nums = lambda text: [float(x) for x in re.findall(r"(?<![\d.])0\.\d+", text)]
tdoc = nums(rd("STAGE15_THRESHOLD_CREDIT_SIGNATURE_ANALYSES.md"))
tbad = [k for k, v in ts["tau_by_convention"].items() if "N192" in k and not any(abs(v - x) <= 0.0011 for x in tdoc)]
check("every N=192 tau in the sensitivity table matches the recorded output (to 0.001)", not tbad, tbad)
# decision-rule table: parse every row and compare with the output
rows = [ln for ln in rd("STAGE15_DECISION_RULE_COMPARISON.md").splitlines() if re.match(r"\|\s*[^|]*\|\s*(A|B|C-strict|C-lenient)\s*\|", ln)]
mapn = {"H2a": "H2a_n82", "H3": "H3_main_effect_n82", "R2": "R2_H4abc_n88", "R5": "R5_H6abc_n131"}
cur = None; dbad = []; nrow = 0
for ln in rows:
    c = [x.strip() for x in ln.strip().strip("|").split("|")]
    if c[0]:
        cur = mapn[c[0].split()[0]]
    for v, m in zip(c[2:7], ("0.0", "0.5", "1.0", "1.25", "1.5")):
        ref = dr["scenarios"][cur][f"theta_{m}x_SESOI"]["P_SUPPORTED"][c[1]]
        if abs(float(v) - ref) > 0.0011:
            dbad.append((cur, c[1], m, v, ref))
    nrow += 1
check("decision-rule table: all 16 rows x 5 effects match the recorded output (to 0.001)", nrow == 16 and not dbad, (nrow, dbad))
# 8. blocker register vs record
reg = {}
for ln in rd("STAGE15_BLOCKER_REGISTER.md").splitlines():
    m = re.match(r"\|\s*(X\d+)\s*\|", ln)
    if m:
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        reg[c[0]] = c[3]
recs = {b["id"]: b["status"] for b in rec["blockers"]}
check("blocker register and JSON record agree on every ID and status", reg == recs, {"register": reg, "record": recs})
must_open = ["X1", "X2", "X3", "X4", "X6", "X7"]
check("blockers X1-X4, X6, X7 are OPEN; X8 NOT TESTABLE; none CLOSED",
      all(recs.get(x) == "OPEN" for x in must_open) and recs.get("X8") == "NOT TESTABLE" and "CLOSED" not in recs.values()
      and rec["blockers_closed_in_rev4"] == [], recs)
check("original IDs X1-X13 preserved; new IDs only X14-X16", set(recs) == {f"X{i}" for i in range(1, 17)}, sorted(recs))
check("record: nothing authorized, nothing run, not ready, no human reviewers",
      set(rec["authorization"][k] for k in ("freeze", "grant", "pilot", "confirmatory")) == {"NOT AUTHORIZED"}
      and rec["authorization"]["experiments_run_in_rev4"] == 0 and rec["readiness"] == {"pilot_ready_for_authorization": False,
      "confirmatory_ready_for_preregistration": False} and set(rec["human_review"].values()) == {0} and rec["decisions"]["made"] == [], rec["authorization"])
check("record status lines are the public status", rec["status_lines"] == {"AGI": "NOT ESTABLISHED", "RSI": "EXPERIMENTAL", "LEVEL E": "NOT ESTABLISHED",
      "SECOND-ORDER RSI": "NOT SUPPORTED", "INDEPENDENT EXTERNAL REPLICATION": "NOT ESTABLISHED"}, rec["status_lines"])
# 9. history preserved
p1 = J("phase1/PHASE1_STATE_RECORD.json"); v3 = J("phase1/rev3_verifier_anonymous_clone_111107e.json")
check("Phase 1 record: rev3 verified 27/27 from an anonymous clone at 111107e", all(p1["checks"].values()) and v3["head"] == BASE
      and v3["passed"] == v3["total"] == 27, p1["checks"])
anc = git("merge-base", "--is-ancestor", BASE, "HEAD").returncode == 0
check("rev3 review head 111107e is an ancestor of HEAD", anc)
diff = git("diff", "--name-only", BASE, "HEAD").stdout.split()
outside = [p for p in diff if not (p.startswith("experiments/stage_15_proposal/rev4/") or p.startswith("experiments/stage_15_proposal/rev4_audit_history/"))]
check("since 111107e only rev4 and rev4_audit_history paths changed (rev3, rev2, v1, Stage 14 and all else untouched)", anc and not outside, outside)
s14 = git("diff", "--quiet", STAGE14, "HEAD", "--", "experiments/stage_14").returncode == 0
check("Stage 14 tree identical to 171aca5", s14)
r3 = subprocess.run(["sha256sum", "-c", "--quiet", "MANIFEST_SHA256.txt"], cwd=os.path.join(ROOT, "experiments/stage_15_proposal/rev3"), capture_output=True)
check("rev3 manifest still verifies", r3.returncode == 0, r3.stdout.decode()[-300:])
# 10. secrets
SECRET = re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----|xox[baprs]-[A-Za-z0-9-]{10,})")
tracked = git("ls-files").stdout.split()
hits = []
for p in diff:
    fp = os.path.join(ROOT, p)
    if os.path.isfile(fp):
        try:
            if SECRET.search(open(fp, encoding="utf-8", errors="ignore").read()):
                hits.append(p)
        except OSError:
            pass
keyfiles = [p for p in tracked if re.search(r"(\.seed\.hex$|id_ed25519|\.pem$|\.key$|\.env$|\.git-credentials|credentials\.json)", p)]
keyfiles = [p for p in keyfiles if p in diff]
check("no credentials, private keys or private configuration added since 111107e", not hits and not keyfiles, hits + keyfiles)
# 11. remote (optional)
if REMOTE:
    ls = git("ls-remote", "origin").stdout
    heads = {l.split()[1].replace("refs/heads/", ""): l.split()[0] for l in ls.splitlines() if "refs/heads/" in l}
    head = git("rev-parse", "HEAD").stdout.strip()
    check("remote: rev4 branch head equals the checked-out commit", heads.get(BRANCH) == head, (heads.get(BRANCH), head))
    check("remote: Stage 14 branch unchanged (171aca5)", heads.get("campaign-governed-rsi-stage14-2026-12-21") == STAGE14)
    check("remote: rev3 review branch unchanged (111107e)", heads.get("campaign-governed-rsi-stage15-review-2026-12-21") == BASE)
    check("remote: main unchanged since rev4 work began (7a138be)", heads.get("main") == MAIN_AT_START, heads.get("main"))
# 12. clean tree
dirty = git("status", "--porcelain").stdout.strip()
check("working tree clean (no files created by the verifier run)", dirty == "", dirty)

out = {"marking": MARK, "verifier": "verify15_rev4.py", "head": git("rev-parse", "HEAD").stdout.strip(), "remote_checks": REMOTE,
       "passed": sum(c["pass"] for c in checks), "total": len(checks), "seconds": round(time.time() - t0),
       "checks": checks}
print(json.dumps(out, indent=1, ensure_ascii=False))
sys.exit(0 if out["passed"] == out["total"] else 1)
