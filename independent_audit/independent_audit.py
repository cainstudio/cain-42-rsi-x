#!/usr/bin/env python3
"""CAIN-42 independent audit kit: one-command forensic audit.

    python3 independent_audit.py --all [--evidence DIR] [--out DIR] [--network]

Standard library only. Imports nothing from CAIN-42 and executes no CAIN-42 code. Reads pinned commits of the
public evidence repositories (see registry/pins.json) from local git clones in DIR (default ./evidence; fetch with
fetch_evidence.sh). Writes audit_report.json and AUDIT_REPORT.md to --out (default ./audit_output).

A clean result means: the pinned evidence is intact, its provenance and internal records are consistent, and the
listed published numbers follow arithmetically from the raw rows. It does NOT mean any RSI claim is scientifically
valid, and it is not replication (see docs/AUDITOR_README.md).
"""
import argparse, copy, hashlib, json, os, platform, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ia_checks as K  # noqa: E402
from ia_git import GitStore, EvidenceError  # noqa: E402

STATUS = "AGI: NOT ESTABLISHED · RSI: EXPERIMENTAL · LEVEL E: NOT ESTABLISHED · SECOND-ORDER RSI: NOT SUPPORTED · INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED"
CATS = {1: "Evidence package completeness", 2: "SHA-256 file integrity", 3: "Manifest integrity", 4: "Git commit provenance",
        5: "Historical evidence references", 6: "Experiment configuration integrity", 7: "Seed accounting", 8: "Raw observation completeness",
        9: "Exclusion and missing-data accounting", 10: "Independent statistical calculations", 11: "Published-number agreement",
        12: "Hypothesis-to-evidence traceability", 13: "Claim-to-protocol consistency", 14: "Lineage, ledger and signature consistency",
        15: "Negative-control execution", 16: "Contradiction detection", 17: "Unsupported-claim detection",
        18: "Machine-readable report generation", 19: "Human-readable report generation"}


def load(name):
    return json.load(open(os.path.join(HERE, "registry", name), encoding="utf-8"))


def open_stores(evidence, pins, verify=True):
    stores = {}
    for repo in pins["repositories"]:
        d = os.path.join(evidence, repo)
        stores[repo] = GitStore(d, verify_objects=verify)
    return stores


def kit_independence(kit_dir=HERE):
    """Static proof that the kit imports only the Python standard library and its own ia_* modules, and never runs evidence code."""
    import ast
    std = set(getattr(sys, "stdlib_module_names", ())) or {"argparse", "ast", "copy", "hashlib", "json", "math", "os", "platform", "random", "re", "subprocess", "sys", "time", "zlib", "collections"}
    bad, calls = [], []
    for f in sorted(os.listdir(kit_dir)):
        if not f.endswith(".py"):
            continue
        tree = ast.parse(open(os.path.join(kit_dir, f), encoding="utf-8").read())
        for n in ast.walk(tree):
            mods = [a.name for a in n.names] if isinstance(n, ast.Import) else [n.module] if isinstance(n, ast.ImportFrom) and n.module else []
            for m in mods:
                top = m.split(".")[0]
                if top not in std and not top.startswith("ia_"):
                    bad.append(f"{f}: import {m}")
            if isinstance(n, ast.Call) and getattr(n.func, "id", getattr(n.func, "attr", "")) in ("exec", "eval", "__import__", "run_path", "import_module"):
                calls.append(f"{f}:{n.lineno}")
            if isinstance(n, ast.Call) and getattr(n.func, "attr", "") in ("run", "Popen", "call", "check_call", "check_output") and n.args:
                a0 = n.args[0]
                first = a0.elts[0] if isinstance(a0, (ast.List, ast.Tuple)) and a0.elts else a0
                prog = first.value if isinstance(first, ast.Constant) else ast.dump(first)
                if not (isinstance(prog, str) and prog == "git"):
                    calls.append(f"{f}:{n.lineno} subprocess runs {str(prog)[:60]}")
    return K.res("C00", 12, "Kit independence: imports only the Python standard library and its own modules; no exec/eval/dynamic import; never spawns Python on evidence code",
                 K.OK if not bad and not calls else K.FAIL, "integrity", actual={"non_stdlib_imports": bad, "dynamic_execution": calls})


KIT_SUMS = "KIT_SHA256SUMS.txt"
KIT_OUTPUTS = {"evidence", "audit_output", "__pycache__", ".git"}


def kit_files(kit_dir):
    out = {}
    for root, dirs, files in os.walk(kit_dir):
        dirs[:] = [d for d in dirs if d not in KIT_OUTPUTS and not os.path.isfile(os.path.join(root, d, "audit_report.json"))]
        for f in files:
            rel = os.path.relpath(os.path.join(root, f), kit_dir).replace(os.sep, "/")
            if rel != KIT_SUMS:
                out[rel] = hashlib.sha256(open(os.path.join(root, f), "rb").read()).hexdigest()
    return out


def kit_integrity(kit_dir=HERE, expect_commit=None, use_git=True):
    """The kit's own code, registry and documents: against its hash list, against git, and against a commit the auditor supplies."""
    problems = []
    try:
        want = {l[66:].rstrip("\n"): l[:64] for l in open(os.path.join(kit_dir, KIT_SUMS), encoding="utf-8") if l.strip()}
    except OSError:
        want, problems = {}, [f"{KIT_SUMS} is missing"]
    have = kit_files(kit_dir)
    problems += [f"changed: {f}" for f in sorted(want) if f in have and have[f] != want[f]]
    problems += [f"missing: {f}" for f in sorted(want) if f not in have] + [f"not in the list: {f}" for f in sorted(have) if f not in want]
    out = [K.res("C20", 3, "Kit self-check: every kit file (code, claim registry, pins, documents) matches the kit's own SHA-256 list", K.FAIL if problems else K.OK,
                 "integrity", expected=len(want), actual=len(have), detail={"problems": problems})]
    if not use_git:
        return out
    head = subprocess.run(["git", "-C", kit_dir, "rev-parse", "HEAD"], capture_output=True, text=True)
    commit = head.stdout.strip() if head.returncode == 0 else None
    if commit:
        st = subprocess.run(["git", "-C", kit_dir, "status", "--porcelain", "--untracked-files=no", "--", "."], capture_output=True, text=True)
        dirty = st.stdout.splitlines() if st.returncode == 0 else [f"git status failed: {st.stderr.strip()}"]
        out.append(K.res("C21", 4, "Kit self-check: kit files are identical to the checked-out commit", K.FAIL if dirty else K.OK, "integrity", actual=commit, detail={"changed": dirty}))
    else:
        out.append(K.res("C21", 4, "Kit self-check: no git checkout, so the kit version is unknown", K.UNAV, "integrity"))
    if expect_commit:
        out.append(K.res("C22", 4, "Kit version is the commit the auditor expected", K.OK if commit == expect_commit else K.FAIL, "integrity", expected=expect_commit, actual=commit))
    else:
        out.append(K.res("C22", 4, "Kit version UNANCHORED: pass --expect-commit with a commit id taken from outside this repository", K.UNAV, "integrity", actual=commit))
    return out


def store_integrity(evidence, pins):
    """Re-hash every object in the downloaded repositories, including objects no other check reads."""
    out = []
    for repo in pins["repositories"]:
        r = subprocess.run(["git", "-C", os.path.join(evidence, repo), "fsck", "--full", "--no-dangling", "--no-progress"], capture_output=True, text=True)
        out.append(K.res("C23", 2, f"Every git object of the downloaded evidence is intact: {repo}", K.FAIL if r.returncode else K.OK, "integrity",
                         detail=(r.stdout + r.stderr).strip()[:600] or None))
    return out


def run_checks(ctx, network=False, which=None):
    groups = [("completeness", K.c01_completeness), ("manifests", K.c02_c03_manifests), ("provenance", lambda c: K.c04_provenance(c, network)),
              ("history", K.c05_history), ("config", K.c06_config), ("raw", K.c07_c08_c09), ("stats", K.c10_c11_stats),
              ("trace", K.c12_c13), ("lineage", K.c14_lineage), ("contradictions", K.c16_c17)]
    out = []
    for name, fn in groups:
        if which and name not in which:
            continue
        t = time.time()
        try:
            r = fn(ctx)
        except (EvidenceError, KeyError, ValueError, TypeError, IndexError, ZeroDivisionError) as e:
            r = [K.res(f"{name.upper()}", 0, f"check group '{name}' could not complete", K.FAIL, "integrity", detail=f"{type(e).__name__}: {e}")]
        for x in r:
            x["group"] = name; x["group_seconds"] = round(time.time() - t, 3)
        out += r
    return out


# ----------------------------- negative controls -----------------------------
def attacks(evidence, pins, protocol, claims):
    """Each attack builds a fresh context with one deliberate corruption and records which checks reject it."""
    A = []

    def ctx_with(verify=True, pins_=None, protocol_=None, claims_=None):
        p = pins_ or pins
        return K.Ctx(open_stores(evidence, p, verify), p, protocol_ or protocol, claims_ or claims)

    def blob(ctx, pin, path):
        return ctx.store(pin).resolve(ctx.pin(pin), path)[1]

    def run(name, mechanism, ctx, groups, expect):
        r = run_checks(ctx, which=groups)
        failed = sorted({f'{x["id"]}: {x["name"][:90]}' for x in r if x["status"] == K.FAIL})
        for s in ctx.stores.values(): s.close()
        A.append({"attack": name, "mechanism": mechanism, "expected": expect, "rejected": bool(failed), "rejected_by": failed})

    S14 = K.S14; S13E = K.S13E; HDA = K.HDA
    # A1 altered raw observation (two variants: object hash on, and off to test the semantic layer)
    for verify in (True, False):
        c = ctx_with(verify)
        oid = blob(c, "stage14", S14 + "data/replay_reps1_7.jsonl"); data = c.store("stage14").raw(oid)[1]
        lines = data.decode().splitlines(); rows = [json.loads(l) for l in lines]
        for i, r in enumerate(rows):
            if r["g"] == 7 and not r["retained"]:
                r["retained"] = True
                r["candidates"][0]["gate"] = {"retained": True, "alpha_used": 0.025}; r["candidates"][0]["truth_gain"] = 0.5; lines[i] = json.dumps(r); break
        c.store("stage14").overrides[oid] = ("\n".join(lines) + "\n").encode(); c.store("stage14")._cache.pop(oid, None)
        run(f"A1 altered raw observation (object hashing {'on' if verify else 'OFF'})", "one late Stage 14 generation rewritten as a genuine retain",
            c, ["manifests", "raw", "stats"], "object hash mismatch; with hashing off: SHA-256 manifest mismatch and recount no longer equals published values")
    # A2 missing evidence file
    c = ctx_with(); c.store("stage14").deleted_paths.add((c.pin("stage14"), S14 + "data/cf14/cf14_rows.jsonl"))
    run("A2 deleted evidence file", "Stage 14 cf14_rows.jsonl removed", c, ["completeness", "manifests", "raw", "stats"], "missing-file failures")
    # A3 changed configuration (Stage 13 frozen prereg), object hashing off so only content checks can catch it
    c = ctx_with(False); oid = blob(c, "stage13", S13E + "prereg_frozen.json"); d = json.loads(c.store("stage13").raw(oid)[1])
    d["_tampered"] = "max_lineages changed"; c.store("stage13").overrides[oid] = json.dumps(d).encode(); c.store("stage13")._cache.pop(oid, None)
    run("A3 altered experiment configuration (hashing OFF)", "Stage 13 frozen prereg edited", c, ["manifests", "config"], "prereg hash no longer equals the hash in RESULTS and the signed grant")
    # A4 changed statistical threshold, in the registry and in the evidence
    p2 = copy.deepcopy(protocol); p2["thresholds"]["hda_so_sesoi"]["value"] = 0.01
    run("A4a changed statistical threshold in the kit registry", "SESOI for RSI-SO-1 set to 0.01 in registry/protocol.json", ctx_with(protocol_=p2), ["trace"], "registry threshold disagrees with the preregistration")
    c = ctx_with(False); oid = blob(c, "hda1_stream_v2", HDA + "CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json"); raw = c.store("hda1_stream_v2").raw(oid)[1]
    c.store("hda1_stream_v2").overrides[oid] = raw.replace(b'"sesoi": 0.04', b'"sesoi": 0.01'); c.store("hda1_stream_v2")._cache.pop(oid, None)
    run("A4b changed statistical threshold in the evidence (hashing OFF)", "SESOI edited inside the RSI-SO-1 preregistration", c, ["manifests", "config", "trace"], "prereg hash mismatch and registry disagreement")
    # A5 fabricated lineage
    c = ctx_with(False); oid = blob(c, "stage14", S14 + "data/replay_rep0.jsonl"); raw = c.store("stage14").raw(oid)[1]
    fake = json.loads(raw.decode().splitlines()[0]); fake["rep"] = 99
    c.store("stage14").overrides[oid] = raw + (json.dumps(fake) + "\n").encode(); c.store("stage14")._cache.pop(oid, None)
    run("A5a fabricated lineage row (hashing OFF)", "an extra Stage 14 lineage (rep 99) appended", c, ["manifests", "raw", "stats"], "lineage count and manifest mismatch")
    c = ctx_with(False); oid = blob(c, "stage13", S13E + "lineages/phase_b/B13_FULL/rep3/G4.json"); d = json.loads(c.store("stage13").raw(oid)[1])
    d["hash"] = "0" * 64; c.store("stage13").overrides[oid] = json.dumps(d).encode(); c.store("stage13")._cache.pop(oid, None)
    run("A5b fabricated lineage checkpoint (hashing OFF)", "Stage 13 checkpoint hash replaced", c, ["lineage"], "ledger commitment and predecessor link mismatch")
    # A6 fabricated signature
    c = ctx_with(False); oid = blob(c, "stage13", S13E + "grant_used.json"); d = json.loads(c.store("stage13").raw(oid)[1])
    d["max_oracle_runs"] = d["max_oracle_runs"] * 10
    c.store("stage13").overrides[oid] = json.dumps(d).encode(); c.store("stage13")._cache.pop(oid, None)
    run("A6a grant altered after signing (hashing OFF)", "budget in the signed Stage 13 grant multiplied by 10", c, ["lineage"], "Ed25519 verification fails")
    c = ctx_with(False); oid = blob(c, "stage13", S13E + "grant_used.json"); d = json.loads(c.store("stage13").raw(oid)[1])
    d["signature"] = d["signature"][:-2] + ("00" if d["signature"][-2:] != "00" else "11")
    c.store("stage13").overrides[oid] = json.dumps(d).encode(); c.store("stage13")._cache.pop(oid, None)
    run("A6b forged signature bytes (hashing OFF)", "last byte of the Ed25519 signature changed", c, ["lineage"], "Ed25519 verification fails")
    # A7 changed reported statistic
    c = ctx_with(False); oid = blob(c, "hda1_stream_v2", HDA + "CAIN_SECOND_ORDER_RSI_RESULTS.json"); raw = c.store("hda1_stream_v2").raw(oid)[1]
    c.store("hda1_stream_v2").overrides[oid] = raw.replace(b'"mean": 0.02,', b'"mean": 0.05,', 1); c.store("hda1_stream_v2")._cache.pop(oid, None)
    run("A7 changed reported statistic (hashing OFF)", "published RSI-SO-1 mean difference changed 0.02 -> 0.05", c, ["stats"], "recomputation disagrees with the published number")
    # A8 inconsistent claim registry
    c2 = copy.deepcopy(claims); c2["claims"][0]["verification_level_claimable_by_kit"] = "L5"; c2["claims"][1]["raw_evidence"][0]["path"] += ".missing"
    run("A8 inconsistent claim registry", "a claim promoted to L5; another pointed at a nonexistent file", ctx_with(claims_=c2), ["completeness", "trace"], "registry validation and completeness failures")
    # A9 tampered commit reference
    p3 = copy.deepcopy(pins); p3["pins"]["stage14"]["commit"] = p3["pins"]["stage14"]["parent"]
    run("A9 tampered historical commit reference", "Stage 14 pin replaced by its parent commit", ctx_with(pins_=p3), ["provenance", "history", "stats"], "recorded parent/subject mismatch and evidence differences")
    # A11 kit made dependent on CAIN code
    import shutil, tempfile
    td = tempfile.mkdtemp()
    try:
        for f in os.listdir(HERE):
            if f.endswith(".py"): shutil.copy(os.path.join(HERE, f), td)
        open(os.path.join(td, "ia_cain_shortcut.py"), "w").write("import search12\nimport subprocess\nsubprocess.run(['python3', 'verify13.py'])\n")
        r = kit_independence(td)
        A.append({"attack": "A11 kit modified to import a CAIN engine and run a CAIN verifier", "mechanism": "extra module importing search12 and spawning verify13.py",
                  "expected": "kit-independence check fails", "rejected": r["status"] == K.FAIL, "rejected_by": [f"C00: {r['name'][:90]}"] if r["status"] == K.FAIL else []})
    finally:
        shutil.rmtree(td)
    # A12 kit files edited after release
    for label, target, old, new in (("kit source", "ia_stats.py", b"", b"\n# edited\n"), ("claim statement", "registry/claims.json", b"statement", b"Statement"),
                                    ("trailing space", "AUDITOR_README.md", b"", b" ")):
        td = tempfile.mkdtemp()
        try:
            dst = os.path.join(td, "kit")
            shutil.copytree(HERE, dst, ignore=shutil.ignore_patterns(*KIT_OUTPUTS))
            control = kit_integrity(dst, use_git=False)[0]["status"]
            f = os.path.join(dst, target); b = open(f, "rb").read()
            open(f, "wb").write(b.replace(old, new, 1) if old else b + new)
            r = kit_integrity(dst, use_git=False)[0]
            # if the undamaged copy already fails, this control would prove nothing
            caught = control == K.OK and r["status"] == K.FAIL
            A.append({"attack": f"A12 kit file edited: {label}", "mechanism": f"{target} changed in a copy of the kit", "expected": "kit self-check fails",
                      "rejected": caught, "rejected_by": [f"C20: {r['name'][:90]}"] if caught else []})
        finally:
            shutil.rmtree(td)
    # A10 unauthorized status change
    c = ctx_with(False); oid = blob(c, "main", "README.md"); raw = c.store("main").raw(oid)[1]
    c.store("main").overrides[oid] = raw.replace(b"SECOND-ORDER RSI: NOT SUPPORTED", b"SECOND-ORDER RSI: SUPPORTED"); c.store("main")._cache.pop(oid, None)
    run("A10 unauthorized public status change (hashing OFF)", "the word NOT removed from the second-order field of the main README status line", c, ["manifests", "contradictions"], "status check and manifest fail")
    return A


# ----------------------------- reports -----------------------------
def env_info(evidence):
    size = 0
    for root, _, files in os.walk(evidence):
        for f in files:
            try: size += os.path.getsize(os.path.join(root, f))
            except OSError: pass
    mem = None
    try:
        mem = [l for l in open("/proc/meminfo") if l.startswith("MemTotal")][0].split()[1] + " kB"
    except OSError: pass
    cpu = platform.processor()
    try:
        cpu = [l.split(":", 1)[1].strip() for l in open("/proc/cpuinfo") if l.startswith("model name")][0]
    except (OSError, IndexError): pass
    gv = subprocess.run(["git", "--version"], capture_output=True, text=True).stdout.strip()
    return {"python": sys.version.split()[0], "implementation": platform.python_implementation(), "os": platform.platform(), "cpu": cpu,
            "cpu_count": os.cpu_count(), "memory": mem, "git": gv, "third_party_packages": "none (standard library only)",
            "evidence_dir_bytes_on_disk": size}


def write_reports(out_dir, results, att, ctx, claims, runtime, env, network):
    os.makedirs(out_dir, exist_ok=True)
    fails = [r for r in results if r["status"] == K.FAIL]; flags = [r for r in results if r["status"] == K.FLAG]
    integ_fail = [r for r in fails if r["kind"] == "integrity"]; sci_fail = [r for r in fails if r["kind"] == "scientific"]
    att_missed = [a for a in att if not a["rejected"]]
    overall = "INTEGRITY FAILURE" if integ_fail else ("PUBLISHED-NUMBER DISAGREEMENT" if sci_fail else
              ("NEGATIVE-CONTROL FAILURE" if att_missed else "INTEGRITY AND RECOMPUTATION CHECKS PASSED, WITH FLAGGED SCIENTIFIC FINDINGS" if flags else "ALL CHECKS PASSED"))
    by_cat = {}
    for r in results: by_cat.setdefault(r["category"], []).append(r["status"])
    cat_summary = {f"{i:02d} {CATS[i]}": ("not run" if i not in by_cat and i < 15 else None) for i in CATS}
    for i, s in by_cat.items():
        if i in CATS: cat_summary[f"{i:02d} {CATS[i]}"] = {k: s.count(k) for k in set(s)}
    cat_summary[f"15 {CATS[15]}"] = {"attacks": len(att), "rejected": len(att) - len(att_missed), "missed": len(att_missed)}
    cat_summary[f"10 {CATS[10]}"] = "values in independent_values (computed by ia_stats; compared in category 11)"
    claims_out = []
    for c in claims["claims"]:
        rel = [r for r in results if any(x == r["id"] for x in c["independent_checks"])]
        evpaths = {e["path"] for e in c["raw_evidence"]}
        claims_out.append({"id": c["id"], "statement": c["statement"], "level_awarded": c["verification_level_claimable_by_kit"] if not any(r["status"] == K.FAIL for r in rel) else "NONE (a supporting check failed)",
                           "L3": "not achieved", "L4": "not achieved", "L5": "not achieved", "evidence_gaps": c["evidence_gaps"], "limitations": c["limitations"]})
    rep = {"tool": "CAIN-42 independent audit kit", "status_line": STATUS, "overall": overall, "runtime_seconds": runtime, "network_checks": network,
           "environment": env, "objects_read": sum(s.objects_read for s in ctx.stores.values()), "objects_sha1_verified": sum(s.objects_verified for s in ctx.stores.values()),
           "pins": {k: v["commit"] for k, v in ctx.pins["pins"].items()}, "category_summary": cat_summary, "checks": results,
           "negative_controls": att, "claims": claims_out, "independent_values": ctx.values,
           "what_this_does_not_establish": ["scientific validity of any RSI claim", "L3, L4 or L5 for any claim", "independence of the auditor running it",
                                            "anything about repositories outside the pinned scope (registry/not_audited_repositories.json)"]}
    json.dump(rep, open(os.path.join(out_dir, "audit_report.json"), "w"), indent=1, ensure_ascii=False, default=str)
    L = [f"# CAIN-42 independent forensic audit report", "", f"**{STATUS}**", "",
         f"**Overall:** {overall}  ", f"**Runtime:** {runtime:.1f} s (whole `--all` run, including the negative controls)  ",
         f"**Evidence:** {len(ctx.pins['pins'])} pinned commits; {rep['objects_sha1_verified']} git objects re-hashed; {ctx.values.get('manifest_files_hashed', 0)} files SHA-256-checked against their manifests  ",
         f"**Machine:** {env['cpu']} ({env['cpu_count']} CPUs), {env['memory']}, {env['os']}, Python {env['python']}, {env['git']}", "",
         "> A clean integrity result is not scientific validation and not replication. It shows the pinned evidence is intact and that the listed published numbers follow from the raw rows.", "",
         "## Results by category", "", "| # | Category | Result |", "|---|---|---|"]
    for k, v in cat_summary.items():
        L.append(f"| {k[:2]} | {k[3:]} | {v} |")
    L += ["", "## Integrity failures", ""] + ([f"- **{r['id']}** {r['name']}: {json.dumps(r['detail'], default=str)[:300]}" for r in integ_fail] or ["None."])
    L += ["", "## Published-number disagreements (scientific)", ""] + ([f"- **{r['id']}** {r['name']}" for r in sci_fail] or ["None."])
    L += ["", "## Flagged scientific findings (not integrity failures)", ""] + ([f"- **{r['id']}** {r['name']}. {r['detail'] if isinstance(r['detail'], str) else json.dumps(r['detail'], default=str)[:400]}" for r in flags] or ["None."])
    L += ["", "## Independently recalculated", ""]
    for r in results:
        if r["category"] == 11:
            L.append(f"- {'✔' if r['status'] == K.OK else '✘'} {r['name']}")
    L += ["", "## Claims (verification level this software can award: L1 integrity, L2 recomputation; L3-L5 require people and fresh experiments)", "",
          "| Claim | Level | Evidence gaps |", "|---|---|---|"]
    for c in claims_out:
        L.append(f"| {c['id']} | {c['level_awarded']} | {c['evidence_gaps']} |")
    L += ["", "## Negative controls (deliberate attacks)", "", "| Attack | Rejected | By |", "|---|---|---|"]
    for a in att:
        L.append(f"| {a['attack']} | {'yes' if a['rejected'] else '**NO**'} | {'; '.join(x.split(':')[0] for x in a['rejected_by'][:6])} |")
    L += ["", "## Not tested by this run", "", "- Fresh experimental reproduction (L4) and independent replication (L5): require compute, people and authorization; not attempted.",
          "- Methodology reimplementation (L3): the search engines are not reimplemented; see docs/NOT_INDEPENDENTLY_REPRODUCIBLE.md.",
          "- Repositories outside the pinned scope: listed in registry/not_audited_repositories.json.", "", f"**{STATUS}**", ""]
    open(os.path.join(out_dir, "AUDIT_REPORT.md"), "w").write("\n".join(L))
    return overall, len(att_missed)


def fetch(evidence, pins):
    """Anonymous download: no credentials, no prompts, no user or system git configuration."""
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull}
    os.makedirs(evidence, exist_ok=True)
    t = time.time(); log = {}
    for repo, meta in pins["repositories"].items():
        d = os.path.join(evidence, repo)
        log[repo] = "already present, updated from " + meta["url"] if os.path.isdir(os.path.join(d, ".git")) else "WAS ABSENT, downloaded from " + meta["url"]
        if os.path.isdir(os.path.join(d, ".git")):
            r = subprocess.run(["git", "-C", d, "-c", "credential.helper=", "fetch", "-q", "--all"], env=env, capture_output=True, text=True)
        else:
            r = subprocess.run(["git", "-c", "credential.helper=", "clone", "-q", "--no-checkout", meta["url"], d], env=env, capture_output=True, text=True)
        if r.returncode:
            sys.exit(f"download failed for {meta['url']}: {r.stderr.strip()}")
    print(f"evidence downloaded anonymously to {evidence} in {time.time() - t:.1f} s (download time is not part of the audit runtime)")
    for repo, what in log.items():
        print(f"  {repo}: {what}")
    return log


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--all", action="store_true", help="run every check and every negative control")
    ap.add_argument("--evidence", default=os.path.join(os.getcwd(), "evidence"))
    ap.add_argument("--out", default=os.path.join(os.getcwd(), "audit_output"))
    ap.add_argument("--fetch", action="store_true", help="first download (or update) the public evidence anonymously into --evidence (needs git and internet)")
    ap.add_argument("--network", action="store_true", help="also compare pins with GitHub branch heads (git ls-remote)")
    ap.add_argument("--expect-commit", help="full commit id of this kit, taken from outside this repository")
    ap.add_argument("--no-negative-controls", action="store_true", help="skip the attack suite (it is reported as not run)")
    a = ap.parse_args()
    if not a.all:
        ap.print_help(); return 2
    pins, protocol, claims = load("pins.json"), load("protocol.json"), load("claims.json")
    fetched = fetch(a.evidence, pins) if a.fetch else "no download: evidence already on disk was used"
    t0 = time.time()
    try:
        ctx = K.Ctx(open_stores(a.evidence, pins), pins, protocol, claims)
    except EvidenceError as e:
        print(f"cannot open evidence: {e}\nRun fetch_evidence.sh first, or pass --evidence DIR.", file=sys.stderr); return 2
    ctx.values["evidence_download"] = fetched
    results = [kit_independence()] + kit_integrity(expect_commit=a.expect_commit) + store_integrity(a.evidence, pins) + run_checks(ctx, network=a.network)
    try:
        att = [] if a.no_negative_controls else attacks(a.evidence, pins, protocol, claims)
    except (EvidenceError, OSError, ValueError, KeyError) as e:  # damaged evidence must give a failed report, not a crash
        att = []
        results.append(K.res("C15b", 15, "Negative-control suite could not run on this evidence", K.FAIL, "integrity", detail=f"{type(e).__name__}: {e}"))
    results.append(K.res("C15", 15, "Negative-control suite executed" if att else "Negative-control suite NOT RUN (--no-negative-controls)",
                         K.OK if att and all(x["rejected"] for x in att) else K.FAIL, "integrity", actual=f"{sum(x['rejected'] for x in att)}/{len(att)} attacks rejected"))
    runtime = time.time() - t0
    env = env_info(a.evidence)
    results.append(K.res("C18", 18, "Machine-readable report written", K.OK, "integrity", actual=os.path.join(a.out, "audit_report.json")))
    results.append(K.res("C19", 19, "Human-readable report written", K.OK, "integrity", actual=os.path.join(a.out, "AUDIT_REPORT.md")))
    overall, missed = write_reports(a.out, results, att, ctx, claims, round(runtime, 2), env, a.network)
    for s in ctx.stores.values(): s.close()
    n = {k: sum(r["status"] == k for r in results) for k in (K.OK, K.FAIL, K.FLAG, K.UNAV)}
    flags = [r for r in results if r["status"] == K.FLAG]
    print("\n" + "=" * 78)
    print(f"RESULT: {overall}")
    print(f"  {n[K.OK]} checks verified, {n[K.FAIL]} failed, {n[K.FLAG]} flagged for a human to read, {n[K.UNAV]} unavailable")
    print(f"  {len(att) - missed}/{len(att)} deliberate tampering attacks were caught")
    if flags:
        print("  Flagged findings (scientific or documentation issues, not tampering):")
        for r in flags: print(f"   - {r['name'][:110]}")
    print("  What this proves: the published evidence is intact and the published numbers listed in the report follow from the raw data.")
    print("  What it does NOT prove: that any RSI claim is true, or that anything was replicated. See docs/REPLICATE.md.")
    print("=" * 78)
    print(f"{overall}\nchecks: {n}  negative controls rejected: {len(att) - missed}/{len(att)}  runtime: {runtime:.1f} s\nreports: {a.out}/audit_report.json, {a.out}/AUDIT_REPORT.md")
    return 1 if n[K.FAIL] else 0


if __name__ == "__main__":
    sys.exit(main())
