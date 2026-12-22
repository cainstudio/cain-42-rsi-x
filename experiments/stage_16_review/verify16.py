"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 16: dedicated offline verifier for the review-preparation package.
Usage: python3 -I -B experiments/stage_16_review/verify16.py <repo_root> [--remote]
Checks integrity, consistency with the verified rev4 record and the rev5 roadmap, that no decision, signature,
reviewer or approval is filled in, and that nothing earlier changed. A pass is not a review and not validation."""
import hashlib, json, os, re, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ".")
REMOTE = "--remote" in sys.argv
S16 = os.path.join(ROOT, "experiments/stage_16_review")
SP = os.path.join(ROOT, "experiments/stage_15_proposal")
MARK = "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED"
EXACT = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED"
WORDS = ["VERIFIED", "PROPOSED", "OPEN", "NOT TESTABLE", "NOT AUTHORIZED"]
REV5 = "e96baed1957b8867a09781d3c510ecd1bcb1f74b"; REV4 = "884c80cf8c3eda6ea85860d928e393a90295d89d"
REV3 = "111107e78ef323bd7726e0e29b871917e8608242"; ST14 = "171aca5dc2006e7901f456578753026236a63076"
MAIN_BASE = "7a138bed36880f92a1f70f0ff16bd1a6be408a74"
DOCS_BRANCH, DOCS_COMMIT = "docs-stage15-rev5-public-status-2026-12-22", "b66229850da9fdf0effa657ac15b6d062f6588ca"
BRANCH = "campaign-governed-rsi-stage16-review-2026-12-22"
MANIFEST = "STAGE16_SHA256SUMS.txt"
DOCS = ["STAGE16_REPORT.md", "STAGE16_RESEARCH_ARCHITECTURE_PROPOSAL.md", "BLOCKER_TRACEABILITY_MATRIX.md",
        "reviewer_recruitment/REVIEWER_INVITATION.md", "reviewer_recruitment/REVIEWER_DISCLOSURE_FORM.md",
        "reviewer_recruitment/REVIEWER_RESPONSE_TEMPLATE.md", "operator/OPERATOR_ONBOARDING_AND_DECISION_PROCEDURE.md"]
PS = "public_surfaces/"
EXPECTED = set(DOCS) | {MANIFEST, "verify16.py", "build_traceability16.py", "BLOCKER_TRACEABILITY_MATRIX.json",
    "baseline/STAGE16_BASELINE_RECORD.json", "baseline/baseline_console_log.txt",
    "baseline/rev5_verifier_rerun_e96baed_remote_39of40_FAIL_stale_main_pin.json",
    PS + "README.md", PS + "check_public_surfaces16.py", PS + "run1_docs_branch_uncommitted_FAIL_11of12_check_false_positive.json",
    PS + "run2_main_8e4c908_BEFORE_2of12.json", PS + "run3_docs_branch_pre_commit_PASS_12of12.json",
    PS + "run4_NEGATIVE_CONTROL_tampered_README_EXPECTED_FAIL_9of12.json"}
checks = []
def check(name, ok, detail=""):
    checks.append({"check": name, "pass": bool(ok), **({"detail": str(detail)[:600]} if detail and not ok else {})})
def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)
rd = lambda p: open(os.path.join(S16, p), encoding="utf-8").read()
J = lambda p: json.load(open(os.path.join(S16, p)))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()

# 1. inventory, manifest
found = {os.path.relpath(os.path.join(d, f), S16) for d, _, fs in os.walk(S16) for f in fs}
check("inventory is exactly the expected file set", found == EXPECTED, {"missing": sorted(EXPECTED - found), "extra": sorted(found - EXPECTED)})
man = dict(reversed(l.split(None, 1)) for l in open(os.path.join(S16, MANIFEST)).read().splitlines() if l.strip())
man = {k.strip(): v for k, v in man.items()}
want = {f"experiments/stage_16_review/{f}" for f in EXPECTED - {MANIFEST}}
check("manifest covers every other file", set(man) == want, {"missing": sorted(want - set(man)), "extra": sorted(set(man) - want)})
bad = [p for p, h in man.items() if not os.path.exists(os.path.join(ROOT, p)) or sha(os.path.join(ROOT, p)) != h]
check("manifest SHA-256 values match", not bad, bad)
# 2. markings and status
check("review marking on every document, script and record", all(MARK in rd(f) for f in DOCS + ["verify16.py", "build_traceability16.py", PS + "README.md", PS + "check_public_surfaces16.py"])
      and J("baseline/STAGE16_BASELINE_RECORD.json")["marking"] == MARK and J("BLOCKER_TRACEABILITY_MATRIX.json")["marking"] == MARK)
check("exact five-part public status string in every document", all(EXACT in rd(d) for d in DOCS), [d for d in DOCS if EXACT not in rd(d)])
check("all five status words in every document", all(all(w in rd(d) for w in WORDS) for d in DOCS), [d for d in DOCS if not all(w in rd(d) for w in WORDS)])
POS = re.compile(r"(AGI|SECOND-ORDER RSI|LEVEL E|INDEPENDENT EXTERNAL REPLICATION|\bRSI)\s*:\s*\**\s*(ESTABLISHED|SUPPORTED|ACHIEVED|DEMONSTRATED|VERIFIED)\b")
check("no positive status claim", not any(POS.search(rd(d)) for d in DOCS))
ALL = "".join(rd(d) for d in DOCS)
check("no claim that external review or replication has happened",
      not re.search(r"(?<!no )(?<!not )\b(external|independent) (review|replication) (has been |was )?(completed|passed|approved|obtained)", ALL, re.I))
# 3. reviewer package
inv, dis, rsp = rd(DOCS[3]), rd(DOCS[4]), rd(DOCS[5])
check("invitation: exact branch and full commit, brief and Q1-Q14",
      "campaign-governed-rsi-stage15-rev5-handoff-2026-12-22" in inv and REV5 in inv and "STAGE15_EXTERNAL_REVIEW_HANDOFF.md" in inv and "Q1–Q14" in inv)
check("invitation: names X4, X6, X11-X16 and the X8 second-order limit",
      all(f"**{x}" in inv for x in ("X4", "X6", "X11", "X12", "X13", "X14", "X15", "X16")) and "X8, NOT TESTABLE" in inv and "cannot establish second-order RSI" in inv)
check("invitation: asks for reasoning, evidence, alternative analyses and explicit rejection",
      all(s in inv for s in ("Written reasoning and evidence", "alternative analyses", "Explicit rejection")))
check("invitation: no reviewer invented (recruitment log empty)", "**No reviewer has been invited or identified.**" in inv)
check("disclosure form: conflicts, prior involvement, funding, expertise; blank signature",
      all(s in dis for s in ("Prior involvement", "funding", "Relevant expertise", "Payment or honorarium")) and re.search(r"Signature \(your own, written by you\), date:\s*\n", dis))
check("response template preserves dissent (authors cannot close disagreements)",
      "The authors cannot close a disagreement themselves." in rsp and "A disagreement is never deleted." in rsp and "UNRESOLVED" in rsp)
# 4. operator procedure
op = rd(DOCS[6])
secs = re.split(r"^### (D\d)", op, flags=re.M)
blocks = {secs[i]: secs[i + 1] for i in range(1, len(secs), 2)}
check("operator: D1-D9 each present once", sorted(blocks) == [f"D{i}" for i in range(1, 10)], sorted(blocks))
need = ["Invalid or premature if", "Rationale:", "Operator identity (published key fingerprint):", "Date:", "Signature:", "Compute"]
miss = {k: [n for n in need if n not in v] for k, v in blocks.items() if any(n not in v for n in need)}
miss.update({k: miss.get(k, []) + ["missing evidence"] for k, v in blocks.items() if k in [f"D{i}" for i in range(1, 8)] and "Missing evidence" not in v})
check("operator: every decision has alternatives' consequences, missing evidence, invalidity conditions, and rationale/identity/date/signature fields", not miss, miss)
fields = [l for l in op.splitlines() if re.match(r"^(Decision\b|Rationale:|Operator identity \(published key fingerprint\):|Date:|Signature:|Conditions verified by)", l)]
check("operator: every decision, rationale, identity, date and signature field is empty (no defaults, no prefill)",
      len(fields) >= 45 and all(l.rstrip().endswith(":") for l in fields), [l for l in fields if not l.rstrip().endswith(":")][:5])
check("operator: states no operator identified, no default selected, decisions before preregistration",
      "No operator has been identified." in op and "have not selected a default" in op and "before preregistration" in op and "| D1–D9 | — | — (no operator identified) | — | — |" in op)
check("operator: numbers agree with the rev5 docket", all(s in op for s in ("0.805", "0.839", "0.503", "0.253", "0.147", "0.202", "32.9%", "18.1%", "0.067", "0.041", "0.47", "+3.96 M runs", "+6.96 M runs", "10.31 M")))
# 5. traceability
tmp = tempfile.mkdtemp()
try:
    os.makedirs(os.path.join(tmp, "stage_16_review")); shutil.copy(os.path.join(S16, "build_traceability16.py"), os.path.join(tmp, "stage_16_review"))
    os.symlink(SP, os.path.join(tmp, "stage_15_proposal"))
    r = subprocess.run([sys.executable, "-I", "-B", os.path.join(tmp, "stage_16_review/build_traceability16.py")], capture_output=True, text=True)
    same = r.returncode == 0 and all(open(os.path.join(tmp, "stage_16_review", f), "rb").read() == open(os.path.join(S16, f), "rb").read()
                                     for f in ("BLOCKER_TRACEABILITY_MATRIX.json", "BLOCKER_TRACEABILITY_MATRIX.md"))
finally:
    shutil.rmtree(tmp)
check("traceability matrix (JSON and Markdown) regenerates byte-identically from its builder", same, r.stderr[-300:])
tm = {b["id"]: b for b in J("BLOCKER_TRACEABILITY_MATRIX.json")["blockers"]}
rec = {b["id"]: b["status"] for b in json.load(open(os.path.join(SP, "rev4/STAGE15_REV4_RECORD.json")))["blockers"]}
check("traceability statuses equal the verified rev4 record", {k: v["status"] for k, v in tm.items()} == rec)
road = {}
for ln in open(os.path.join(SP, "rev5_handoff/STAGE15_CORRECTIVE_ACTION_ROADMAP.md"), encoding="utf-8").read().splitlines():
    m = re.match(r"\|\s*(X\d+)\s*\|", ln)
    if m:
        road[m.group(1)] = [c.strip() for c in ln.strip().strip("|").split("|")][2].replace("*", "")
check("traceability gates equal the rev5 roadmap (G1: X2 X3 X7 X10 X15 X16; G2: X4 X5 X6 X9 X11-X14; G3: X1; G∞: X8)",
      {k: v["gate"] for k, v in tm.items()} == road and sorted((k for k, v in road.items() if v == "G1"), key=lambda x: int(x[1:])) == ["X2", "X3", "X7", "X10", "X15", "X16"], road)
check("traceability: only X7 solvable by code alone; X8 NOT TESTABLE; every row has evidence, role, inputs, acceptance test, consequence",
      [k for k, v in tm.items() if v["solvable_by_code_alone"]] == ["X7"] and tm["X8"]["status"] == "NOT TESTABLE" and
      all(all(v[f] for f in ("status_evidence", "responsible", "inputs_and_authorization", "acceptance_test", "if_unresolved")) for v in tm.values()))
ev = [v["status_evidence"].split(" ")[0].rstrip(";,") for v in tm.values()]
check("traceability evidence paths resolve", all(os.path.exists(os.path.join(ROOT, p)) for p in ev), [p for p in ev if not os.path.exists(os.path.join(ROOT, p))])
# 6. research architecture
ar = rd(DOCS[1])
lv = re.split(r"^### (L\d)", ar, flags=re.M); lvb = {lv[i]: lv[i + 1] for i in range(1, len(lv), 2)}
fld = ["**Comparison:**", "**Unit:**", "**Controls:**", "**Leakage:**", "**Threshold:**", "**Compute:**", "**Failure:**", "**Independent verification:**"]
check("architecture: L1-L4 each define comparison, unit, controls, leakage, threshold, compute, failure, independent verification",
      sorted(lvb) == ["L1", "L2", "L3", "L4", "L5"] and all(all(f in lvb[l] for f in fld) for l in ("L1", "L2", "L3", "L4")),
      {l: [f for f in fld if f not in lvb.get(l, "")] for l in ("L1", "L2", "L3", "L4")})
check("architecture: L5 NOT TESTABLE and no compute to be spent on it; everything PROPOSED; nothing implemented",
      "NOT TESTABLE at current budget (X8)" in lvb.get("L5", "") and "no compute is to be spent on L5" in lvb.get("L5", "") and
      "Everything in this document is PROPOSED" in ar and "No mechanism described here is implemented" in ar)
check("architecture: designed to show absence (TOST failure criteria at every level)", all("TOST" in lvb[l] for l in ("L1", "L2", "L3", "L4")))
# 7. baseline and public surfaces records
b = J("baseline/STAGE16_BASELINE_RECORD.json"); rr = J("baseline/rev5_verifier_rerun_e96baed_remote_39of40_FAIL_stale_main_pin.json")
check("baseline: every fact verified; rev5 rerun 39/40 with only the stale main pin failing (preserved)",
      all(b["verified"].values()) and rr["head"] == REV5 and rr["passed"] == 39 and [c["check"] for c in rr["checks"] if not c["pass"]] == ["remote: main unchanged (7a138be)"])
p = lambda f: J(PS + f)
fails = lambda d: [c["check"] for c in d["checks"] if not c["pass"]]
check("public-surface records: before 2/12, docs 12/12, negative control fails exactly the 3 tampered checks, failed run kept",
      p("run2_main_8e4c908_BEFORE_2of12.json")["passed"] == 2 and p("run3_docs_branch_pre_commit_PASS_12of12.json")["passed"] == 12 and
      fails(p("run4_NEGATIVE_CONTROL_tampered_README_EXPECTED_FAIL_9of12.json")) == ["exact status string in README", "X1–X7 and X9–X16 OPEN", "no positive status claim on any public surface"]
      and p("run1_docs_branch_uncommitted_FAIL_11of12_check_false_positive.json")["passed"] == 11)
# 8. preservation
diff = git("diff", "--name-only", REV5, "HEAD").stdout.split()
check("e96baed is an ancestor and only experiments/stage_16_review(_history) changed since (rev5, rev4, rev3, rev2, v1, Stage 14 untouched)",
      git("merge-base", "--is-ancestor", REV5, "HEAD").returncode == 0 and all(x.startswith(("experiments/stage_16_review/", "experiments/stage_16_review_history/")) for x in diff),
      [x for x in diff if not x.startswith(("experiments/stage_16_review/", "experiments/stage_16_review_history/"))])
for d, m in (("rev5_handoff", "STAGE15_REV5_HANDOFF_SHA256SUMS.txt"), ("rev4", "STAGE15_REV4_SHA256SUMS.txt"), ("rev3", "MANIFEST_SHA256.txt"), ("rev2", "MANIFEST_SHA256.txt")):
    cwd = ROOT if d == "rev5_handoff" else os.path.join(SP, d)
    mp = os.path.join(SP, d, m) if d == "rev5_handoff" else m
    r = subprocess.run(["sha256sum", "-c", "--quiet", mp], cwd=cwd, capture_output=True)
    check(f"{d} manifest still verifies", r.returncode == 0, r.stdout.decode()[-300:])
r = subprocess.run(["sha256sum", "-c", "--quiet", "experiments/stage_14/EVIDENCE_SHA256SUMS.txt"], cwd=ROOT, capture_output=True)
check("Stage 14 evidence manifest still verifies", r.returncode == 0)
check("Stage 14 tree identical to 171aca5; rev3 tree identical to 111107e",
      git("diff", "--quiet", ST14, "HEAD", "--", "experiments/stage_14").returncode == 0 and
      git("diff", "--quiet", REV3, "HEAD", "--", "experiments/stage_15_proposal/rev3", "experiments/stage_15_proposal/rev3_audit_history", "experiments/stage_15_proposal/rev2").returncode == 0)
SECRET = re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
hits = [x for x in diff if os.path.isfile(os.path.join(ROOT, x)) and SECRET.search(open(os.path.join(ROOT, x), errors="ignore").read())]
check("no credentials or private keys added", not hits, hits)
# 9. remote
if REMOTE:
    heads = {l.split()[1].replace("refs/heads/", ""): l.split()[0] for l in git("ls-remote", "origin").stdout.splitlines() if "refs/heads/" in l}
    head = git("rev-parse", "HEAD").stdout.strip()
    check("remote: Stage 16 branch head equals the checked-out commit", heads.get(BRANCH) == head, (heads.get(BRANCH), head))
    check("remote: rev5 (e96baed), rev4 (884c80c), rev3 (111107e), Stage 14 (171aca5) branches unchanged",
          heads.get("campaign-governed-rsi-stage15-rev5-handoff-2026-12-22") == REV5 and heads.get("campaign-governed-rsi-stage15-rev4-review-2026-12-22") == REV4
          and heads.get("campaign-governed-rsi-stage15-review-2026-12-21") == REV3 and heads.get("campaign-governed-rsi-stage14-2026-12-21") == ST14)
    f1 = git("fetch", "-q", "origin", f"+refs/heads/main:refs/remotes/v16/main", f"+refs/heads/{DOCS_BRANCH}:refs/remotes/v16/docs")
    md = git("diff", "--name-only", MAIN_BASE, "refs/remotes/v16/main").stdout.split()
    check("remote: main descends from 7a138be and has changed no experiments/ path since (checked by content, not a pinned hash)",
          f1.returncode == 0 and git("merge-base", "--is-ancestor", MAIN_BASE, "refs/remotes/v16/main").returncode == 0 and not any(x.startswith("experiments/") for x in md), md)
    check("remote: docs branch head is b662298 and changes only README, EVIDENCE_INDEX, investors/, verification/SHA256SUMS.txt",
          heads.get(DOCS_BRANCH) == DOCS_COMMIT and set(git("diff", "--name-only", "refs/remotes/v16/docs^", "refs/remotes/v16/docs").stdout.split()) <=
          {"README.md", "EVIDENCE_INDEX.md", "verification/SHA256SUMS.txt"} | {f"investors/{x}" for x in ("README.md", "KEY_FINDINGS.md", "EVIDENCE_CATALOG.md", "CLAIMS_AND_LIMITS.md", "VERIFY.md")})
    t = tempfile.mkdtemp()
    try:
        subprocess.run(f"git -C '{ROOT}' archive refs/remotes/v16/docs README.md EVIDENCE_INDEX.md investors | tar -x -C '{t}'", shell=True, check=True)
        r = subprocess.run([sys.executable, "-I", "-B", os.path.join(S16, PS + "check_public_surfaces16.py"), t], capture_output=True, text=True)
        d = json.loads(r.stdout)
    finally:
        shutil.rmtree(t)
    check("remote: public-surface check passes on the published docs branch", r.returncode == 0 and d["passed"] == d["total"], fails(d))
check("working tree clean", git("status", "--porcelain").stdout.strip() == "", git("status", "--porcelain").stdout)
out = {"marking": MARK, "verifier": "verify16.py", "head": git("rev-parse", "HEAD").stdout.strip(), "remote_checks": REMOTE,
       "passed": sum(c["pass"] for c in checks), "total": len(checks), "checks": checks}
print(json.dumps(out, indent=1, ensure_ascii=False))
sys.exit(0 if out["passed"] == out["total"] else 1)
