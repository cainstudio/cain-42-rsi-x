#!/usr/bin/env python3
"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 17 verifier. Usage: python3 -I -B experiments/stage_17/verify17.py <repo_root> [--remote]
Checks that the Stage 17 package is complete and intact, that every decision, reviewer and contact record is empty
(or, if filled, properly evidenced), that no blocker is closed, that history is preserved, and (with --remote) that
the published branches are where they should be. Exit 0 only if every check passes. A pass is not a review."""
import ast, fnmatch, hashlib, json, os, re, subprocess, sys
sys.dont_write_bytecode = True

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ".")
REMOTE = "--remote" in sys.argv
S17 = os.path.join(ROOT, "experiments/stage_17")
KIT = os.path.join(ROOT, "independent_audit")
MARK = "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED"
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED"
BASE = "a7e0d06bb61d084885254bbccca819eb39bc2f16"          # verified Stage 16 head
MAIN_PIN = "8d5794d04188cc906ccc46b09b8f0f6463a95ac9"      # main when Stage 17 started
BRANCH = "campaign-governed-rsi-stage17-independent-audit-2026-12-22"
PROTECTED = {"campaign-governed-rsi-stage16-review-2026-12-22": BASE,
             "campaign-governed-rsi-stage15-rev5-handoff-2026-12-22": "e96baed1957b8867a09781d3c510ecd1bcb1f74b",
             "campaign-governed-rsi-stage15-rev4-review-2026-12-22": "884c80cf8c3eda6ea85860d928e393a90295d89d",
             "campaign-governed-rsi-stage15-review-2026-12-21": "111107e78ef323bd7726e0e29b871917e8608242",
             "campaign-governed-rsi-stage14-2026-12-21": "171aca5dc2006e7901f456578753026236a63076",
             "campaign-governed-rsi-stage17-rev5-verifier-diagnosis-2026-12-22": "a0145271c26318c486c5df22d707f71079736571"}
DOC_ALLOW = ["README.md", "EVIDENCE_INDEX.md", "investors/*.md", "verification/SHA256SUMS.txt"]
PINNED_EXTRA = {".github/workflows/independent-audit.yml": "8378a1dac4680611b5d7c4d5c6205bc9b20ef691"}  # allowed on main only with exactly this git blob id; until 2026-12-23: fb35c5b006a3b2422af5d53e3391f0aa9d3da354
ADDED_ALLOW = ["experiments/stage_17/*", "experiments/stage_17_history/*", "independent_audit/*", "INDEPENDENT_AUDIT.md"]
MANIFEST = "experiments/stage_17/STAGE17_SHA256SUMS.txt"
checks = []


def check(name, ok, detail=""):
    checks.append({"check": name, "pass": bool(ok), **({"detail": str(detail)[:600]} if detail and not ok else {})})


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)


def J(p):
    return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))


# 1. manifest
ent = [l.split(None, 1) for l in open(os.path.join(ROOT, MANIFEST)).read().splitlines() if l.strip()]
bad = [p for h, p in ent if not os.path.isfile(os.path.join(ROOT, p.strip())) or hashlib.sha256(open(os.path.join(ROOT, p.strip()), "rb").read()).hexdigest() != h]
check(f"manifest: all {len(ent)} listed files present with matching SHA-256", ent and not bad, bad)
tracked = [l for l in git("ls-files", "experiments/stage_17", "independent_audit", "INDEPENDENT_AUDIT.md").stdout.splitlines() if l and l != MANIFEST]
listed = {p.strip() for _, p in ent}
check("manifest covers every committed Stage 17 and audit-kit file", set(tracked) <= listed, sorted(set(tracked) - listed))

# 2. regeneration
def regen(script, outputs):
    before = {o: open(os.path.join(ROOT, o), "rb").read() for o in outputs}
    r = subprocess.run([sys.executable, "-I", "-B", os.path.join(ROOT, script)], capture_output=True, text=True)
    after = {o: open(os.path.join(ROOT, o), "rb").read() for o in outputs}
    for o, b in before.items():  # restore, so a failed check leaves evidence of the tampering in place
        open(os.path.join(ROOT, o), "wb").write(b)
    return r.returncode == 0 and before == after, [o for o in outputs if before[o] != after[o]] or r.stderr[-300:]
ok, d = regen("experiments/stage_17/build_stage17.py", ["experiments/stage_17/STAGE17_READINESS.json", "experiments/stage_17/STAGE17_READINESS_REPORT.md",
                                                        "experiments/stage_17/operator/D1_D9_DECISION_DASHBOARD.json", "experiments/stage_17/operator/D1_D9_DECISION_DASHBOARD.md"])
check("readiness report and D1-D9 dashboard regenerate byte-identically from the Stage 16 / rev4 records", ok, d)
ok, d = regen("independent_audit/render_registry.py", ["independent_audit/docs/CLAIM_REGISTRY.md"])
check("claim registry document regenerates byte-identically from registry/claims.json", ok, d)

# 3. D1-D9 dashboard: empty, or properly signed by a published operator key (none exists)
dash = J("experiments/stage_17/operator/D1_D9_DECISION_DASHBOARD.json")
ids = [d["id"] for d in dash["decisions"]]
check("dashboard lists exactly D1-D9 in order", ids == [f"D{i}" for i in range(1, 10)], ids)
check("dashboard states are from EMPTY/PENDING/DECIDED/INVALIDATED", all(d["state"] in dash["allowed_states"] for d in dash["decisions"]) and
      dash["allowed_states"] == ["EMPTY", "PENDING", "DECIDED", "INVALIDATED"])
filled = [d["id"] for d in dash["decisions"] if d["state"] != "EMPTY" or any(d[k] for k in ("decision", "reasons", "alternatives_rejected", "decided_at", "signature"))]
no_op = dash["operator"] is None and dash["operator_public_key"] is None and dash["operator_key_publication"] is None
check("no operator identity or key recorded (none exists)", no_op, {k: dash[k] for k in ("operator", "operator_public_key", "operator_key_publication")})
check("every decision EMPTY and NOT AUTHORIZED, with no decision text or signature (no qualified operator exists to sign)",
      not filled and all(d["authorization"] == "NOT AUTHORIZED" for d in dash["decisions"]), filled)
for doc in ("experiments/stage_16_review/operator/OPERATOR_ONBOARDING_AND_DECISION_PROCEDURE.md", "experiments/stage_15_proposal/rev5_handoff/STAGE15_INDEPENDENT_OPERATOR_DECISION_DOCKET.md"):
    t = open(os.path.join(ROOT, doc), encoding="utf-8").read()
    check(f"{doc.split('/')[-1]} still defines D1-D9 (reconciliation premise)", all(re.search(rf"\bD{i}\b", t) for i in range(1, 10)))

# 4. reviewers and contacts
reg, log = J("experiments/stage_17/reviewer_recruitment/CANDIDATE_REGISTER.json"), J("experiments/stage_17/reviewer_recruitment/CONTACT_LOG.json")
def cand_ok(c):
    if not all(k in c for k in ("id", "verified_affiliation_source", "status", "consent_to_be_named")) or not c["id"] or not c["verified_affiliation_source"]:
        return False
    if c["status"] not in reg["allowed_status"]:
        return False
    if c["status"] != "UNCONTACTED" and not (c.get("contact_authorized_by") and c.get("contact_authorized_date")):
        return False
    if c["status"] == "ACCEPTED":
        f, h = c.get("review_file"), c.get("review_sha256")
        return bool(f and h and os.path.isfile(os.path.join(ROOT, f)) and hashlib.sha256(open(os.path.join(ROOT, f), "rb").read()).hexdigest() == h)
    return True
badc = [c.get("id") for c in reg["candidates"] if not cand_ok(c)]
check("candidate register: every entry complete; ACCEPTED only with a published review file whose hash matches (currently empty)", not badc, badc)
badl = [e for e in log["entries"] if not all(e.get(k) for k in ("candidate_id", "date", "channel", "sender", "authorized_by", "message_sha256", "outcome"))
        or "cain" in str(e.get("sender", "")).lower()]
check("contact log: every entry authorized by a person and sent by a person (currently empty)", not badl, badl)
check("no reviewer recorded as engaged: register and contact log are empty (Stage 17 contacted nobody)", reg["candidates"] == [] and log["entries"] == [])

# 5. blockers
rd, rev4 = J("experiments/stage_17/STAGE17_READINESS.json"), J("experiments/stage_15_proposal/rev4/STAGE15_REV4_RECORD.json")
r4 = {b["id"]: b["status"] for b in rev4["blockers"]}
st = {b["id"]: b["status"] for b in rd["blockers"]}
check("X1-X16 all present", sorted(st, key=lambda x: int(x[1:])) == [f"X{i}" for i in range(1, 17)], sorted(st))
check("no blocker CLOSED; statuses equal the rev4 record (X8 NOT TESTABLE, all others OPEN)", st == r4 and set(st.values()) <= {"OPEN", "NOT TESTABLE"} and st.get("X8") == "NOT TESTABLE",
      {k: (st.get(k), r4.get(k)) for k in set(st) | set(r4) if st.get(k) != r4.get(k)})
tm = J("experiments/stage_16_review/BLOCKER_TRACEABILITY_MATRIX.json")
check("gates unchanged from the Stage 16 matrix", {b["id"]: b["gate"] for b in rd["blockers"]} == {b["id"]: b["gate"] for b in tm["blockers"]})

# 6. documents: marking and exact status
docs = [os.path.join(dp, f) for dp, _, fs in os.walk(S17) for f in fs if f.endswith(".md")]
miss = [os.path.relpath(p, ROOT) for p in docs if STATUS not in open(p, encoding="utf-8").read()]
check(f"all {len(docs)} Stage 17 documents carry the exact five-part status line", docs and not miss, miss)
nomark = [os.path.relpath(p, ROOT) for p in docs if MARK not in open(p, encoding="utf-8").read()]
check("all Stage 17 documents carry the REVIEW PROPOSAL marking", not nomark, nomark)
kitdocs = [os.path.join(KIT, "AUDITOR_README.md")] + [os.path.join(KIT, "docs", f) for f in os.listdir(os.path.join(KIT, "docs")) if f.endswith(".md")]
miss = [os.path.relpath(p, ROOT) for p in kitdocs if STATUS not in open(p, encoding="utf-8").read()]
check("all audit-kit documents carry the exact status line", not miss, miss)
POS = re.compile(r"(SECOND-ORDER RSI|AGI|LEVEL E|INDEPENDENT EXTERNAL REPLICATION)\s*:\s*\**\s*(ESTABLISHED|SUPPORTED|ACHIEVED|DEMONSTRATED)\b")
pos = [os.path.relpath(p, ROOT) for p in docs + kitdocs if POS.search(open(p, encoding="utf-8").read())]
check("no positive AGI / Level E / second-order / external-replication status anywhere in Stage 17 or kit documents", not pos, pos)
rep = open(os.path.join(S17, "STAGE17_REPORT.md"), encoding="utf-8").read()
check("report does not claim 40/40 for rev5 except to deny it", all(re.search(r"(not|never|no)\b[^.]{0,60}40/40|40/40[^.]{0,40}\b(not|never)", rep[max(0, m.start() - 80):m.end() + 60]) for m in re.finditer("40/40", rep)))

# 7. claim registry levels
cl = J("independent_audit/registry/claims.json")["claims"]
check("claim registry awards at most L2 (software cannot award L3-L5)", all(c["verification_level_claimable_by_kit"] in ("L1", "L2") for c in cl), [c["id"] for c in cl if c["verification_level_claimable_by_kit"] not in ("L1", "L2")])

# 8. kit independence (static)
std = set(getattr(sys, "stdlib_module_names", ()))
bad = []
for f in os.listdir(KIT):
    if f.endswith(".py"):
        for n in ast.walk(ast.parse(open(os.path.join(KIT, f), encoding="utf-8").read())):
            mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and n.module else []
            bad += [f"{f}:{m}" for m in mods if m.split(".")[0] not in std and not m.startswith("ia_") and m != "protected_refs_check"]
check("audit kit imports only the Python standard library and its own modules", std and not bad, bad)

# 9. history preserved
diff = git("diff", "--name-status", BASE, "HEAD").stdout.splitlines()
nonadd = [l for l in diff if not l.startswith("A\t")]
outside = [l for l in diff if not any(fnmatch.fnmatchcase(l.split("\t")[-1], g) for g in ADDED_ALLOW)]
check(f"since Stage 16 head {BASE[:7]}: only additions, and only under experiments/stage_17/, independent_audit/ and INDEPENDENT_AUDIT.md", diff and not nonadd and not outside, nonadd + outside)
check(f"HEAD descends from the Stage 16 head {BASE[:7]}", git("merge-base", "--is-ancestor", BASE, "HEAD").returncode == 0)
for p in ("experiments/stage_17/baseline/rev5_verifier_rerun_e96baed_remote_39of40_main_8d5794d.json", "experiments/stage_16_review/baseline/rev5_verifier_rerun_e96baed_remote_39of40_FAIL_stale_main_pin.json",
          "experiments/stage_16_review_history/run1_local_aa1bd0d_FAIL_34of38.json", "independent_audit/audit_history/run5_FAIL_C00_caught_nonliteral_subprocess_in_new_fetch.json"):
    check(f"failed run preserved: {p.split('/')[-1]}", os.path.isfile(os.path.join(ROOT, p)))
v5 = J("experiments/stage_17/baseline/rev5_verifier_rerun_e96baed_remote_39of40_main_8d5794d.json")
check("preserved rev5 rerun still records 39/40 with the stale-main failure", (v5["passed"], v5["total"]) == (39, 40) and [c["check"] for c in v5["checks"] if not c["pass"]] == ["remote: main unchanged (7a138be)"])

# 10. secrets
SECRET = re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
hits = [l.split("\t")[-1] for l in diff if os.path.isfile(os.path.join(ROOT, l.split("\t")[-1])) and SECRET.search(open(os.path.join(ROOT, l.split("\t")[-1]), errors="ignore").read())]
check("no credentials or private keys added", not hits, hits)

# 11. remote
if REMOTE:
    heads = {l.split()[1].replace("refs/heads/", ""): l.split()[0] for l in git("ls-remote", "origin").stdout.splitlines() if "refs/heads/" in l}
    head = git("rev-parse", "HEAD").stdout.strip()
    check("remote: Stage 17 branch head equals the checked-out commit", heads.get(BRANCH) == head, (heads.get(BRANCH), head))
    for b, c in PROTECTED.items():
        check(f"remote: {b} equals pinned {c[:7]}", heads.get(b) == c, heads.get(b))
    m = heads.get("main")
    have = m and git("cat-file", "-e", m + "^{commit}").returncode == 0
    check("remote: main head present locally", have, m)
    if have:
        check(f"remote: main descends from {MAIN_PIN[:7]} (history not rewritten)", git("merge-base", "--is-ancestor", MAIN_PIN, m).returncode == 0, m)
        ch = [l for l in git("diff", "--name-only", MAIN_PIN, m).stdout.splitlines() if l]
        blob = lambda p: git("rev-parse", f"{m}:{p}").stdout.strip()
        badm = [p for p in ch if not any(fnmatch.fnmatchcase(p, g) for g in DOC_ALLOW) and not (p in PINNED_EXTRA and blob(p) == PINNED_EXTRA[p])]
        check("remote: main changed only documentation paths (plus the audit workflow at its pinned content) since Stage 17 began", not badm, badm)
        for f in ("README.md", "investors/README.md"):
            t = git("show", f"{m}:{f}").stdout
            check(f"remote: main:{f} carries the exact status line and no positive status claim", STATUS in t and not POS.search(t))
check("working tree clean", git("status", "--porcelain").stdout.strip() == "", git("status", "--porcelain").stdout)
out = {"marking": MARK, "verifier": "verify17.py", "head": git("rev-parse", "HEAD").stdout.strip(), "remote_checks": REMOTE,
       "passed": sum(c["pass"] for c in checks), "total": len(checks), "checks": checks}
print(json.dumps(out, indent=1, ensure_ascii=False))
sys.exit(0 if out["passed"] == out["total"] else 1)
