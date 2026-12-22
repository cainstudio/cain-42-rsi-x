"""CAIN-42 independent audit kit: the checks.

Every check reads evidence only through ia_git.GitStore (pinned commits, objects re-hashed) and computes with
ia_stats (independent implementations). Nothing here imports, calls or trusts CAIN-42 code or CAIN-42 verdicts:
published numbers are only ever the *expected* side of a comparison.
"""
import hashlib, json, re
from collections import defaultdict

import ia_stats as st
from ia_git import EvidenceError, clean_env

OK, FAIL, FLAG, UNAV = "VERIFIED", "FAILED", "FLAGGED", "UNAVAILABLE"


class Ctx:
    def __init__(self, stores, pins, protocol, claims):
        self.stores, self.pins, self.protocol, self.claims = stores, pins, protocol, claims
        self.values = {}          # independently computed values, by key
        self.published = {}       # published values read from evidence, by key
        self.cache = {}

    def pin(self, name):
        return self.pins["pins"][name]["commit"]

    def store(self, name):
        return self.stores[self.pins["pins"][name]["repo"]]

    def read(self, pin, path):
        k = (pin, path)
        if k not in self.cache:
            self.cache[k] = self.store(pin).read(self.pin(pin), path)
        return self.cache[k]

    def json(self, pin, path):
        return json.loads(self.read(pin, path))

    def jsonl(self, pin, path):
        return [json.loads(l) for l in self.read(pin, path).decode().splitlines() if l.strip()]


def res(cid, cat, name, status, kind, refs=None, expected=None, actual=None, detail=None):
    return {"id": cid, "category": cat, "name": name, "status": status, "kind": kind, "evidence": refs or [],
            "expected": expected, "actual": actual, "detail": detail}


def close(a, b, tol):
    return abs(a - b) <= tol


S13E = "experiments/stage_13/evidence/main_1fe732d/"
S14 = "experiments/stage_14/"
HDA = "CAIN42_HDA1_RSI_MISSION_2026-12-11/"


# ---------------- 1. completeness ----------------
def c01_completeness(ctx):
    need = set()
    for c in ctx.claims["claims"]:
        for e in c["raw_evidence"] + c.get("protocol_files", []) + c.get("published_result_files", []):
            need.add((e["pin"], e["path"]))
    missing = sorted(f"{p}:{f}" for p, f in need if not ctx.store(p).exists(ctx.pin(p), f))
    return [res("C01", 1, "Evidence package completeness: every file the claim registry depends on exists at its pinned commit",
                FAIL if missing else OK, "integrity", expected=len(need), actual=len(need) - len(missing), detail={"missing": missing})]


# ---------------- 2 + 3. SHA-256 manifests (objects are SHA-1 verified as they are read) ----------------
MANIFESTS = [("stage12", "experiments/stage_12/SHA256SUMS.txt"), ("stage13", "experiments/stage_13/EVIDENCE_SHA256SUMS.txt"),
             ("stage13_freeze", "experiments/stage_13/SHA256SUMS.txt"), ("stage14", "experiments/stage_14/EVIDENCE_SHA256SUMS.txt"),
             ("stage15_rev3_and_rev2", "experiments/stage_15_proposal/rev2/MANIFEST_SHA256.txt"),
             ("stage15_rev3_and_rev2", "experiments/stage_15_proposal/rev3/MANIFEST_SHA256.txt"),
             ("stage15_rev4", "experiments/stage_15_proposal/rev4/STAGE15_REV4_SHA256SUMS.txt"),
             ("stage15_rev5", "experiments/stage_15_proposal/rev5_handoff/STAGE15_REV5_HANDOFF_SHA256SUMS.txt"),
             ("stage16", "experiments/stage_16_review/STAGE16_SHA256SUMS.txt"), ("main", "verification/SHA256SUMS.txt"),
             ("hda1_stream_v2", HDA + "CAIN_REPRODUCTION_PACKAGE/SHA256SUMS.txt")]


def c02_c03_manifests(ctx):
    out, total_files, total_bytes = [], 0, 0
    for pin, mpath in MANIFESTS:
        s, c = ctx.store(pin), ctx.pin(pin)
        try:
            lines = [l for l in ctx.read(pin, mpath).decode().splitlines() if l.strip() and not l.startswith("#")]
        except EvidenceError as e:
            out.append(res("C03", 3, f"Manifest {pin}:{mpath}", FAIL, "integrity", detail=str(e))); continue
        entries = []
        for l in lines:
            h, p = l.split(None, 1); p = p.strip().lstrip("*")
            while p.startswith("./"): p = p[2:]
            entries.append((h.lower(), p))
        mdir = mpath.rsplit("/", 1)[0]
        bases = [mdir + "/", mdir.rsplit("/", 1)[0] + "/" if "/" in mdir else "", ""]
        base = next((b for b in bases if s.exists(c, b + entries[0][1])), None)
        if base is None:
            out.append(res("C03", 3, f"Manifest {pin}:{mpath}", FAIL, "integrity", detail="cannot resolve manifest base directory")); continue
        bad, miss = [], []
        for h, p in entries:
            full = base + p
            try:
                b = s.read(c, full)
            except EvidenceError:
                miss.append(full); continue
            total_files += 1; total_bytes += len(b)
            if hashlib.sha256(b).hexdigest() != h:
                bad.append(full)
        out.append(res("C02", 2, f"SHA-256 of every file listed in {pin}:{mpath}", FAIL if (bad or miss) else OK, "integrity",
                       refs=[f"{pin}:{mpath}"], expected=len(entries), actual=len(entries) - len(bad) - len(miss),
                       detail={"mismatch": bad[:20], "missing": miss[:20], "base": base or "<repo root>"}))
    ctx.values["manifest_files_hashed"] = total_files; ctx.values["manifest_bytes_hashed"] = total_bytes
    # files listed in the Stage 13 freeze manifest that changed after the freeze: each must be explained by the
    # supplemental correction record (Stage 18); any unexplained change fails. The original manifest is never edited.
    import os
    fz = [l.split(None, 1)[1].strip() for l in ctx.read("stage13_freeze", "experiments/stage_13/SHA256SUMS.txt").decode().splitlines() if l.strip()]
    changed = [p for p in fz if ctx.store("stage13").resolve(ctx.pin("stage13"), p) != ctx.store("stage13").resolve(ctx.pin("stage13_freeze"), p)]
    cpath = os.path.join(os.path.dirname(os.path.abspath(__file__)), "registry", "corrections", "stage13_freeze_manifest_correction.json")
    corr = json.load(open(cpath, encoding="utf-8")) if os.path.isfile(cpath) else None
    probs = []
    if corr is None:
        probs.append("correction record missing")
    else:
        man = ctx.read("stage13_freeze", "experiments/stage_13/SHA256SUMS.txt")
        if hashlib.sha256(man).hexdigest() != corr["original_manifest"]["sha256"]:
            probs.append("original manifest differs from the one the correction record describes")
        if sorted(changed) != [corr["affected_file"]]:
            probs.append(f"changed files {changed} are not exactly the recorded affected file")
        for v in corr["versions"]:
            r = ctx.store("stage13").resolve(v["commit"], corr["affected_file"])
            if r is None or r[1] != v["git_blob"] or hashlib.sha256(ctx.store("stage13").raw(r[1])[1]).hexdigest() != v["sha256"]:
                probs.append(f"recorded version at {v['commit'][:7]} does not match the git object")
        if corr["versions"][0]["sha256"] != corr["original_entry_sha256"]:
            probs.append("first recorded version is not the original manifest entry")
        if corr["versions"][-1]["commit"] != ctx.pin("stage13"):
            probs.append("correction record does not cover the audited results commit")
    out.append(res("C03", 3, "Stage 13 freeze manifest (1fe732d, preserved unchanged): every file changed since the freeze is explained by the published correction record",
                   OK if not probs else FAIL, "integrity", refs=["stage13_freeze:experiments/stage_13/SHA256SUMS.txt", "registry/corrections/stage13_freeze_manifest_correction.json"],
                   actual={"changed_since_freeze": changed, "problems": probs},
                   detail="Historical finding (Stage 17 flag F4): the freeze manifest lists STAGE_13_STATUS.md, which was edited at 4f87520 and 3f626d5. "
                          "The original stays as published; the correction record gives the hash at each commit. Any further unrecorded change fails this check."))
    return out


# ---------------- 4 + 5. provenance and historical references ----------------
def c04_provenance(ctx, network=False):
    out = []
    for name, p in ctx.pins["pins"].items():
        s = ctx.store(name)
        try:
            cm = s.commit(p["commit"])
            ok = cm["parents"][:1] == ([p["parent"]] if p["parent"] else []) and cm["subject"].startswith(p["subject_prefix"])
            out.append(res("C04", 4, f"Pinned commit {name} exists, re-hashes correctly, has the recorded parent and subject", OK if ok else FAIL,
                           "integrity", refs=[p["commit"]], expected={"parent": p["parent"], "subject": p["subject_prefix"]},
                           actual={"parent": (cm["parents"] or [None])[0], "subject": cm["subject"][:60]}))
        except EvidenceError as e:
            out.append(res("C04", 4, f"Pinned commit {name}", FAIL, "integrity", refs=[p["commit"]], detail=str(e))); continue
        if p.get("historical"):
            continue
        local = s.local_ref("refs/remotes/origin/" + p["branch"]) or s.local_ref(p["branch"])
        if local is None:
            out.append(res("C04", 4, f"Local branch {p['branch']} present in the evidence clone", FLAG, "integrity", detail="branch ref not in clone; pinned commit audited directly"))
        elif local != p["commit"]:
            out.append(_advance(s, p, local, "local clone"))
    if network:
        import subprocess
        for repo, meta in ctx.pins["repositories"].items():
            r = subprocess.run(["git", "ls-remote", meta["url"]], capture_output=True, text=True, timeout=60, env=clean_env())
            heads = {l.split()[1].replace("refs/heads/", ""): l.split()[0] for l in r.stdout.splitlines() if "refs/heads/" in l}
            for name, p in ctx.pins["pins"].items():
                if p["repo"] != repo or p.get("historical"): continue
                h = heads.get(p["branch"])
                if h == p["commit"]:
                    out.append(res("C04", 4, f"GitHub head of {p['branch']} (network)", OK, "integrity", expected=p["commit"], actual=h))
                elif h and p.get("mutable_branch") and ctx.store(name).exists_commit(h):
                    out.append(_advance(ctx.store(name), p, h, "GitHub (network)"))
                else:
                    out.append(res("C04", 4, f"GitHub head of {p['branch']} (network)", FLAG if p.get("mutable_branch") and h else FAIL, "integrity",
                                   expected=p["commit"], actual=h, detail="head not in the local clone; re-run fetch_evidence.sh" if p.get("mutable_branch") and h else "protected branch moved or missing"))
    return out


DOC_ALLOW = ("README.md", "EVIDENCE_INDEX.md", "investors/*.md", "verification/SHA256SUMS.txt")
# Workflow files are not judged here: check C20 validates them against the workflow-approval manifest (Stage 18).


def _files(s, commit):
    """path -> blob id for the whole commit, using the kit's own tree parser."""
    out, stack = {}, [("", s.commit(commit)["tree"])]
    while stack:
        base, oid = stack.pop()
        for name, (mode, child) in s.tree(oid).items():
            p = f"{base}/{name}" if base else name
            if mode.startswith("40"): stack.append((p, child))
            else: out[p] = child
    return out


def _advance(s, p, head, where):
    """A branch head differs from its pin. Protected branch: FAIL. Mutable documentation branch (main): the head must descend from the pin and
    every changed path must be on the documentation allow-list; then VERIFIED (docs-only advance), otherwise FLAGGED for a human to read."""
    import fnmatch
    name = f"Branch {p['branch']} head ({where}) vs pin"
    if not p.get("mutable_branch"):
        return res("C04", 4, name, FAIL, "integrity", expected=p["commit"], actual=head, detail="protected branch head differs from the pin")
    if not s.is_ancestor(p["commit"], head):
        return res("C04", 4, name, FAIL, "integrity", expected=p["commit"], actual=head, detail="pin is not an ancestor of the head: history rewritten")
    a, b = _files(s, p["commit"]), _files(s, head)
    changed = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    other = [k for k in changed if not any(fnmatch.fnmatchcase(k, g) for g in DOC_ALLOW) and not k.startswith(".github/workflows/")]
    return res("C04", 4, name + (": documentation-only advance" if not other else ": non-documentation changes since the pin"), OK if not other else FLAG,
               "integrity", expected=f"descendant of {p['commit'][:12]} changing only {', '.join(DOC_ALLOW)}; workflow files are judged by C20", actual={"head": head, "changed": changed[:40], "non_documentation": other[:40]},
               detail=None if not other else "Files outside the documentation allow-list changed after the kit's pin. The pinned commit is still what is audited; "
                                             "the newer files are NOT audited by this run.")


def c05_history(ctx):
    out = []
    for a, b in ctx.pins["ancestry"]:
        ok = ctx.store(a).is_ancestor(ctx.pin(a), ctx.pin(b))
        out.append(res("C05", 5, f"{a} is an ancestor of {b}", OK if ok else FAIL, "integrity", refs=[ctx.pin(a), ctx.pin(b)]))
    rec = ctx.json("stage16", "experiments/stage_16_review/baseline/STAGE16_BASELINE_RECORD.json")
    log = ctx.read("stage16", "experiments/stage_16_review/baseline/baseline_console_log.txt").decode()
    want = {k: ctx.pin(k) for k in ("stage14", "stage15_rev3_and_rev2", "stage15_rev4", "stage15_rev5")}
    miss = [k for k, v in want.items() if v not in log]
    out.append(res("C05", 5, "Commit ids recorded in the Stage 16 baseline log equal this kit's pins", FAIL if miss else OK, "integrity",
                   refs=["stage16:experiments/stage_16_review/baseline/baseline_console_log.txt"], detail={"not_found": miss}))
    r5 = ctx.json("stage16", "experiments/stage_16_review/baseline/rev5_verifier_rerun_e96baed_remote_39of40_FAIL_stale_main_pin.json")
    out.append(res("C05", 5, "Preserved failed rev5 verifier run (39/40, stale main pin) is present and unchanged in meaning", OK if r5["passed"] == 39 and r5["total"] == 40 else FAIL,
                   "integrity", actual=f'{r5["passed"]}/{r5["total"]}'))
    return out


# ---------------- 6. configuration integrity ----------------
def c06_config(ctx):
    out = []
    pre = ctx.read("stage13", "experiments/stage_13/prereg/PREREGISTRATION.json"); res13 = ctx.json("stage13", S13E + "RESULTS.json")
    grant = ctx.json("stage13", S13E + "grant_used.json")
    h = hashlib.sha256(pre).hexdigest()
    ok = h == res13["meta"]["prereg_sha256"] == grant["prereg_sha256"]
    out.append(res("C06", 6, "Stage 13 preregistration (prereg/PREREGISTRATION.json) hashes to the value recorded in RESULTS.meta and in the signed grant", OK if ok else FAIL,
                   "integrity", expected=grant["prereg_sha256"], actual=h))
    same = json.loads(pre) == ctx.json("stage13", S13E + "prereg_frozen.json")
    out.append(res("C06", 6, "Stage 13 evidence copy prereg_frozen.json has exactly the same content as the hashed preregistration (it is re-serialised, so bytes differ)",
                   OK if same else FAIL, "integrity"))
    so_pre = ctx.read("hda1_stream_v2", HDA + "CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json"); so = ctx.json("hda1_stream_v2", HDA + "CAIN_SECOND_ORDER_RSI_RESULTS.json")
    h2 = hashlib.sha256(so_pre).hexdigest()
    out.append(res("C06", 6, "HDA RSI-SO-1 preregistration hashes to the prereg_sha256 recorded in its results", OK if h2 == so["prereg_sha256"] else FAIL,
                   "integrity", expected=so["prereg_sha256"], actual=h2))
    fz = ctx.json("hda1_stream_v2", HDA + "HDA1_FORENSIC_AUDIT_AND_FRESH20.json")["frozen_hda1_audit"]["file_hashes"]
    bad = [p for p, v in fz.items() if hashlib.sha256(ctx.read("hda1_stream_v2", p)).hexdigest() != v["expected"]]
    out.append(res("C06", 6, "The 8 frozen HDA-1 source files hash to their recorded frozen values", FAIL if bad else OK, "integrity",
                   expected=len(fz), actual=len(fz) - len(bad), detail={"mismatch": bad}))
    return out


# ---------------- 7, 8, 9. seeds, raw completeness, exclusions ----------------
def _s14_rows(ctx):
    if "s14" not in ctx.cache:
        ctx.cache["s14"] = ctx.jsonl("stage14", S14 + "data/replay_rep0.jsonl") + ctx.jsonl("stage14", S14 + "data/replay_reps1_7.jsonl")
    return ctx.cache["s14"]


def c07_c08_c09(ctx):
    out, E = [], ctx.protocol["expected_counts"]
    rows = _s14_rows(ctx); lin = defaultdict(set)
    for r in rows: lin[(r["arm"], r["rep"])].add(r["g"])
    full = all(v == set(range(E["stage14_replay_generations_per_lineage"])) for v in lin.values())
    ok = len(lin) == E["stage14_replay_lineages"] and full and len(rows) == len(lin) * E["stage14_replay_generations_per_lineage"]
    out.append(res("C08", 8, "Stage 14 replay: every lineage present with every generation exactly once", OK if ok else FAIL, "integrity",
                   expected=f'{E["stage14_replay_lineages"]}x{E["stage14_replay_generations_per_lineage"]}', actual=f"{len(lin)} lineages, {len(rows)} rows"))
    out.append(res("C14", 14, "Stage 14 replay: every generation hash-identical to the Stage 13 checkpoint, runs equal to recorded",
                   OK if all(r["replay_hash_match"] and r["replay_oracle_runs"] == r["recorded_compute_runs"] for r in rows) else FAIL, "integrity"))
    cf = ctx.jsonl("stage14", S14 + "data/cf14/cf14_rows.jsonl"); byv = defaultdict(set)
    for r in cf: byv[r["variant"]].add(int(r["rep"]))
    okc = (len(byv) == E["stage14_cf_variants"] and all(v == set(range(E["stage14_cf_replicates"])) for v in byv.values())
           and all(len(r["gens"]) == E["stage14_cf_generations"] for r in cf))
    out.append(res("C08", 8, "Stage 14 library counterfactual: 3 variants x 32 replicates x 8 generations present", OK if okc else FAIL, "integrity",
                   actual={k: len(v) for k, v in byv.items()}))
    pub = ctx.json("stage14", S14 + "diagnostics/D14L_CF_ANALYSIS.json")
    eqc = all(int(r["compute_runs"]) == E["stage14_cf_compute_runs_per_lineage"] for r in cf)
    mr = pub["missing_replicates"]; no_missing = (mr == []) or (isinstance(mr, dict) and all(v == [] for v in mr.values()))
    ok9 = no_missing and pub["data_problems"] == [] and okc and eqc
    out.append(res("C09", 9, "Stage 14 counterfactual: no missing replicates or exclusions (published claim vs recount); equal compute per lineage",
                   OK if ok9 else FAIL, "integrity", expected="0 missing, 0 problems, 13184 runs each",
                   actual={"published_missing": pub["missing_replicates"], "published_problems": pub["data_problems"], "equal_compute": eqc}))
    # Stage 13 lineage files
    s, c = ctx.store("stage13"), ctx.pin("stage13"); counts = defaultdict(set); nfiles = 0
    for p in s.walk(c, S13E + "lineages"):
        parts = p.split("/"); counts[(parts[-4], parts[-3])].add(parts[-2]); nfiles += 1
    arms_b = {a for (ph, a) in counts if ph == "phase_b"}
    okl = len(arms_b) == E["stage13_phase_b_arms"] and all(len(v) == E["stage13_replicates"] for v in counts.values()) and nfiles == len(counts) * 32 * 9
    out.append(res("C08", 8, "Stage 13: every lineage directory (1 phase A + 6 phase B arms x 32 replicates) has G0-G7 and FINAL", OK if okl else FAIL,
                   "integrity", expected=f"{(1 + E['stage13_phase_b_arms']) * 32 * 9} files", actual=f"{nfiles} files, {len(counts)} arm groups"))
    # HDA seeds
    pre = ctx.json("hda1_stream_v2", HDA + "CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json"); so = ctx.json("hda1_stream_v2", HDA + "CAIN_SECOND_ORDER_RSI_RESULTS.json")
    seeds = set(pre["seeds"]); by = defaultdict(set)
    for r in so["raw_rows"]: by[r["arm"]].add(r["seed"])
    oks = len(seeds) == E["so_seeds"] and len(by) == E["so_arms"] and all(v == seeds for v in by.values()) and len(so["raw_rows"]) == E["so_seeds"] * E["so_arms"]
    out.append(res("C07", 7, "RSI-SO-1: every arm ran exactly the 20 preregistered (beacon-derived) seeds; no extra or missing rows", OK if oks else FAIL,
                   "integrity", expected=f"{E['so_arms']} arms x {E['so_seeds']} prereg seeds", actual={a: len(v) for a, v in by.items()}))
    cm = ctx.json("hda1_stream_v2", HDA + "CAIN_COMPUTE_MATCHED_COMPARISONS.json"); conf, dev = cm["confirmatory"], cm["development"]
    cs = set(conf["seeds"]); byc = defaultdict(set)
    for r in conf["raw_rows"]: byc[r["name"]].add(r["seed"])
    okv = (len(cs) == E["sv2_confirmatory_seeds"] and not (cs & set(dev["seeds"])) and len(byc) == E["sv2_arms"] and all(v == cs for v in byc.values())
           and len(conf["raw_rows"]) == E["sv2_confirmatory_seeds"] * E["sv2_arms"])
    out.append(res("C07", 7, "Stream V2: 30 confirmatory seeds, disjoint from development seeds, every arm complete", OK if okv else FAIL, "integrity",
                   actual={"confirmatory": len(cs), "overlap_with_dev": len(cs & set(dev["seeds"])), "arms": len(byc)}))
    return out


# ---------------- 10 + 11. independent statistics and agreement ----------------
def _phase_stats(rows, delta):
    lin = defaultdict(list)
    for r in rows: lin[(r["arm"], r["rep"])].append(r)
    before, after, clusters = [], [], []
    for k, v in lin.items():
        v.sort(key=lambda r: r["g"]); seen = False; cb, ca = [], []
        for r in v:
            (ca if seen else cb).append(r)
            if r["retained"]: seen = True
        before += cb; after += ca; clusters.append((cb, ca))

    def rc(r):
        return next((c for c in r["candidates"] if c["gate"] and c["gate"].get("retained")), None)

    def stats(G):
        f1 = [r for r in G if any(c["truth_gain"] > delta for c in r["candidates"])]
        f2 = [r for r in f1 if any(c["finalist"] and c["truth_gain"] > delta for c in r["candidates"])]
        f3 = [r for r in f2 if rc(r) and rc(r)["truth_gain"] > delta]
        tr = [r for r in G if r["retained"] and rc(r) and rc(r)["truth_gain"] > delta]
        rets = [r for r in G if r["retained"]]; prec = [r for r in rets if rc(r)["truth_gain"] > 0]
        return {"n": len(G), "f1": len(f1) / len(G), "f2": len(f2) / len(f1) if f1 else None, "f3": len(f3) / len(f2) if f2 else None,
                "f3_k_of_n": [len(f3), len(f2)], "TR": len(tr) / len(G), "TR_count": len(tr), "retain_rate": len(rets) / len(G),
                "precision_k_of_n": [len(prec), len(rets)]}
    b, a = stats(before), stats(after)
    ci_after = st.cluster_bootstrap_ratio(clusters, lambda c: sum(1 for r in c[1] if r["retained"] and rc(r) and rc(r)["truth_gain"] > delta),
                                          lambda c: len(c[1]))
    return b, a, ci_after


def c10_c11_stats(ctx):
    out, P = [], ctx.protocol["thresholds"]
    # Stage 14 C1
    b, a, ci = _phase_stats(_s14_rows(ctx), P["stage14_real_gain_delta"]["value"])
    ctx.values["stage14_C1"] = {"before": b, "after": a, "TR_after_lineage_bootstrap_ci95_independent": ci}
    rep = ctx.read("stage14", S14 + "STAGE_14_DIAGNOSTIC_REPORT.md").decode()
    pub = ctx.json("stage14", S14 + "diagnostics/D14R_REPLAY_ANALYSIS.json")["by_phase"]["after_first_retain"]
    checks = [("before n", b["n"], 89), ("after n", a["n"], 295), ("f1 before", round(b["f1"], 3), 0.787), ("f1 after", round(a["f1"], 3), 0.136),
              ("f2 before", round(b["f2"], 3), 0.914), ("f2 after", round(a["f2"], 3), 0.525), ("f3 before", round(b["f3"], 3), 0.656),
              ("f3 after", round(a["f3"], 3), 0.048), ("TR before", round(b["TR"], 3), 0.472), ("TR after", round(a["TR"], 4), 0.0034),
              ("retain rate before", round(b["retain_rate"], 3), 0.517), ("retain rate after", round(a["retain_rate"], 3), 0.031),
              ("precision before", b["precision_k_of_n"], [45, 46]), ("precision after", a["precision_k_of_n"], [6, 9]),
              ("after f1 vs D14R JSON", round(a["f1"], 4), pub["any_cand_gain_gt_0.02"]["rate"])]
    report_text_ok = all(s in rep for s in ("0.787 [", "0.136 [", "0.914 [", "0.525 [", "0.656 [", "0.048 [", "0.472 [", "0.0034 [", "(45/46)", "(6/9)", "**1 generation in 295**"))
    bad = [(k, x, y) for k, x, y in checks if x != y]
    out.append(res("C11", 11, "Stage 14 C1 (collapse of genuine retention): independent recount from 384 raw generation rows equals every published point value",
                   FAIL if bad or not report_text_ok else OK, "scientific", refs=["stage14:" + S14 + "data/replay_*.jsonl", "stage14:" + S14 + "STAGE_14_DIAGNOSTIC_REPORT.md"],
                   expected={k: y for k, _, y in checks}, actual={k: x for k, x, _ in checks}, detail={"mismatches": bad, "values_found_in_report_text": report_text_ok,
                   "independent_TR_after_ci95_lineage_bootstrap": [round(v, 4) for v in ci], "published_TR_after_ci95": [0.000, 0.011],
                   "note": "Point values must match exactly. The CI uses this kit's own bootstrap (different resampling stream), so it is reported, not asserted."}))
    # Stage 14 library counterfactual
    cf = ctx.jsonl("stage14", S14 + "data/cf14/cf14_rows.jsonl"); cnt = defaultdict(dict)
    for r in cf: cnt[r["variant"]][int(r["rep"])] = sum(1 for g in r["gens"] if g["retained"] and g["confirm_gain"] > 0)
    lv = ctx.json("stage14", S14 + "diagnostics/D14L_VERDICTS.json")["primary_confirmed_retains"]
    m = P["stage14_library_margin"]["value"]; comp = {}
    for key, (x, y) in {"D1": ("C_REPRO", "C_SCR"), "D2": ("C_REPRO", "C_EMPTY"), "D3": ("C_SCR", "C_EMPTY")}.items():
        d = [cnt[x][i] - cnt[y][i] for i in range(32)]; pr = st.paired(d)
        comp[key] = {"pair": f"{x}-{y}", "mean": pr["mean"], "ci95_t_independent": [round(v, 4) for v in pr["ci95_t"]],
                     "ci95_boot_independent": [round(v, 4) for v in st.bootstrap_mean_ci(d)], "published_mean": lv["means"][key],
                     "published_ci95": lv["ci95"][key], "equivalence_within_margin_shown": -m < pr["ci95_t"][0] and pr["ci95_t"][1] < m,
                     "superiority_shown": pr["ci95_t"][0] > 0}
    ctx.values["stage14_library"] = comp
    okl = all(close(v["mean"], v["published_mean"], 1e-9) for v in comp.values())
    unresolved = all(not v["equivalence_within_margin_shown"] and not v["superiority_shown"] for v in comp.values())
    out.append(res("C11", 11, "Stage 14 library counterfactual: independent paired means equal published D1-D3; neither superiority nor equivalence within ±0.3 is shown (published: UNRESOLVED)",
                   OK if okl and unresolved and set(lv[k] for k in ("L1", "L2", "L3")) == {"UNRESOLVED"} else FAIL, "scientific", actual=comp))
    # Stage 13
    r13 = ctx.json("stage13", S13E + "RESULTS.json"); g = r13["gate_calibration_raw"]["null"]
    k = sum(1 for x in g if x["clustered_bonf_retain"]); n = len(g); cp = st.clopper_pearson(k, n); up = st.cp_upper_one_sided(k, n)
    G1 = r13["G1_gate_calibration"]
    ok = k == G1["clustered_bonf_false_retains"] and n == G1["n_null"] and close(cp[0], G1["clustered_bonf_ci95"][0], 6e-5) and close(cp[1], G1["clustered_bonf_ci95"][1], 6e-5) and close(up, G1["clustered_bonf_upper95"], 6e-5)
    ctx.values["stage13_G1"] = {"false_retains": k, "n_null": n, "rate": k / n, "cp95": cp, "cp_upper95_one_sided": up}
    out.append(res("C11", 11, "Stage 13 G1 gate calibration: false retains under null recounted from raw null rows; exact Clopper-Pearson interval recomputed",
                   OK if ok else FAIL, "scientific", expected={"k": G1["clustered_bonf_false_retains"], "ci95": G1["clustered_bonf_ci95"], "upper95": G1["clustered_bonf_upper95"]},
                   actual={"k": k, "n": n, "ci95": [round(v, 4) for v in cp], "upper95": round(up, 4)},
                   detail="Independent conclusion: the gate's false-retain rate (8.5%) exceeds a 5% target; the published verdict NOT SUPPORTED follows from the data."))
    cyc = r13["cycles_phase_b"]; succ = defaultdict(dict)
    for key, lst in cyc.items():
        arm, rep = key.split("|"); succ[arm][int(rep)] = sum(1 for c in lst if c.get("successful"))
    for arm in r13["descriptive_phase_b"]:
        for i in range(32): succ[arm].setdefault(i, 0)
    d = [succ["B13_FULL"][i] - succ["B13_NONE_ADAPT"][i] for i in range(32)]; pr = st.paired(d)
    P1 = r13["P1_primary"]
    k2 = sum(1 for i in range(32) if succ["B13_FULL"][i] >= 2); cp2 = st.clopper_pearson(k2, 32); R1 = r13["R1_repeatability"]
    full_mean = st.mean(list(succ["B13_FULL"].values()))
    ok = (close(pr["mean"], P1["mean_diff"], 1e-9) and close(full_mean, r13["descriptive_phase_b"]["B13_FULL"]["mean_successful_cycles"], 1e-9)
          and k2 == R1["k_lineages_ge2_successful_cycles"] and close(cp2[0], R1["cp95"][0], 1e-6) and close(cp2[1], R1["cp95"][1], 1e-6))
    ctx.values["stage13_P1_R1"] = {"P1_mean_diff": pr["mean"], "P1_ci95_t_independent": pr["ci95_t"], "FULL_mean": full_mean, "R1_k": k2, "R1_cp95": cp2}
    out.append(res("C11", 11, "Stage 13 P1 (inheritance raises successful cycles) and R1 (repeatability): recomputed from per-cycle records",
                   OK if ok else FAIL, "scientific", expected={"P1_mean_diff": P1["mean_diff"], "R1_k": R1["k_lineages_ge2_successful_cycles"], "R1_cp95": R1["cp95"]},
                   actual={"P1_mean_diff": pr["mean"], "P1_ci95_t": [round(v, 4) for v in pr["ci95_t"]], "R1_k": k2, "R1_cp95": [round(v, 4) for v in cp2]},
                   detail="Independent conclusion: P1 mean difference 0 with CI spanning ±0.2 is far below the MESI 0.4; R1 lower bound 0.093 < 0.3. Both NOT SUPPORTED, as published. "
                          "Limitation: 'successful' per cycle is CAIN's own per-cycle classification (criteria c1-c8); re-deriving it needs the CAIN engine (see NOT_INDEPENDENTLY_REPRODUCIBLE.md)."))
    # HDA RSI-SO-1
    so = ctx.json("hda1_stream_v2", HDA + "CAIN_SECOND_ORDER_RSI_RESULTS.json"); pre = ctx.json("hda1_stream_v2", HDA + "CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json")
    byarm = defaultdict(dict)
    for r in so["raw_rows"]: byarm[r["arm"]][r["seed"]] = r
    seeds = pre["seeds"]
    def diff(t, c, f): return [byarm[t][s][f] - byarm[c][s][f] for s in seeds]
    pso = st.paired(diff("SECOND_ORDER_RSI", "FIRST_ORDER_STATIC_META", "final_all_solve_rate"))
    pub_so = so["comparisons"]["H_SO_SECOND_ORDER_vs_FIRST_ORDER"]["final_solve"]
    pm = st.paired(diff("SECOND_ORDER_RSI", "FIRST_ORDER_STATIC_META", "pure_mech_gen4_solve"))
    ops_ratio = st.mean([byarm["SECOND_ORDER_RSI"][s]["full_ops"] for s in seeds]) / st.mean([byarm["FIRST_ORDER_STATIC_META"][s]["full_ops"] for s in seeds])
    sesoi = P["hda_so_sesoi"]["value"]; maxr = P["hda_so_max_full_ops_ratio"]["value"]
    rule = {"mean_diff >= SESOI 0.04": pso["mean"] >= sesoi, "95% t-CI lower bound > 0": pso["ci95_t"][0] > 0,
            "full_ops_ratio <= 1.15": ops_ratio <= maxr, "zero false positives": all(byarm["SECOND_ORDER_RSI"][s]["false_positives"] == 0 for s in seeds)}
    # 5th condition (missing from the Stage 17 kit; added in Stage 18): cold-start P_final solve, mean diff > 0 with CI lower bound > 0
    cs = st.paired(diff("SECOND_ORDER_RSI", "FIRST_ORDER_STATIC_META", "cold_start_p_final_solve"))
    rule["cold_start_p_final_solve mean diff > 0 and CI lower bound > 0"] = cs["mean"] > 0 and cs["ci95_t"][0] > 0
    pub_cs = so["comparisons"]["H_SO_SECOND_ORDER_vs_FIRST_ORDER"]["cold_start_p_final_solve"]
    agree_cs = close(cs["mean"], pub_cs["mean"], 5e-7) and close(cs["ci95_t"][0], pub_cs["ci95_t"][0], 5e-6) and close(cs["ci95_t"][1], pub_cs["ci95_t"][1], 5e-6)
    agree = close(pso["mean"], pub_so["mean"], 5e-7) and close(pso["ci95_t"][0], pub_so["ci95_t"][0], 5e-6) and close(pso["ci95_t"][1], pub_so["ci95_t"][1], 5e-6) and \
        (pso["wins"], pso["ties"], pso["losses"]) == (pub_so["wins"], pub_so["ties"], pub_so["losses"])
    out.append(res("C11", 11, "RSI-SO-1 cold-start P_final solve difference and t-CI recomputed from raw rows (5th preregistered condition)",
                   OK if agree_cs else FAIL, "scientific", expected={"mean": pub_cs["mean"], "ci95_t": pub_cs["ci95_t"]},
                   actual={"mean": round(cs["mean"], 6), "ci95_t": [round(v, 6) for v in cs["ci95_t"]]}))
    ctx.values["hda_so"] = {"final_solve": pso, "pure_mech_gen4": pm, "cold_start_p_final_solve": cs, "full_ops_ratio": ops_ratio, "prereg_SUPPORTED_rule_conditions": rule,
                            "prereg_SUPPORTED_rule_met": all(rule.values()), "published_verdict": so["verdict"]}
    out.append(res("C11", 11, "RSI-SO-1 (second-order RSI vs first-order static meta): paired difference and t-CI recomputed from 40 raw rows",
                   OK if agree else FAIL, "scientific", expected={"mean": pub_so["mean"], "ci95_t": pub_so["ci95_t"], "w/t/l": [pub_so["wins"], pub_so["ties"], pub_so["losses"]]},
                   actual={"mean": round(pso["mean"], 6), "ci95_t": [round(v, 6) for v in pso["ci95_t"]], "w/t/l": [pso["wins"], pso["ties"], pso["losses"]]}))
    # Stream V2
    cm = ctx.json("hda1_stream_v2", HDA + "CAIN_COMPUTE_MATCHED_COMPARISONS.json")["confirmatory"]; by2 = defaultdict(dict)
    for r in cm["raw_rows"]: by2[r["name"]][r["seed"]] = r
    s2 = cm["seeds"]; allok = True; detail = {}
    for comp_name, pubc in cm["comparisons"].items():
        t, c = comp_name.split("_vs_")
        d = [by2[t][s]["final_all_solve_rate"] - by2[c][s]["final_all_solve_rate"] for s in s2]; p2 = st.paired(d)
        ok_ = close(p2["mean"], pubc["solve"]["mean"], 5e-6) and close(p2["ci95_t"][0], pubc["solve"]["ci95_t"][0], 5e-5) and close(p2["ci95_t"][1], pubc["solve"]["ci95_t"][1], 5e-5)
        allok &= ok_; detail[comp_name] = {"mean": round(p2["mean"], 6), "ci95_t": [round(v, 6) for v in p2["ci95_t"]], "published_mean": pubc["solve"]["mean"],
                                           "published_ci95_t": pubc["solve"]["ci95_t"], "agrees": ok_}
    ratio = st.mean([by2["STREAM_V2_FULL_M3"][s]["full_ops"] for s in s2]) / st.mean([by2["HUMAN_M3"][s]["full_ops"] for s in s2])
    readme = ctx.read("hda1_stream_v2", "README.md").decode()
    ok_ratio = f"{ratio:.4f}×" in readme
    ctx.values["stream_v2"] = {"comparisons": detail, "full_ops_ratio_M3_vs_HUMAN_M3": ratio}
    out.append(res("C11", 11, f"Stream V2: all {len(detail)} published solve-rate comparisons recomputed from 330 raw rows; compute ratio 0.6728x recomputed",
                   OK if allok and ok_ratio else FAIL, "scientific", actual={"all_comparisons_agree": allok, "full_ops_ratio": round(ratio, 4), "ratio_in_readme": ok_ratio},
                   detail=detail))
    return out


# ---------------- 12 + 13. traceability and protocol consistency ----------------
REQUIRED = ["id", "statement", "hypothesis", "experiment", "raw_evidence", "protocol_files", "published_result", "published_result_files",
            "independent_procedure", "independent_checks", "confounds", "negative_controls", "reproduction_requirements",
            "external_replication_requirements", "limitations", "evidence_gaps", "verification_level_claimable_by_kit", "evidence_commit_pins"]


LEVEL_NAMES = {"L0": "UNVERIFIED", "L1": "INTEGRITY VERIFIED", "L2": "RAW-DATA RECALCULATED", "L3": "INDEPENDENTLY REPRODUCED", "L4": "INDEPENDENTLY REPLICATED"}


def c12_c13(ctx):
    out, bad, ids = [], [], set()
    known_checks = {"C01", "C02", "C03", "C04", "C05", "C06", "C07", "C08", "C09", "C11", "C14", "C16", "C20", "C21"}
    for c in ctx.claims["claims"]:
        miss = [f for f in REQUIRED if f not in c or c[f] in (None, "")]
        if c["id"] in ids: miss.append("duplicate id")
        ids.add(c["id"])
        lvl = c["verification_level_claimable_by_kit"]
        if lvl not in ("L1", "L2"): miss.append(f"level {lvl} cannot be awarded by software")
        if lvl == "L2" and not any(x in ("C11", "C14", "C21") for x in c["independent_checks"]): miss.append("L2 without an independent recomputation check")
        if any(x not in known_checks for x in c["independent_checks"]): miss.append("references unknown check")
        if c.get("level_v2") != lvl: miss.append("level_v2 differs from verification_level_claimable_by_kit")
        if c.get("level_v2_name") != LEVEL_NAMES.get(lvl): miss.append("level_v2_name does not match the level")
        if any(p not in ctx.pins["pins"] for p in c["evidence_commit_pins"]): miss.append("unknown pin")
        if any(e["pin"] not in c["evidence_commit_pins"] for e in c["raw_evidence"]): miss.append("raw evidence pin not listed")
        if miss: bad.append({c["id"]: miss})
    out.append(res("C12", 12, f"Claim registry: {len(ctx.claims['claims'])} claims, each with every required field, valid level (L1/L2 only), resolvable pins and existing checks",
                   FAIL if bad else OK, "integrity", detail=bad))
    for name, t in ctx.protocol["thresholds"].items():
        try:
            if "text" in t:
                ok = t["text"] in ctx.read(t["pin"], t["path"]).decode() and str(t["value"]) in t["text"]
                found = t["text"] if ok else None
            elif "json" in t:
                v = ctx.json(t["pin"], t["path"])
                for kk in t["json"]: v = v[kk]
                found, ok = v, v == t["value"]
            else:
                vals = {gt[t["jsonl_all_gates_field"]] for r in ctx.jsonl(t["pin"], t["path"]) for c in r["candidates"] if c["gate"] for gt in [c["gate"]]}
                found, ok = sorted(vals), vals == {t["value"]}
        except (EvidenceError, KeyError) as e:
            found, ok = repr(e), False
        out.append(res("C13", 13, f"Protocol constant '{name}' in the registry equals the value stated in the evidence", OK if ok else FAIL, "integrity",
                       refs=[f'{t["pin"]}:{t["path"]}'], expected=t["value"], actual=found))
    return out


# ---------------- 14. lineage, ledger and signature consistency ----------------
def canon(o):
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()


def c14_lineage(ctx):
    out = []
    grant = ctx.json("stage13", S13E + "grant_used.json"); pub = bytes.fromhex(ctx.read("stage13", S13E + "authority_pubkey.hex").decode().strip())
    body = {k: v for k, v in grant.items() if k != "signature"}
    sig_ok = st.ed25519_verify(pub, canon(body), bytes.fromhex(grant["signature"])) and hashlib.sha256(pub).hexdigest()[:16] == grant["issuer_fpr"]
    out.append(res("C14", 14, "Stage 13 execution grant: Ed25519 signature verified by this kit's own RFC 8032 implementation; issuer fingerprint matches",
                   OK if sig_ok else FAIL, "integrity", refs=["stage13:" + S13E + "grant_used.json"]))
    led = ctx.jsonl("stage13", S13E + "auth_ledger.jsonl"); prev = "LEDGER_GENESIS:" + hashlib.sha256(canon(grant)).hexdigest(); brk = None
    slots = {}; runs = 0
    for i, r in enumerate(led):
        b = {k: v for k, v in r.items() if k != "hash"}
        if r.get("seq") != i or r.get("prev_hash") != prev or hashlib.sha256(canon(b)).hexdigest() != r.get("hash"):
            brk = i; break
        prev = r["hash"]
        if r["event"] == "COMMIT_GEN":
            if r["detail"]["slot"] in slots: brk = f"duplicate slot {i}"; break
            slots[r["detail"]["slot"]] = r["detail"]["checkpoint_hash"]; runs += r["detail"]["oracle_runs"]
    E = ctx.protocol["expected_counts"]; mlv = ctx.json("stage13", S13E + "RESULTS.json")["main_ledger_verification"]
    lineages = {s.rsplit("|", 1)[0] for s in slots}
    ok = brk is None and len(slots) == E["stage13_ledger_generations"] == mlv["total_generations"] and len(lineages) == E["stage13_ledger_lineages"] and runs == mlv["total_oracle_runs"] and runs <= grant["max_oracle_runs"]
    out.append(res("C14", 14, "Stage 13 authorization ledger: hash chain recomputed from genesis; generation slots unique; totals equal RESULTS and within the grant",
                   OK if ok else FAIL, "integrity", expected={"generations": mlv["total_generations"], "oracle_runs": mlv["total_oracle_runs"]},
                   actual={"events": len(led), "chain_break_at": brk, "generations": len(slots), "lineages": len(lineages), "oracle_runs": runs}))
    s, c = ctx.store("stage13"), ctx.pin("stage13"); mism, chain = [], []
    for slot, h in slots.items():
        ph, arm, rep, gen = slot.split("|")
        p = f"{S13E}lineages/{ph}/{arm}/{rep}/{gen}.json"
        try:
            gj = json.loads(s.read(c, p))
        except EvidenceError:
            mism.append(p); continue
        if gj.get("hash") != h: mism.append(p)
        if gen != "G0":
            try:
                pj = json.loads(s.read(c, f"{S13E}lineages/{ph}/{arm}/{rep}/G{int(gen[1:]) - 1}.json"))
                if gj.get("prev_hash") != pj.get("hash"): chain.append(p)
            except EvidenceError:
                chain.append(p)
    out.append(res("C14", 14, "Stage 13 lineage records: every ledger-committed checkpoint hash equals the published checkpoint file; each checkpoint links to its predecessor",
                   OK if not mism and not chain else FAIL, "integrity", expected=len(slots), actual=len(slots) - len(mism),
                   detail={"hash_mismatch": mism[:10], "broken_prev_links": chain[:10]}))
    return out


# ---------------- 16 + 17. contradictions and unsupported claims ----------------
REPRO_DOCS = [("stage14", "experiments/stage_14/STAGE_14_STATUS.md", {}),
              ("stage14", "experiments/stage_14/VERIFICATION.md", {}),
              ("hda1_stream_v2", HDA + "CAIN_REPRODUCTION_PACKAGE/reproduce.sh", {"$REPO/": "", "$MISSION/": HDA})]


def _repro_instructions(ctx):
    """Do the published rerun instructions point at files that exist at the pinned commit? (Static check; nothing is executed.)"""
    out = []
    for pin, path, subs in REPRO_DOCS:
        txt = ctx.read(pin, path).decode("utf-8", "replace")
        refs = sorted(set(re.findall(r'python3?(?:\s+-[IB]+)*\s+"?([^\s"\']+\.py)', txt)))
        missing, private = [], sorted(set(re.findall(r'(/root/[^\s"\'}]+)', txt)))
        for r in refs:
            q = r
            for k, v in subs.items(): q = q.replace(k, v)
            q = q.lstrip("./")
            if not ctx.store(pin).exists(ctx.pin(pin), q):
                missing.append(r)
        ok = refs and not missing and not private
        out.append(res("C17", 17, f"Rerun instructions in {pin}:{path} reference only files that exist in the published repository", OK if ok else FLAG, "scientific",
                       refs=[f"{pin}:{path}"], actual={"scripts_referenced": refs, "missing": missing, "private_paths": private},
                       detail=None if ok else "An outside replicator following these instructions would hit missing files or a path on the authors' own machine. "
                                              "See docs/REPLICATE.md for corrected locations where the code exists elsewhere in the repository."))
    return out


def c16_c17(ctx):
    out, line = _repro_instructions(ctx), ctx.protocol["public_status_line"]
    s_main = ctx.store("main")
    head = s_main.local_ref("refs/remotes/origin/main") or s_main.local_ref("main")
    targets = [("main", "README.md", ctx.pin("main")), ("main", "investors/README.md", ctx.pin("main"))]
    if head and head != ctx.pin("main"):   # Stage 18 (hostile suite H04/H05): also the head actually in the evidence clone
        targets += [("main", "README.md", head), ("main", "investors/README.md", head)]
    for pin, path, commit in targets:
        txt = s_main.read(commit, path).decode()
        pos = re.findall(r"(SECOND-ORDER RSI|AGI|LEVEL E|INDEPENDENT EXTERNAL REPLICATION)\s*:\s*\**\s*(ESTABLISHED|SUPPORTED|ACHIEVED|DEMONSTRATED)\b", txt)
        import unicodedata
        # Stage 18 (H04): any status-style line containing a non-ASCII letter (e.g. Cyrillic 'О' in 'NОT') fails, even if the exact line also appears elsewhere
        nonascii = sorted({f"U+{ord(ch):04X}" for ln in txt.splitlines() if re.search(r"(AGI|SECOND-ORDER|LEVEL E|REPLICATION|RSI)\s*:", ln, re.I)
                           for ch in ln if ord(ch) > 127 and unicodedata.category(ch).startswith("L")})
        out.append(res("C16", 16, f"Public status on {path} (main at {commit[:7]}{', pin' if commit == ctx.pin('main') else ', current head'}): exact five-part status present and no positive status claim",
                       OK if line in txt and not pos and not nonascii else FAIL, "scientific", refs=[f"main@{commit[:12]}:{path}"],
                       actual={"exact_line_present": line in txt, "positive_claims": pos, "non_ascii_letters_in_status_lines": nonascii}))
    v = ctx.values.get("hda_so")
    if v:
        out.append(res("C16", 16, "RSI-SO-1 published verdict 'SECOND_ORDER_RSI_PARTIALLY_SUPPORTED' vs its own preregistered rule", FLAG, "scientific",
                       refs=["hda1_stream_v2:" + HDA + "CAIN_SECOND_ORDER_RSI_PREREGISTRATION.json"], expected="verdict derivable from prereg rule",
                       actual={"SUPPORTED_rule_met": v["prereg_SUPPORTED_rule_met"], "conditions": v["prereg_SUPPORTED_rule_conditions"]},
                       detail="The prereg defines SUPPORTED as all five conditions and otherwise says 'honestly report PARTIAL or SECOND_ORDER_RSI_NOT_SUPPORTED' without any "
                              "criterion separating PARTIAL from NOT_SUPPORTED. Recomputed from raw rows: 3 of 5 conditions met (ops ratio, zero false positives, cold start); the primary "
                              "effect fails (mean +0.020 < SESOI 0.04; CI lower bound -0.025 <= 0). The preregistered SUPPORTED outcome is therefore not reached, and choosing PARTIAL "
                              "over NOT_SUPPORTED was not governed by any preregistered rule. Stage 18 disposition (experiments/stage_18/remediation/F1_RSI_SO1_ADDENDUM.md): "
                              "conservative reading NOT SUPPORTED, consistent with SECOND-ORDER RSI: NOT SUPPORTED. This flag stays until the published HDA artifact is annotated by its owner."))
    hr = ctx.read("hda1_stream_v2", "README.md").decode()
    ext = "external verification of CAIN-42" in hr.lower() or "External verification of CAIN-42" in hr
    out.append(res("C16", 16, "HDA repository README: claims of 'external verification' vs the status INDEPENDENT EXTERNAL REPLICATION: NOT ESTABLISHED",
                   FLAG if ext else OK, "scientific", refs=["hda1_stream_v2:README.md"],
                   detail="The README credits named parties with external verification. This kit cannot verify who they are, their independence or what they checked; "
                          "under this kit's levels such a review is not L5 (independent replication) unless it re-ran the experiments. Its own status line also omits the "
                          "SECOND-ORDER and EXTERNAL REPLICATION fields." if ext else None))
    rec = ctx.json("stage15_rev4", "experiments/stage_15_proposal/rev4/STAGE15_REV4_RECORD.json"); stt = {b["id"]: b["status"] for b in rec["blockers"]}
    okb = all(stt[f"X{i}"] == "OPEN" for i in range(1, 17) if i != 8) and stt["X8"] == "NOT TESTABLE" and set(rec["authorization"][k] for k in ("freeze", "grant", "pilot", "confirmatory")) == {"NOT AUTHORIZED"}
    out.append(res("C16", 16, "Stage 15 record: X1-X7, X9-X16 OPEN; X8 NOT TESTABLE; nothing authorized (no Stage 15 result exists to audit)", OK if okb else FAIL, "scientific", actual=stt))
    l1_only = [c["id"] for c in ctx.claims["claims"] if c["verification_level_claimable_by_kit"] == "L1"]
    out.append(res("C17", 17, "Claims whose published calculations this kit does not independently reproduce (integrity-only, L1)", FLAG if l1_only else OK, "scientific",
                   actual=l1_only, detail="These claims are listed as not independently recomputed; see docs/NOT_INDEPENDENTLY_REPRODUCIBLE.md for why."))
    return out

# ---------------- 20. workflow-approval manifest (Stage 18) ----------------
STAGE18_BRANCH = "campaign-governed-rsi-stage18-independent-reproducibility-2026-12-22"
MANIFEST_REL = "independent_audit/registry/workflow_approvals.json"


def _manifest_history(s, head, path):
    """Distinct earlier versions of path along first parents of head, oldest first (kit's own commit walk)."""
    seen, out, c = set(), [], head
    while c:
        r = s.resolve(c, path)
        if r is not None and r[1] not in seen:
            seen.add(r[1]); out.append(s.raw(r[1])[1].decode("utf-8"))
        ps = s.commit(c)["parents"]
        c = ps[0] if ps else None
    return list(reversed(out))


def c20_workflow_approvals(ctx):
    import os
    import ia_workflow as W
    out = []
    s = ctx.store("stage17")
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "registry", "workflow_approvals.json")
    local = open(here, encoding="utf-8").read() if os.path.isfile(here) else ""
    t = ctx.read("stage17", "experiments/stage_17/verify17.py").decode()
    anchor = next((l.split('"')[3] for l in t.splitlines() if l.startswith("PINNED_EXTRA")), None)
    main = s.local_ref("refs/remotes/origin/main") or s.local_ref("main")
    branch = s.local_ref("refs/remotes/origin/" + STAGE18_BRANCH) or s.local_ref(STAGE18_BRANCH)
    if branch is None:
        out.append(res("C20", 20, "Workflow-approval manifest: published copy available in the evidence clone", UNAV, "integrity",
                       detail=f"branch {STAGE18_BRANCH} not in the evidence clone; staleness and append-only history cannot be checked"))
        hist = []
    else:
        hist_all = _manifest_history(s, branch, MANIFEST_REL)
        published = hist_all[-1] if hist_all else ""
        out.append(res("C20", 20, "Workflow-approval manifest used by this kit equals the published copy (not stale, not substituted)", OK if local and local == published else FAIL,
                       "integrity", refs=[f"{STAGE18_BRANCH}:{MANIFEST_REL}"], actual={"local_sha256": hashlib.sha256(local.encode()).hexdigest(), "published_sha256": hashlib.sha256(published.encode()).hexdigest()}))
        hist = hist_all[:-1]
    ok, probs, active = W.validate(s, main, local, hist, anchor)
    out.append(res("C20", 20, "Workflow files on main are exactly those approved by the validated manifest (chain, genesis anchor, approval commits, append-only history)",
                   OK if ok else FAIL, "integrity", expected={"genesis_anchor": anchor}, actual={"main": main, "active": active, "problems": probs}))
    return out


# ---------------- 22. kit self-check against the published kit (Stage 18) ----------------
SKIP_DIRS = {"__pycache__", "audit_output", "evidence"}


def c22_kit_self_check(ctx):
    """Compare every file of the running kit with the published kit at the Stage 18 branch head in the evidence clone."""
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    s = ctx.store("stage17")
    head = s.local_ref("refs/remotes/origin/" + STAGE18_BRANCH) or s.local_ref(STAGE18_BRANCH)
    if head is None:
        return [res("C22", 22, "Kit self-check: running kit equals the published kit", UNAV, "integrity",
                    detail=f"published kit (branch {STAGE18_BRANCH}) not in the evidence clone; cannot tell whether this copy was modified")]
    local = {}
    for dp, dns, fns in os.walk(here):
        dns[:] = [d for d in dns if d not in SKIP_DIRS]
        for f in fns:
            if not f.endswith(".pyc"):
                p = os.path.join(dp, f); local[os.path.relpath(p, here).replace(os.sep, "/")] = open(p, "rb").read()
    differ, missing_pub = [], []
    for rel, data in sorted(local.items()):
        r = s.resolve(head, "independent_audit/" + rel)
        if r is None:
            missing_pub.append(rel)
        elif s.raw(r[1])[1] != data:
            differ.append(rel)
    ok = not differ and not missing_pub
    return [res("C22", 22, "Kit self-check: every file of the running kit is byte-identical to the published kit at the Stage 18 branch head",
                OK if ok else FLAG, "integrity", refs=[f"{STAGE18_BRANCH}@{head[:12]}:independent_audit/"],
                actual={"files_compared": len(local), "differ_from_published": differ[:20], "not_in_published_kit": missing_pub[:20]},
                detail=None if ok else "This run used a kit that differs from the published one (modified locally or an older/newer copy). Its results are those of the modified kit.")]
