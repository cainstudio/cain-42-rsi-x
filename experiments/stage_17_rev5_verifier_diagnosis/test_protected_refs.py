#!/usr/bin/env python3
"""Scenario tests: the original rev5 assertion vs the corrected protected-refs check, on synthetic git repositories.
Each scenario builds a fresh repo in a temp dir (no network), simulates remote heads, and records both outcomes.
Usage: python3 -I -B test_protected_refs.py  -> JSON on stdout; exit 0 iff every scenario gives the expected outcome."""
import json, os, subprocess, sys, tempfile, shutil
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import protected_refs_check as P  # noqa: E402

ENV = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
       "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid", "GIT_AUTHOR_DATE": "2026-12-22T00:00:00Z", "GIT_COMMITTER_DATE": "2026-12-22T00:00:00Z"}


def g(repo, *a):
    r = subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, env=ENV)
    if r.returncode: raise RuntimeError(r.stderr)
    return r.stdout.strip()


def write(repo, path, text):
    p = os.path.join(repo, path); os.makedirs(os.path.dirname(p) or repo, exist_ok=True); open(p, "w").write(text)


def commit(repo, msg):
    g(repo, "add", "-A"); g(repo, "commit", "-q", "-m", msg); return g(repo, "rev-parse", "HEAD")


def base_repo(d):
    g(d, "init", "-q", "-b", "main")
    write(d, "README.md", f"# CAIN-42\n\n{P.STATUS}\n"); write(d, "investors/README.md", f"# Investors\n\n{P.STATUS}\n")
    write(d, "EVIDENCE_INDEX.md", "index\n"); write(d, "experiments/stage_14/data.jsonl", '{"x": 1}\n'); write(d, "verification/SHA256SUMS.txt", "x\n")
    base = commit(d, "base")
    prot = {}
    for i, b in enumerate(["rev5", "rev4", "rev3", "stage14"]):
        g(d, "checkout", "-q", "-b", b, base); write(d, f"experiments/{b}.md", b); prot[b] = commit(d, b)
    g(d, "checkout", "-q", "main")
    return base, prot


def scenarios():
    S = []

    def sc(name, expect_original, expect_corrected, expect_class, mutate):
        S.append((name, expect_original, expect_corrected, expect_class, mutate))
    sc("S1 nothing changed", True, "PASS", ["MAIN_UNCHANGED"], lambda d, base, prot: {})
    def docs(d, base, prot):
        write(d, "README.md", f"# CAIN-42\n\nStage 16 status added.\n\n{P.STATUS}\n"); write(d, "investors/KEY_FINDINGS.md", "new\n"); commit(d, "docs"); return {}
    sc("S2 legitimate docs-only update on main (the real 8e4c908/b662298/8d5794d case)", False, "PASS", ["MAIN_DOCS_ONLY_UPDATE"], docs)
    def evid(d, base, prot):
        write(d, "experiments/stage_14/data.jsonl", '{"x": 2}\n'); commit(d, "tamper evidence"); return {}
    sc("S3 evidence file changed on main", False, "FAIL", ["UNEXPECTED_MAIN_CHANGE"], evid)
    def newexp(d, base, prot):
        write(d, "results/new_claim.json", "{}"); commit(d, "add"); return {}
    sc("S4 new non-documentation file added on main", False, "FAIL", ["UNEXPECTED_MAIN_CHANGE"], newexp)
    def rewrite(d, base, prot):
        g(d, "checkout", "-q", "--orphan", "rewritten"); commit(d, "same tree, new root"); return {"main": g(d, "rev-parse", "HEAD")}
    sc("S5 main history rewritten (same content, base no longer an ancestor)", False, "FAIL", ["HISTORY_REWRITTEN"], rewrite)
    def moved(d, base, prot):
        g(d, "checkout", "-q", "rev4"); write(d, "experiments/rev4.md", "edited"); h = commit(d, "edit rev4"); g(d, "checkout", "-q", "main"); return {"rev4": h}
    sc("S6 protected review branch (rev4) moved", False, "FAIL", ["PROTECTED_BRANCH_CHANGED"], moved)
    def status(d, base, prot):
        write(d, "README.md", "# CAIN-42\n\n" + P.STATUS.replace("SECOND-ORDER RSI: NOT SUPPORTED", "SECOND-ORDER RSI: SUPPORTED") + "\n"); commit(d, "upgrade"); return {}
    sc("S7 docs-only change that upgrades the public status", False, "FAIL", ["STATUS_CHANGED"], status)
    def delreadme(d, base, prot):
        os.remove(os.path.join(d, "investors/README.md")); commit(d, "remove"); return {}
    sc("S8 allow-listed status file deleted", False, "FAIL", ["STATUS_CHANGED"], delreadme)
    def rev5moved(d, base, prot):
        return {"rev5": base}
    sc("S9 rev5 branch reset to another commit", False, "FAIL", ["PROTECTED_BRANCH_CHANGED"], rev5moved)
    def docs_and_evid(d, base, prot):
        write(d, "README.md", f"# CAIN-42\n\nnote\n\n{P.STATUS}\n"); write(d, "experiments/stage_14/data.jsonl", '{"x": 3}\n'); commit(d, "mixed"); return {}
    sc("S10 docs update that also edits evidence", False, "FAIL", ["UNEXPECTED_MAIN_CHANGE"], docs_and_evid)
    def wf_ok(d, base, prot):
        write(d, ".github/workflows/independent-audit.yml", WF); commit(d, "add audit workflow"); return {}
    sc("S11 audit workflow added to main with exactly its pinned content", False, "PASS", ["MAIN_DOCS_ONLY_UPDATE"], wf_ok)
    def wf_bad(d, base, prot):
        write(d, ".github/workflows/independent-audit.yml", WF + "      - run: echo extra-step\n"); commit(d, "tampered workflow"); return {}
    sc("S12 audit workflow on main with altered content", False, "FAIL", ["UNEXPECTED_MAIN_CHANGE"], wf_bad)
    def wf_other(d, base, prot):
        write(d, ".github/workflows/other.yml", WF); commit(d, "another workflow"); return {}
    sc("S13 a different workflow file added to main", False, "FAIL", ["UNEXPECTED_MAIN_CHANGE"], wf_other)
    return S


WF = "name: independent-audit\non: [push]\n"


def wf_blob():
    return subprocess.run(["git", "hash-object", "--stdin"], input=WF, capture_output=True, text=True, env=ENV).stdout.strip()


def main():
    out = []
    for name, eo, ec, ecls, mutate in scenarios():
        d = tempfile.mkdtemp()
        try:
            base, prot = base_repo(d)
            over = mutate(d, base, prot) or {}
            heads = {"main": over.get("main", g(d, "rev-parse", "main"))}
            names = dict(zip(["rev5", "rev4", "rev3", "stage14"], P.PROTECTED))
            protected = {names[k]: v for k, v in prot.items()}
            for k in ("rev5", "rev4", "rev3", "stage14"):
                heads[names[k]] = over.get(k, prot[k])
            r = P.evaluate(d, heads, main_base=base, protected=protected, pinned_extra={".github/workflows/independent-audit.yml": wf_blob()})
            orig = P.original_assertion(heads, main_base=base) and all(heads[n] == protected[n] for n in protected)
            ok = orig == eo and r["result"] == ec and set(ecls) <= set(r["classification"])
            out.append({"scenario": name, "original_rev5_remote_checks_pass": orig, "corrected_result": r["result"], "classification": r["classification"],
                        "expected": {"original": eo, "corrected": ec, "classification": ecls}, "as_expected": ok})
        finally:
            shutil.rmtree(d)
    res = {"marking": "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED", "scenarios": out, "passed": sum(x["as_expected"] for x in out), "total": len(out)}
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return 0 if res["passed"] == res["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
