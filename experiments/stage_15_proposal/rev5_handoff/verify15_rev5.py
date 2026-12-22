"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 15 rev5: dedicated offline verifier for the external-review handoff package.

Usage: python3 -I -B experiments/stage_15_proposal/rev5_handoff/verify15_rev5.py <repo_root> [--remote]
It does not re-run the rev4 analyses (that is verify15_rev4.py's job); it checks that the handoff is complete,
intact, consistent with the verified rev4 outputs, leaves every decision and signature empty, and changes
nothing that came before. Exit code 0 only if every check passes. A pass is not a review."""
import hashlib, json, os, re, subprocess, sys
sys.dont_write_bytecode = True

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ".")
REMOTE = "--remote" in sys.argv
SP = os.path.join(ROOT, "experiments/stage_15_proposal")
R5 = os.path.join(SP, "rev5_handoff")
R4 = os.path.join(SP, "rev4")
MARK = "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED"
REV4_HEAD = "884c80cf8c3eda6ea85860d928e393a90295d89d"
REV3_HEAD = "111107e78ef323bd7726e0e29b871917e8608242"
STAGE14 = "171aca5dc2006e7901f456578753026236a63076"
MAIN = "7a138bed36880f92a1f70f0ff16bd1a6be408a74"
BRANCH = "campaign-governed-rsi-stage15-rev5-handoff-2026-12-22"
STATUS_LINES = ["AGI: NOT ESTABLISHED", "RSI: EXPERIMENTAL", "LEVEL E: NOT ESTABLISHED", "SECOND-ORDER RSI: NOT SUPPORTED",
                "INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED"]
WORDS = ["VERIFIED", "PROPOSED", "OPEN", "NOT TESTABLE", "NOT AUTHORIZED"]
DOCS = ["STAGE15_EXTERNAL_REVIEW_HANDOFF.md", "STAGE15_EXTERNAL_REVIEW_QUESTIONS.md",
        "STAGE15_INDEPENDENT_OPERATOR_DECISION_DOCKET.md", "STAGE15_CORRECTIVE_ACTION_ROADMAP.md"]
MANIFEST = "STAGE15_REV5_HANDOFF_SHA256SUMS.txt"
EXPECTED = set(DOCS) | {MANIFEST, "verify15_rev5.py", "phase1/PHASE1_REV4_HEAD_RECORD.json",
                        "phase1/rev4_verifier_anonymous_github_clone_884c80c.json", "phase1/phase1_console_log.txt"}
checks = []


def check(name, ok, detail=""):
    checks.append({"check": name, "pass": bool(ok), **({"detail": str(detail)[:600]} if detail and not ok else {})})


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)


rd = lambda p: open(os.path.join(R5, p), encoding="utf-8").read()
J4 = lambda p: json.load(open(os.path.join(R4, p)))
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()

# 1. inventory and manifest
found = {os.path.relpath(os.path.join(d, f), R5) for d, _, fs in os.walk(R5) for f in fs}
check("handoff inventory is exactly the expected file set", found == EXPECTED, {"missing": sorted(EXPECTED - found), "extra": sorted(found - EXPECTED)})
man = {}
for ln in open(os.path.join(R5, MANIFEST)).read().splitlines():
    if ln.strip():
        h, p = ln.split(None, 1); man[p.strip()] = h
hand = {f"experiments/stage_15_proposal/rev5_handoff/{f}" for f in EXPECTED - {MANIFEST}}
hist = {f"experiments/stage_15_proposal/rev4_audit_history/{f}" for f in os.listdir(os.path.join(SP, "rev4_audit_history"))}
check("manifest covers every handoff file and every rev4_audit_history file (incl. the two added in 884c80c)",
      set(man) == hand | hist, {"missing": sorted((hand | hist) - set(man)), "extra": sorted(set(man) - hand - hist)})
bad = [p for p, h in man.items() if not os.path.exists(os.path.join(ROOT, p)) or sha(os.path.join(ROOT, p)) != h]
check("manifest SHA-256 values match", not bad, bad)
# 2. markings, status lines, words, no positive claims
check("every handoff document and the verifier carry the review marking",
      all(MARK in rd(f) for f in DOCS + ["verify15_rev5.py"]) and json.load(open(os.path.join(R5, "phase1/PHASE1_REV4_HEAD_RECORD.json")))["marking"] == MARK)
check("all five public status lines in every document", all(all(s in rd(d) for s in STATUS_LINES) for d in DOCS),
      [d for d in DOCS if not all(s in rd(d) for s in STATUS_LINES)])
check("all five status words in every document", all(all(w in rd(d) for w in WORDS) for d in DOCS))
POS = re.compile(r"(AGI|SECOND-ORDER RSI|LEVEL E|INDEPENDENT EXTERNAL REPLICATION|RSI)\s*:\s*(ESTABLISHED|SUPPORTED|ACHIEVED|DEMONSTRATED|VERIFIED)\b")
check("no positive status claim", not any(POS.search(rd(d)) for d in DOCS))
# 3. required content
H, Q, D, R = (rd(x) for x in DOCS)
sections = ["Research question and hypotheses", "Stage 14 findings", "Stage 15 design", "decision rules", "Sample sizes and compute",
            "τ", "Gate", "Missing", "error control", "Underpowered", "signature", "Inheritance", "Transfer of improvement capability",
            "custody", "Integrity", "Governance", "Blocker register", "Exact versions"]
check("handoff covers every required topic", all(s.lower() in H.lower() for s in sections), [s for s in sections if s.lower() not in H.lower()])
check("handoff names X4, X6, X11, X12, X13, X14, X15, X16 as the most consequential concerns, and X1-X3 as unresolved",
      all(f"**{x}**" in H for x in ("X4", "X6", "X11", "X12", "X13", "X14", "X15", "X16")) and "X1, X2, X3 remain unresolved" in H)
check("handoff states the design may need substantial revision", "substantial revision" in H)
check("handoff states no independent human has reviewed anything", "No independent human has reviewed any of it." in H)
qs = [f"| Q{i} |" for i in range(1, 15)]
check("questions Q1-Q14 all present", all(q in Q for q in qs), [q for q in qs if q not in Q])
check("questions require written reasoning and evidence, and allow rejecting the design",
      "written reasoning" in Q and "evidence" in Q and "reject the premise of any question, or the whole design" in Q)
check("questions: review record is empty", "**No external review has taken place.**" in Q)
dks = [f"## D{i}." for i in range(1, 10)]
check("docket has decisions D1-D9 (X4, X11, X12, X13, X14, X15, X16, pilot, confirmatory)",
      all(k in D for k in dks) and all(x in D for x in ("X4", "X11", "X12", "X13", "X14", "X15", "X16", "Pilot authorization", "Confirmatory experiment")))
sig = re.findall(r"^Signature, date:(.*)$", D, re.M)
dec = re.findall(r"^Operator decision[^:\n]*:(.*)$", D, re.M) + re.findall(r"^(?:Pilot|Confirmatory experiment) authorized \(yes / no\):(.*)$", D, re.M)
rat = re.findall(r"^Rationale:(.*)$", D, re.M)
check("docket: 9 signature, 9 decision and 9 rationale fields, all empty (nothing chosen or signed on the operator's behalf)",
      len(sig) == 9 and len(dec) == 9 and len(rat) == 9 and all(x.strip() == "" for x in sig + dec + rat), (len(sig), len(dec), len(rat)))
for x in ("Available", "Statistical", "Scientific", "Compute", "Risks", "Required evidence"):
    pass
rows_ok = all(D.count(f"| {k}") >= 7 for k in ("Statistical", "Scientific", "Compute", "Risks", "Required evidence"))
check("docket: every option table gives statistical, scientific and compute consequences, risks and required evidence", rows_ok)
check("docket: states no operator identified and decision log empty",
      "no independent operator has been identified" in D and "| D1–D9 | — | — (none identified) | — | — |" in D)
# 4. roadmap classification
rm = {}
for ln in R.splitlines():
    m = re.match(r"\|\s*(X\d+)\s*\|", ln)
    if m:
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        rm.setdefault(c[0], []).append(c[2].replace("*", ""))
check("roadmap classifies every blocker X1-X16 exactly once", set(rm) == {f"X{i}" for i in range(1, 17)} and all(len(v) == 1 for v in rm.values()), rm)
check("roadmap gates valid; X8 is G∞ and NOT TESTABLE; X1-X3 not before review; G0 empty",
      all(v[0] in ("G1", "G2", "G3", "G∞") for v in rm.values()) and rm.get("X8") == ["G∞"] and
      "X8 stays NOT TESTABLE under the current Stage 15 budget" in R and "cannot establish second-order RSI" in R and "**G0 is empty.**" in R, rm)
# 5. consistency with the rev4 record and outputs
rec = J4("STAGE15_REV4_RECORD.json")
recs = {b["id"]: b["status"] for b in rec["blockers"]}
hs = {}
sec9 = H.split("## 9. Blocker register")[1].split("## 10.")[0]
for ln in sec9.splitlines():
    m = re.match(r"\|\s*(X\d+)\s*\|", ln)
    if m:
        c = [x.strip() for x in ln.strip().strip("|").split("|")]
        hs[c[0]] = c[2]
check("handoff blocker register equals the verified rev4 record (all 16 IDs and statuses)", hs == recs, {"handoff": hs, "record": recs})
sa, dr, gc, sg = J4("stat_audit15_rev4_output.json"), J4("decision_rules15_rev4_output.json"), J4("gate_calibration15_rev4_output.json"), J4("signature15_rev4_output.json")
f3 = lambda v: f"{v:.3f}"; pct = lambda v: f"{100 * v:.1f}%"
st, jp, real = sa["single_test_power"], sa["joint_power"]["sd_x1.0"], sg["stage13_library_primitives"]
P = lambda s, m: dr["scenarios"][s][f"theta_{m}x_SESOI"]["P_SUPPORTED"]
exp = [
    (H, f3(st["H2b_second_or_later_retains"]["sd_x1.0"]["power_exact_sim"])), (H, f3(jp["H5_three_controls_n88"])),
    (H, f3(sa["multiplicity"]["least_favourable_directional_bound"])), (H, f3(sa["H8"]["power_n131_exact_sim"])),
    (H, f'{sa["H8"]["n_for_0.8"]} donors needed'), (H, pct(gc["worst_P_accept_at_p0.05_with_clustering"]["naive"])),
    (H, pct(gc["worst_P_accept_at_p0.05_with_clustering"]["deff"])),
    (H, pct(real["old_rule_d_le_1_of_12"]["false_match_share_of_predicted_dups"])), (H, pct(real["old_rule_d_le_1_of_12"]["false_separation_share_of_functional_dups"])),
    (H, pct(real["hi_res_rule"]["false_match_share_of_predicted_dups"])), (H, pct(real["hi_res_rule"]["false_separation_share_of_functional_dups"])),
    (H, f'0.80 → {f3(sa["missing_data"]["missing_0.025"]["H2a_n82"]["both_required"])[:4]}'),
    (H, f'| {f3(P("H2a_n82", "1.0")["A"] + 1e-9)} | {f3(P("H2a_n82", "1.0")["B"])} |'),
    (H, f'| {f3(P("R5_H6abc_n131", "1.0")["A"])} | {f3(P("R5_H6abc_n131", "1.0")["B"])} |'),
    (D, f3(sa["multiplicity"]["least_favourable_directional_bound"])), (D, pct(real["old_rule_d_le_1_of_12"]["false_match_share_of_predicted_dups"])),
    (D, f'{f3(P("R5_H6abc_n131", "1.0")["A"])}'), (D, f'{f3(P("R5_H6abc_n131", "1.0")["B"])}'),
    (D, f'+{8 * (st["H2b_second_or_later_retains"]["n_for_power_0.8"]["sd_x1.0"] - 82) * 12 * 1648 / 1e6:.2f} M runs'),
    (D, f'+{8 * (st["H2a_gain_g4_to_g12"]["n_for_power_0.8"]["sd_x1.25"] - 82) * 12 * 1648 / 1e6:.2f} M runs'),
    (R, f'+{8 * (st["H2b_second_or_later_retains"]["n_for_power_0.8"]["sd_x1.0"] - 82) * 12 * 1648 / 1e6:.2f} M runs'),
    (Q, f3(sa["H8"]["power_n131_exact_sim"])), (Q, f3(jp["H5_three_controls_n88"])),
]
badn = [s for doc, s in exp if s not in doc]
check("key numbers in the handoff, docket, roadmap and questions match the verified rev4 outputs", not badn, badn)
cc = sa["missing_data"]
ccs = " / ".join(f'{cc[k]["H2a_n82"]["complete_case"]:.2f}' for k in ("missing_0.0", "missing_0.0125", "missing_0.025", "missing_0.05"))
check("docket complete-case figures match the output", ccs in D, ccs)
# 6. references
refs = set()
for d in DOCS:
    refs |= set(re.findall(r"`([A-Za-z0-9_./-]+\.(?:md|py|json|jsonl|txt))`", rd(d)))
def res(r):
    r2 = r.replace("…", "")
    return any(os.path.exists(os.path.normpath(os.path.join(b, r2))) for b in (R5, SP, ROOT))
unres = sorted(r for r in refs if not res(r))
check("all backticked file references resolve", not unres, unres)
# 7. Phase 1 record
p1 = json.load(open(os.path.join(R5, "phase1/PHASE1_REV4_HEAD_RECORD.json")))
v4 = json.load(open(os.path.join(R5, "phase1/rev4_verifier_anonymous_github_clone_884c80c.json")))
check("Phase 1: rev4 head 884c80c verified 40/40 from an anonymous GitHub clone with remote checks",
      all(p1["checks"].values()) and p1["verified_head"] == REV4_HEAD and v4["head"] == REV4_HEAD and v4["passed"] == v4["total"] == 40 and v4["remote_checks"])
# 8. preservation
anc = git("merge-base", "--is-ancestor", REV4_HEAD, "HEAD").returncode == 0
diff = git("diff", "--name-only", REV4_HEAD, "HEAD").stdout.split()
outside = [p for p in diff if not p.startswith("experiments/stage_15_proposal/rev5_handoff")]
check("884c80c is an ancestor of HEAD and only rev5_handoff* paths changed since (rev4, rev4 history, rev3, rev2, v1, Stage 14 untouched)", anc and not outside, outside)
check("rev3 and its audit history unchanged since 111107e", git("diff", "--quiet", REV3_HEAD, "HEAD", "--", "experiments/stage_15_proposal/rev3",
      "experiments/stage_15_proposal/rev3_audit_history", "experiments/stage_15_proposal/rev2", "experiments/stage_15_proposal/STAGE_15_PREREG_PROPOSAL.md").returncode == 0)
check("Stage 14 tree identical to 171aca5", git("diff", "--quiet", STAGE14, "HEAD", "--", "experiments/stage_14").returncode == 0)
for d, m in (("rev4", "STAGE15_REV4_SHA256SUMS.txt"), ("rev3", "MANIFEST_SHA256.txt"), ("rev2", "MANIFEST_SHA256.txt")):
    r = subprocess.run(["sha256sum", "-c", "--quiet", m], cwd=os.path.join(SP, d), capture_output=True)
    check(f"{d} manifest still verifies", r.returncode == 0, r.stdout.decode()[-300:])
r = subprocess.run(["sha256sum", "-c", "--quiet", "experiments/stage_14/EVIDENCE_SHA256SUMS.txt"], cwd=ROOT, capture_output=True)
check("Stage 14 evidence manifest still verifies", r.returncode == 0)
check("rev4 record still says nothing authorized, nothing run, no reviewers", rec["authorization"]["experiments_run_in_rev4"] == 0 and
      set(rec["authorization"][k] for k in ("freeze", "grant", "pilot", "confirmatory")) == {"NOT AUTHORIZED"} and set(rec["human_review"].values()) == {0})
# 9. secrets
SECRET = re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
hits = [p for p in diff if os.path.isfile(os.path.join(ROOT, p)) and SECRET.search(open(os.path.join(ROOT, p), errors="ignore").read())]
check("no credentials or private keys added since 884c80c", not hits, hits)
# 10. remote
if REMOTE:
    heads = {l.split()[1].replace("refs/heads/", ""): l.split()[0] for l in git("ls-remote", "origin").stdout.splitlines() if "refs/heads/" in l}
    head = git("rev-parse", "HEAD").stdout.strip()
    check("remote: handoff branch head equals the checked-out commit", heads.get(BRANCH) == head, (heads.get(BRANCH), head))
    check("remote: rev4 branch unchanged (884c80c)", heads.get("campaign-governed-rsi-stage15-rev4-review-2026-12-22") == REV4_HEAD)
    check("remote: rev3 branch unchanged (111107e)", heads.get("campaign-governed-rsi-stage15-review-2026-12-21") == REV3_HEAD)
    check("remote: Stage 14 branch unchanged (171aca5)", heads.get("campaign-governed-rsi-stage14-2026-12-21") == STAGE14)
    check("remote: main unchanged (7a138be)", heads.get("main") == MAIN, heads.get("main"))
check("working tree clean", git("status", "--porcelain").stdout.strip() == "", git("status", "--porcelain").stdout)
out = {"marking": MARK, "verifier": "verify15_rev5.py", "head": git("rev-parse", "HEAD").stdout.strip(), "remote_checks": REMOTE,
       "passed": sum(c["pass"] for c in checks), "total": len(checks), "checks": checks}
print(json.dumps(out, indent=1, ensure_ascii=False))
sys.exit(0 if out["passed"] == out["total"] else 1)
