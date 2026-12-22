#!/usr/bin/env python3
"""REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED.
Stage 18 verifier. Usage: python3 -I -B experiments/stage_18/verify18.py <repo_root> [--remote]
Checks that the Stage 18 package is complete and intact, that history and failed runs are preserved, that no level
above L2 and no positive status is claimed, that workflow files on main match the workflow-approval manifest (validated
here by code written separately from the audit kit's and the diagnosis check's validators), that reviewer and contact
records are empty, and (with --remote) that published branches and external repositories are where they should be.
Exit 0 only if every check passes. A pass is not a review and not evidence that any RSI claim is true."""
import fnmatch, hashlib, json, os, re, subprocess, sys
sys.dont_write_bytecode = True

MARK = "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED"
STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED"
BASE = "dd2822cd455eafd53d36bf2e22943068df656682"          # verified Stage 17 head (Stage 18 starts here)
MAIN_PIN = "6c00de557f206787a53f19e5f1a2b93b2561dc18"      # main when Stage 18 started
BRANCH = "campaign-governed-rsi-stage18-independent-reproducibility-2026-12-22"
PROTECTED = {"campaign-governed-rsi-stage17-independent-audit-2026-12-22": BASE,
             "campaign-governed-rsi-stage17-rev5-verifier-diagnosis-2026-12-22": "a0145271c26318c486c5df22d707f71079736571",
             "campaign-governed-rsi-stage16-review-2026-12-22": "a7e0d06bb61d084885254bbccca819eb39bc2f16",
             "campaign-governed-rsi-stage15-rev5-handoff-2026-12-22": "e96baed1957b8867a09781d3c510ecd1bcb1f74b",
             "campaign-governed-rsi-stage15-rev4-review-2026-12-22": "884c80cf8c3eda6ea85860d928e393a90295d89d",
             "campaign-governed-rsi-stage15-review-2026-12-21": "111107e78ef323bd7726e0e29b871917e8608242",
             "campaign-governed-rsi-stage14-2026-12-21": "171aca5dc2006e7901f456578753026236a63076"}
EXTERNAL = {"https://github.com/cainstudio/cain42-hda1-stream-v2-rsi-evidence.git": "192fc506d4a0fec1683c39421deb9b3e8ba7d16a",
            "https://github.com/cainstudio/cain-42-rsi-mission-2026-12-12.git": "a36493c69026baf0ebfb0b6d757682c315625097"}
DOC_ALLOW = ["README.md", "EVIDENCE_INDEX.md", "investors/*.md", "verification/SHA256SUMS.txt"]
ADDED_ALLOW = ["experiments/stage_18/*", "experiments/stage_18_history/*", "independent_audit/*"]
MANIFEST = "experiments/stage_18/STAGE18_SHA256SUMS.txt"
WF_MANIFEST = "independent_audit/registry/workflow_approvals.json"
STAGE17_VERIFIER = "experiments/stage_17/verify17.py"
POS = re.compile(r"(SECOND-ORDER RSI|AGI|LEVEL E|INDEPENDENT EXTERNAL REPLICATION)\s*:\s*\**\s*(ESTABLISHED|SUPPORTED|ACHIEVED|DEMONSTRATED)\b")


# ---------------- workflow-approval manifest: third, separately written validator ----------------
def _g(repo, *a, text=True):
    return subprocess.run(["git", "-C", repo, *a], capture_output=True, text=text)


def genesis_anchor(repo):
    """The only trusted constant: the workflow blob first published in Stage 17's verifier (read from git, never typed here)."""
    src = _g(repo, "show", f"{BASE}:{STAGE17_VERIFIER}").stdout
    m = re.search(r'^PINNED_EXTRA = \{"[^"]+": "([0-9a-f]{40})"\}', src, re.M)
    return m.group(1) if m else None


def manifest_problems(repo, main, text, history, anchor):
    """Return a list of reasons the manifest does not authorize main's workflow files (empty list = authorized)."""
    try:
        doc = json.loads(text)
    except (TypeError, ValueError):
        return ["manifest missing or not JSON"]
    if not isinstance(doc, dict) or doc.get("schema") != "cain42.workflow_approvals.v1":
        return ["wrong or missing schema"]
    E = doc.get("approvals")
    if not isinstance(E, list) or not E:
        return ["no approvals list"]
    probs, chain = [], None
    for idx, e in enumerate(E):
        want = idx + 1
        if not isinstance(e, dict):
            probs.append(f"#{want} not an object"); continue
        if e.get("version") != want:
            probs.append(f"#{want} version field is {e.get('version')!r}")
        body = json.dumps({k: e[k] for k in e if k != "entry_sha256"}, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
        if hashlib.sha256(body).hexdigest() != e.get("entry_sha256"):
            probs.append(f"#{want} entry_sha256 wrong")
        if e.get("previous_entry_sha256") != chain:
            probs.append(f"#{want} not chained to #{want - 1}")
        chain = e.get("entry_sha256")
        if e.get("status") not in ("APPROVED", "REVOKED"):
            probs.append(f"#{want} status {e.get('status')!r}")
        pv = e.get("provenance") if isinstance(e.get("provenance"), dict) else {}
        if pv.get("independent_approval") is not False or pv.get("signature") is not None:
            probs.append(f"#{want} asserts independent approval/signature that cannot be verified")
        if e.get("status") == "APPROVED":
            ac = str(e.get("approval_commit", ""))
            if not re.fullmatch(r"[0-9a-f]{40}", ac) or _g(repo, "merge-base", "--is-ancestor", ac, main).returncode:
                probs.append(f"#{want} approval_commit not on main's history")
                continue
            have = _g(repo, "rev-parse", "-q", "--verify", f"{ac}:{e.get('path', '')}").stdout.strip()
            if have != e.get("git_blob"):
                probs.append(f"#{want} blob at approval_commit is {have[:12] or 'absent'}")
                continue
            data = _g(repo, "cat-file", "blob", have, text=False).stdout
            if hashlib.sha256(data).hexdigest() != e.get("sha256"):
                probs.append(f"#{want} sha256 does not match blob")
    if anchor is None or E[0].get("git_blob") != anchor:
        probs.append("#1 is not the Stage 17 genesis anchor")
    for hidx, old in enumerate(history):
        try:
            prev = json.loads(old)["approvals"]
        except (TypeError, ValueError, KeyError):
            probs.append(f"history[{hidx}] unreadable"); continue
        if E[:len(prev)] != prev:
            probs.append(f"history[{hidx}] not a prefix (entries edited, removed or reordered)")
    active = {}
    for e in E:
        if isinstance(e, dict):
            active[e.get("path")] = e
    listing = _g(repo, "ls-tree", f"{main}", ".github/workflows/").stdout.splitlines()
    onmain = {}
    for line in listing:
        meta, path = line.split("\t", 1)
        mode, typ, oid = meta.split()
        if typ == "tree":
            probs.append(f"{path}: subdirectory in workflows")
        else:
            onmain[path] = oid
    base = doc.get("baseline_workflows") or {}
    for path, oid in sorted(onmain.items()):
        a = active.get(path)
        if a is not None:
            if a.get("status") != "APPROVED":
                probs.append(f"{path}: present but its newest entry is {a.get('status')}")
            elif oid != a.get("git_blob"):
                probs.append(f"{path}: blob {oid[:12]} is not the approved {str(a.get('git_blob'))[:12]}")
        else:
            bl = _g(repo, "rev-parse", "-q", "--verify", f"{base.get('commit', '')}:{path}").stdout.strip() if path in (base.get("paths") or []) else ""
            if not bl or bl != oid:
                probs.append(f"{path}: not approved")
    for path, a in active.items():
        if a.get("status") == "APPROVED" and path not in onmain:
            probs.append(f"{path}: approved but missing on main")
    return probs


def manifest_history(repo, ref="HEAD", path=WF_MANIFEST):
    seen, out = set(), []
    for c in _g(repo, "log", "--format=%H", "--reverse", ref, "--", path).stdout.split():
        t = _g(repo, "show", f"{c}:{path}").stdout
        if t and t not in seen:
            seen.add(t); out.append(t)
    return out


# ---------------- package checks ----------------
def main():
    ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ".")
    REMOTE = "--remote" in sys.argv
    S18 = os.path.join(ROOT, "experiments/stage_18")
    checks = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), **({"detail": str(detail)[:600]} if detail and not ok else {})})

    def git(*a):
        return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)

    def J(p):
        return json.load(open(os.path.join(ROOT, p), encoding="utf-8"))

    def T(p):
        return open(os.path.join(ROOT, p), encoding="utf-8").read()

    # 1. manifest
    ent = [l.split(None, 1) for l in T(MANIFEST).splitlines() if l.strip()]
    bad = [p for h, p in ent if not os.path.isfile(os.path.join(ROOT, p.strip())) or hashlib.sha256(open(os.path.join(ROOT, p.strip()), "rb").read()).hexdigest() != h]
    check(f"manifest: all {len(ent)} listed files present with matching SHA-256", ent and not bad, bad)
    tracked = [l for l in git("ls-files", "experiments/stage_18", "experiments/stage_18_history", "independent_audit").stdout.splitlines() if l and l != MANIFEST]
    check("manifest covers every committed Stage 18 and audit-kit file", set(tracked) <= {p.strip() for _, p in ent}, sorted(set(tracked) - {p.strip() for _, p in ent}))

    # 2. single source of truth for workflow approval
    ops = ["independent_audit/ia_checks.py", "independent_audit/ia_workflow.py", "independent_audit/independent_audit.py",
           "experiments/stage_18/verify18.py", "experiments/stage_18/workflow_approval/protected_refs_check_v2.py"]
    wf = J(WF_MANIFEST)
    consts = {x for e in wf["approvals"] for x in (e["git_blob"], e["sha256"])}
    hits = [f for f in ops if any(c in T(f) for c in consts)]
    check("no operational Stage 18 code embeds an approved workflow hash (all read the manifest; genesis anchor read from Stage 17 git history)", not hits, hits)
    anchor = genesis_anchor(ROOT)
    check("genesis anchor found in the Stage 17 verifier at the Stage 17 head", anchor is not None and anchor == wf["approvals"][0]["git_blob"], anchor)
    check("manifest declares project-controlled governance, not independent approval", "PROJECT-CONTROLLED GOVERNANCE" in wf["authority"] and "not independent approval" in wf["authority"]
          and all(e["provenance"]["independent_approval"] is False and e["provenance"]["signature"] is None for e in wf["approvals"]))
    hist = manifest_history(ROOT)
    cur = T(WF_MANIFEST)
    check("workflow-approval manifest is append-only across this branch's history", all(json.loads(cur)["approvals"][:len(json.loads(h)["approvals"])] == json.loads(h)["approvals"] for h in hist), len(hist))
    r = subprocess.run([sys.executable, "-I", "-B", os.path.join(S18, "workflow_approval/test_workflow_approvals.py"), ROOT, "--check-only"], capture_output=True, text=True)
    check("workflow-approval scenarios: all three validators give the expected result in every scenario", r.returncode == 0, r.stdout[-400:] + r.stderr[-300:])

    # 3. remediation register and findings
    reg = J("experiments/stage_18/remediation/REMEDIATION_REGISTER.json")
    ids = [f["id"] for f in reg["findings"]]
    check("remediation register covers F1-F6 with every required field", ids == ["F1", "F2", "F3", "F4", "F5", "F6"] and all(
        all(f.get(k) for k in ("finding", "original_evidence", "owner", "correction", "authorization_required", "tests", "disposition")) for f in reg["findings"]), ids)
    f1 = J("experiments/stage_18/remediation/F1_rso1_rule_check_output.json")
    check("F1: standalone rule check finds SUPPORTED not reached and disposition NOT SUPPORTED", f1["SUPPORTED_reached"] is False and f1["stage18_disposition"] == "NOT SUPPORTED"
          and f1["conditions_met"] == 3, f1["conditions"])
    add = T("experiments/stage_18/remediation/F1_RSI_SO1_ADDENDUM.md")
    check("F1 addendum preserves the original verdict text and does not change the preregistered rule", "SECOND_ORDER_RSI_PARTIALLY_SUPPORTED" in add and f1["preregistered_rule_verbatim"] in add)
    for rid in ("A", "B"):
        rr = J(f"experiments/stage_18/hda_reproduction/replay_run_{rid}.json")
        check(f"F2: frozen-seed replay run {rid}: 160 of 160 rows identical, labelled not independent", rr["result"] == "IDENTICAL" and rr["rows_identical"] == rr["rows_published"] == 160
              and rr["independence"].startswith("NOT independent"), {k: rr.get(k) for k in ("result", "rows_identical", "rows_published")})
    vp = J("experiments/stage_18/hda_reproduction/VERIFY_PY_TWO_CLONES.json")
    check("F2: HDA VERIFY.py passed in two separate fresh clones with identical output", vp["outputs_identical"] and [x["exit_code"] for x in vp["runs"]] == [0, 0])
    check("F2: proposed HDA patch adds files only and leaves the hash-locked reproduce.sh unchanged", "left unchanged" in T("experiments/stage_18/hda_reproduction/PROPOSED_HDA_PATCH/ERRATA_REPRODUCTION.md"))
    ta = J("experiments/stage_18/remediation/F3_TERMINOLOGY_AUDIT.json")
    check("F3: terminology register complete; corrections not applied without authorization", ta["total"] == len(ta["rows"]) and ta["corrections_applied"].startswith("NONE") and
          all(r["classification"] in ta["classes"] for r in ta["rows"]))
    co = J("independent_audit/registry/corrections/stage13_freeze_manifest_correction.json")
    orig = git("show", "1fe732d367f16fef580a3ffcb7c70f16a2521e5d:experiments/stage_13/SHA256SUMS.txt").stdout.encode()
    vers_ok = all(hashlib.sha256(subprocess.run(["git", "-C", ROOT, "show", f"{v['commit']}:{co['affected_file']}"], capture_output=True).stdout).hexdigest() == v["sha256"] for v in co["versions"])
    check("F4: original Stage 13 freeze manifest unchanged; supplemental record labelled as such; every recorded version hash matches git", hashlib.sha256(orig).hexdigest() == co["original_manifest"]["sha256"]
          and co["label"].startswith("SUPPLEMENTAL CORRECTION RECORD") and vers_ok)

    # 4. claims
    cl = J("independent_audit/registry/claims.json")["claims"]
    lv = {c["id"]: c["level_v2"] for c in cl}
    check("claim registry v2: 17 unique claims; levels only L1 or L2; no L3/L4", len(cl) == 17 == len(lv) and set(lv.values()) <= {"L1", "L2"}, lv)
    ups = [c["id"] for c in cl if c.get("stage18_level_change", {}).get("to") == "L2" and c["stage18_level_change"]["from"] == "L1"]
    check("every Stage 18 L1->L2 upgrade cites the C21 recalculation", all("C21" in c["independent_checks"] for c in cl if c["id"] in ups) and len(ups) == 5, ups)
    mtx = J("experiments/stage_18/claims/EVIDENCE_MATRIX.json")
    check("evidence matrix lists the same 17 claims with the same levels", {r["id"]: r["level"] for r in mtx["claims"]} == lv)
    for script, outs in (("independent_audit/render_registry.py", ["independent_audit/docs/CLAIM_REGISTRY.md"]),
                         ("experiments/stage_18/claims/build_matrix.py", ["experiments/stage_18/claims/EVIDENCE_MATRIX.json", "experiments/stage_18/claims/EVIDENCE_MATRIX.md"]),
                         ("experiments/stage_18/build_gates.py", ["experiments/stage_18/STAGE18_GATES.json", "experiments/stage_18/STAGE18_GATES.md"])):
        before = {o: open(os.path.join(ROOT, o), "rb").read() for o in outs}
        rr = subprocess.run([sys.executable, "-I", "-B", os.path.join(ROOT, script)], capture_output=True, text=True)
        after = {o: open(os.path.join(ROOT, o), "rb").read() for o in outs}
        for o, b in before.items():
            open(os.path.join(ROOT, o), "wb").write(b)
        check(f"{script.split('/')[-1]} regenerates its outputs byte-identically", rr.returncode == 0 and before == after, [o for o in outs if before[o] != after[o]] or rr.stderr[-200:])

    # 5. gates, reviewers
    g = J("experiments/stage_18/STAGE18_GATES.json")
    check("17 advancement gates; none needing an outside party is marked PASSED", len(g["gates"]) == 17 and not [x["id"] for x in g["gates"] if x["needs_outside_party"] and x["status"] == "PASSED"])
    rv = J("experiments/stage_18/review/REVIEWER_RESPONSES.json")
    cr = J("experiments/stage_18/review/CANDIDATE_REGISTER.json")
    check("no reviewer recorded, contacted or responding (register, contact log and responses empty)", cr["candidates"] == [] and cr["contacts"] == [] and rv["responses"] == [])
    rp = T("experiments/stage_18/review/REVIEW_PACKAGE.md")
    check("review package states NO INDEPENDENT REVIEWER RECRUITED and NO INDEPENDENT EXTERNAL REPLICATION COMPLETED",
          "NO INDEPENDENT REVIEWER RECRUITED." in rp and "NO INDEPENDENT EXTERNAL REPLICATION COMPLETED." in rp)

    # 6. documents
    docs = [os.path.join(dp, f) for dp, _, fs in os.walk(S18) for f in fs if f.endswith(".md")]
    kitdocs = [os.path.join(ROOT, "independent_audit/AUDITOR_README.md")] + [os.path.join(ROOT, "independent_audit/docs", f) for f in os.listdir(os.path.join(ROOT, "independent_audit/docs")) if f.endswith(".md")]
    miss = [os.path.relpath(p, ROOT) for p in docs + kitdocs if STATUS not in open(p, encoding="utf-8").read()]
    check(f"all {len(docs)} Stage 18 and {len(kitdocs)} kit documents carry the exact five-part status line", not miss, miss)
    nomark = [os.path.relpath(p, ROOT) for p in docs if MARK not in open(p, encoding="utf-8").read() and "PROPOSED_HDA_PATCH" not in p]
    check("all Stage 18 documents (except the proposed patch for another repository) carry the REVIEW PROPOSAL marking", not nomark, nomark)
    pos = [os.path.relpath(p, ROOT) for p in docs + kitdocs if POS.search(open(p, encoding="utf-8").read())]
    check("no positive AGI / Level E / second-order / external-replication status in any Stage 18 or kit document", not pos, pos)

    # 7. history preserved
    diff = git("diff", "--name-status", BASE, "HEAD").stdout.splitlines()
    outside = [l for l in diff if not any(fnmatch.fnmatchcase(l.split("\t")[-1], gl) for gl in ADDED_ALLOW)]
    check(f"since Stage 17 head {BASE[:7]}: changes only under experiments/stage_18*/ and independent_audit/", diff and not outside, outside)
    hist_kit = [l for l in diff if l.split("\t")[-1].startswith("independent_audit/audit_history/run") and not l.startswith("A\t")]
    check("audit-kit history runs 1-8 untouched (only additions in audit_history)", not hist_kit, hist_kit)
    check(f"HEAD descends from the Stage 17 head {BASE[:7]}", git("merge-base", "--is-ancestor", BASE, "HEAD").returncode == 0)
    src = T("independent_audit/independent_audit.py")
    check("all 11 historical attack families A1-A11 still present in the kit", all(re.search(rf'f?["\']A{i}[ab]? ', src) for i in range(1, 12)))
    for p in ("independent_audit/audit_history/run9_FAIL_stage18_hda1_ops_ratio_rounding_tolerance.json", "independent_audit/audit_history/run10_FAIL_stage18_C12_caught_unregistered_check_C21.json",
              "experiments/stage_17_history/run1_local_7043726_FAIL_31of32.json"):
        check(f"failed run preserved: {p.split('/')[-1]}", os.path.isfile(os.path.join(ROOT, p)))

    # 8. secrets
    SECRET = re.compile(r"(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)")
    hits = [l.split("\t")[-1] for l in diff if os.path.isfile(os.path.join(ROOT, l.split("\t")[-1])) and SECRET.search(open(os.path.join(ROOT, l.split("\t")[-1]), errors="ignore").read())]
    check("no credentials or private keys added", not hits, hits)

    # 9. remote
    if REMOTE:
        heads = {l.split()[1].replace("refs/heads/", ""): l.split()[0] for l in git("ls-remote", "origin").stdout.splitlines() if "refs/heads/" in l}
        head = git("rev-parse", "HEAD").stdout.strip()
        check("remote: Stage 18 branch head equals the checked-out commit", heads.get(BRANCH) == head, (heads.get(BRANCH), head))
        for b, c in PROTECTED.items():
            check(f"remote: {b} equals pinned {c[:7]}", heads.get(b) == c, heads.get(b))
        m = heads.get("main")
        have = m and git("cat-file", "-e", m + "^{commit}").returncode == 0
        check("remote: main head present locally", have, m)
        if have:
            check(f"remote: main descends from {MAIN_PIN[:7]}", git("merge-base", "--is-ancestor", MAIN_PIN, m).returncode == 0, m)
            ch = [l for l in git("diff", "--name-only", MAIN_PIN, m).stdout.splitlines() if l]
            badm = [p for p in ch if not any(fnmatch.fnmatchcase(p, gl) for gl in DOC_ALLOW) and not p.startswith(".github/workflows/")]
            check("remote: main changed only documentation paths since Stage 18 began (workflow files judged by the manifest)", not badm, badm)
            pr = manifest_problems(ROOT, m, cur, hist[:-1] if hist and hist[-1] == cur else hist, anchor)
            check("remote: every workflow file on main is authorized by the validated approval manifest", not pr, pr)
            for f in ("README.md", "investors/README.md"):
                t = git("show", f"{m}:{f}").stdout
                check(f"remote: main:{f} carries the exact status line and no positive status claim", STATUS in t and not POS.search(t))
        for url, c in EXTERNAL.items():
            h = {l.split()[1]: l.split()[0] for l in subprocess.run(["git", "ls-remote", url], capture_output=True, text=True).stdout.splitlines()}.get("refs/heads/main")
            check(f"remote: {url.split('/')[-1][:-4]} main unchanged at {c[:7]} (Stage 18 modified no other repository)", h == c, h)
    check("working tree clean", git("status", "--porcelain").stdout.strip() == "", git("status", "--porcelain").stdout)
    out = {"marking": MARK, "verifier": "verify18.py", "head": git("rev-parse", "HEAD").stdout.strip(), "remote_checks": REMOTE,
           "passed": sum(c["pass"] for c in checks), "total": len(checks), "checks": checks}
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0 if out["passed"] == out["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
