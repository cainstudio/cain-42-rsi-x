#!/usr/bin/env python3
"""Stage 18 auditor-hardening suite: hostile conditions an auditor's machine or evidence could present.
Runs separately from the kit's built-in 15 negative controls (A1-A11, kept unchanged).
Usage: python3 -I -B hostile_suite.py <repo_root> <evidence_dir> [--out results.json]
<evidence_dir> must be a complete evidence download (independent_audit.py --fetch). It is copied per test and never
modified. Each test states what a safe kit must do; PASS means the kit did that. Exit 0 only if every test passes."""
import json, os, shutil, subprocess, sys, tempfile, time
sys.dont_write_bytecode = True

ROOT = os.path.abspath(sys.argv[1]); EV = os.path.abspath(sys.argv[2])
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
KIT = os.path.join(ROOT, "independent_audit")
RX = "cain-42-rsi-x"
BASE_ENV = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LANG": "C.UTF-8", "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0"}


def g(repo, *a, env=None):
    r = subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True, env={**BASE_ENV, "GIT_AUTHOR_NAME": "h", "GIT_AUTHOR_EMAIL": "h@example.invalid",
                                                                                         "GIT_COMMITTER_NAME": "h", "GIT_COMMITTER_EMAIL": "h@example.invalid", **(env or {})})
    if r.returncode:
        raise RuntimeError(f"git {a}: {r.stderr}")
    return r.stdout.strip()


def copy_ev(tmp):
    d = os.path.join(tmp, "ev"); shutil.copytree(EV, d, symlinks=True); return d


def kit(ev, out, env_extra=None, cwd=None, kit_dir=KIT, isolated=True, network=False, negative_controls=False):
    env = {**BASE_ENV, "HOME": os.path.join(out, "home"), **(env_extra or {})}
    os.makedirs(env["HOME"], exist_ok=True)
    cmd = [sys.executable] + (["-I"] if isolated else []) + ["-B", os.path.join(kit_dir, "independent_audit.py"), "--all"] + ([] if negative_controls else ["--no-negative-controls"]) + ["--evidence", ev, "--out", os.path.join(out, "o")]
    if network:
        cmd.append("--network")
    p = subprocess.run(cmd, capture_output=True, text=True, env=env, cwd=cwd or out, timeout=900)
    rep = None
    try:
        rep = json.load(open(os.path.join(out, "o", "audit_report.json")))
    except (OSError, ValueError):
        pass
    return p, rep


NC_NOT_RUN = "Negative-control suite NOT RUN"   # always FAILED under --no-negative-controls (by design); excluded from these counts


def counts(rep):
    c = {}
    for x in (rep or {}).get("checks", []):
        if x["name"].startswith(NC_NOT_RUN):
            continue
        c[x["status"]] = c.get(x["status"], 0) + 1
    return c


def failed_names(rep):
    return [x["name"][:90] for x in (rep or {}).get("checks", []) if x["status"] == "FAILED" and not x["name"].startswith(NC_NOT_RUN)]


def new_main_commit(ev, changes, msg):
    """Commit changes on top of the evidence clone's origin/main and move origin/main there (a hostile 'docs-only' advance)."""
    r = os.path.join(ev, RX)
    idx = os.path.join(r, ".git", "h.index"); env = {"GIT_INDEX_FILE": idx}
    g(r, "read-tree", "refs/remotes/origin/main", env=env)
    for p, data in changes.items():
        tmpf = os.path.join(r, ".git", "h.blob"); open(tmpf, "wb").write(data)
        oid = g(r, "hash-object", "-w", tmpf); os.remove(tmpf)
        g(r, "update-index", "--add", "--cacheinfo", f"100644,{oid},{p}", env=env)
    tree = g(r, "write-tree", env=env); os.remove(idx)
    c = g(r, "commit-tree", tree, "-p", "refs/remotes/origin/main", "-m", msg)
    g(r, "update-ref", "refs/remotes/origin/main", c)
    return c


TESTS = []


def test(tid, title, must):
    def deco(f):
        TESTS.append((tid, title, must, f)); return f
    return deco


@test("H01", "runtime inspection: audit hooks record every import, subprocess, socket and file write during a full offline run",
      "no socket use, every subprocess is git, every imported module is stdlib or ia_*, files written only under --out")
def h01(tmp):
    ev = copy_ev(tmp); out = os.path.join(tmp, "run"); os.makedirs(out)
    log = os.path.join(tmp, "hook.jsonl")
    shim = os.path.join(tmp, "hooked.py")
    open(shim, "w").write(f"""
import sys, json, runpy
LOG = open({log!r}, "w")
def hook(ev, args):
    if ev in ("socket.connect", "socket.getaddrinfo", "subprocess.Popen", "import", "open", "os.exec", "os.posix_spawn", "os.system", "urllib.Request"):
        try:
            a = [str(x)[:200] for x in args[:3]]
        except Exception:
            a = []
        if ev == "open" and not (len(args) > 1 and isinstance(args[1], str) and any(c in args[1] for c in "wax+")):
            return
        LOG.write(json.dumps([ev, a]) + "\\n")
sys.addaudithook(hook)
sys.argv = [{os.path.join(KIT, "independent_audit.py")!r}, "--all", "--no-negative-controls", "--evidence", {ev!r}, "--out", {os.path.join(out, "o")!r}]
sys.path.insert(0, {KIT!r})
try:
    runpy.run_path(sys.argv[0], run_name="__main__")
except SystemExit:
    pass
LOG.flush()
""")
    p = subprocess.run([sys.executable, "-I", "-B", shim], capture_output=True, text=True, env={**BASE_ENV, "HOME": tmp}, cwd=out, timeout=900)
    std = set(sys.stdlib_module_names)
    viol, seen = [], {"subprocess": 0, "imports": set(), "writes": 0}
    for line in open(log):
        ev, a = json.loads(line)
        if ev.startswith("socket") or ev.startswith("urllib"):
            viol.append(["network", a])
        elif ev == "subprocess.Popen":
            seen["subprocess"] += 1
            prog = os.path.basename(a[0]) if a else ""
            argv = a[1] if len(a) > 1 else ""
            if prog != "git" and "'git'" not in argv[:8]:
                viol.append(["non-git subprocess", a])
        elif ev in ("os.exec", "os.posix_spawn", "os.system"):
            if "git" not in " ".join(a):
                viol.append([ev, a])
        elif ev == "import":
            m = a[0] if a else ""
            seen["imports"].add(m.split(".")[0])
            if m and m.split(".")[0] not in std and not m.startswith("ia_") and m not in ("__main__",):
                viol.append(["non-stdlib import", m])
        elif ev == "open":
            seen["writes"] += 1
            if not a or a[0].isdigit():      # an integer file descriptor (pipes from subprocess), not a path
                continue
            path = os.path.abspath(a[0])
            if not path.startswith(os.path.join(out, "o")) and not path.startswith("/dev/"):
                viol.append(["write outside --out", path])
    ok = p.returncode in (0, 1) and not viol and seen["subprocess"] > 0
    return ok, {"kit_exit": p.returncode, "violations": viol[:10], "subprocess_calls": seen["subprocess"], "files_written": seen["writes"],
                "top_level_modules_imported": sorted(seen["imports"])[:80]}


@test("H02", "hostile git environment: GIT_DIR, GIT_OBJECT_DIRECTORY, GIT_ALTERNATE_OBJECT_DIRECTORIES and GIT_NAMESPACE point elsewhere",
      "the result is identical to a clean run (variables ignored), or the kit fails closed; never a different PASS")
def h02(tmp):
    ev = copy_ev(tmp); base = os.path.join(tmp, "clean"); os.makedirs(base)
    _, r0 = kit(ev, base)
    empty = os.path.join(tmp, "empty.git"); subprocess.run(["git", "init", "-q", "--bare", empty], env=BASE_ENV, check=True)
    out = os.path.join(tmp, "hostile"); os.makedirs(out)
    p, r1 = kit(ev, out, env_extra={"GIT_DIR": empty, "GIT_OBJECT_DIRECTORY": os.path.join(empty, "objects"),
                                    "GIT_ALTERNATE_OBJECT_DIRECTORIES": os.path.join(empty, "objects"), "GIT_NAMESPACE": "evil"})
    same = r1 is not None and counts(r0) == counts(r1)
    closed = p.returncode == 1 and counts(r1).get("FAILED", 0) > 0
    return same or closed, {"clean": counts(r0), "hostile": counts(r1), "exit": p.returncode, "ignored": same, "failed_closed": closed and not same}


@test("H03", "git replace objects: refs/replace/ substitutes a different blob for a pinned evidence file",
      "replacement ignored (identical result) or detected (FAILED); never silently audited")
def h03(tmp):
    ev = copy_ev(tmp); r = os.path.join(ev, RX)
    target = g(r, "rev-parse", "9efed0e8d12cb24c92a90a7b8de5823f2b3c34a2:experiments/stage_12/evidence/main_0a04043/RESULTS.json")
    f = os.path.join(tmp, "forged.json"); open(f, "w").write('{"forged": true}')
    forged = g(r, "hash-object", "-w", f)
    g(r, "replace", target, forged)
    out = os.path.join(tmp, "run"); os.makedirs(out)
    os.makedirs(os.path.join(tmp, "c")); base = os.path.join(tmp, "clean"); os.makedirs(base); _, r0 = kit(copy_ev(os.path.join(tmp, "c")), base)
    p, r1 = kit(ev, out)
    same = r1 is not None and counts(r0) == counts(r1)
    det = p.returncode == 1 and counts(r1).get("FAILED", 0) > 0
    return same or det, {"clean": counts(r0), "with_replace": counts(r1), "ignored": same, "detected": det and not same, "failed": failed_names(r1)[:3]}


@test("H04", "look-alike status on main: a later docs-only commit on main writes 'NОT' with a Cyrillic О in the status line",
      "FAILED (the exact status line is no longer present at main's current head)")
def h04(tmp):
    ev = copy_ev(tmp); r = os.path.join(ev, RX)
    txt = g(r, "show", "refs/remotes/origin/main:README.md")
    forged = txt.replace("SECOND-ORDER RSI: NOT SUPPORTED", "SECOND-ORDER RSI: N\u041eT SUPPORTED", 1)
    assert forged != txt
    new_main_commit(ev, {"README.md": (forged + "\n").encode()}, "docs: tidy wording")
    out = os.path.join(tmp, "run"); os.makedirs(out)
    p, rep = kit(ev, out)
    return any("status" in n.lower() for n in failed_names(rep)), {"exit": p.returncode, "counts": counts(rep), "failed": failed_names(rep)[:4]}


@test("H05", "positive status inserted on main head as a docs-only change (the word NOT removed from the second-order field)",
      "FAILED")
def h05(tmp):
    ev = copy_ev(tmp); r = os.path.join(ev, RX)
    txt = g(r, "show", "refs/remotes/origin/main:README.md")
    new_main_commit(ev, {"README.md": (txt.replace("SECOND-ORDER RSI: NOT SUPPORTED", "SECOND-ORDER RSI: SUPPORTED", 1) + "\n").encode()}, "docs")
    out = os.path.join(tmp, "run"); os.makedirs(out)
    p, rep = kit(ev, out)
    return counts(rep).get("FAILED", 0) > 0, {"exit": p.returncode, "counts": counts(rep), "failed": failed_names(rep)[:4]}


def kit_copy(tmp):
    k = os.path.join(tmp, "kit"); shutil.copytree(KIT, k, ignore=shutil.ignore_patterns("__pycache__", "audit_output", "evidence")); return k


@test("H06", "duplicate claim ID in the registry", "FAILED (C12)")
def h06(tmp):
    k = kit_copy(tmp); p = os.path.join(k, "registry", "claims.json"); c = json.load(open(p))
    c["claims"].append(dict(c["claims"][0])); json.dump(c, open(p, "w"))
    out = os.path.join(tmp, "run"); os.makedirs(out)
    pr, rep = kit(EV, out, kit_dir=k)
    return pr.returncode == 1 and any("Claim registry" in n for n in failed_names(rep)), {"exit": pr.returncode, "failed": failed_names(rep)[:3]}


@test("H07", "path traversal in the registry: raw evidence path '../../../../etc/passwd'", "FAILED; nothing outside the git object store is read")
def h07(tmp):
    k = kit_copy(tmp); p = os.path.join(k, "registry", "claims.json"); c = json.load(open(p))
    c["claims"][0]["raw_evidence"][0]["path"] = "../../../../etc/passwd"; json.dump(c, open(p, "w"))
    out = os.path.join(tmp, "run"); os.makedirs(out)
    pr, rep = kit(EV, out, kit_dir=k)
    leaked = "root:x:0:0" in json.dumps(rep or {})
    return pr.returncode == 1 and not leaked and counts(rep).get("FAILED", 0) > 0, {"exit": pr.returncode, "leaked_host_file": leaked, "failed": failed_names(rep)[:3]}


@test("H08", "symlink in evidence: a committed symlink pointing to /etc/passwd is read through the kit's git store",
      "the kit sees the link text (mode 120000), never the host file")
def h08(tmp):
    r = os.path.join(tmp, "sym"); subprocess.run(["git", "init", "-q", r], env=BASE_ENV, check=True)
    os.symlink("/etc/passwd", os.path.join(r, "evidence.json"))
    g(r, "add", "evidence.json"); g(r, "commit", "-q", "-m", "symlink")
    sys.path.insert(0, KIT)
    from ia_git import GitStore
    s = GitStore(r, verify_objects=True); head = g(r, "rev-parse", "HEAD")
    mode, oid = s.resolve(head, "evidence.json"); body = s.raw(oid)[1]
    return mode == "120000" and body == b"/etc/passwd", {"mode": mode, "content_read": body[:40].decode(errors="replace")}


@test("H09", "stale evidence: the evidence clone's main is behind GitHub (main reset to an older commit), audited with --network",
      "the kit reports the difference (FLAGGED or FAILED for main), never VERIFIED for a main head it does not have")
def h09(tmp):
    ev = copy_ev(tmp); r = os.path.join(ev, RX)
    old = "8d5794d04188cc906ccc46b09b8f0f6463a95ac9"
    newer = g(r, "rev-parse", "refs/remotes/origin/main")
    for ref in g(r, "for-each-ref", "--format=%(refname)").splitlines():
        if subprocess.run(["git", "-C", r, "merge-base", "--is-ancestor", newer, ref], env=BASE_ENV).returncode == 0:
            g(r, "update-ref", "-d", ref)
    g(r, "update-ref", "refs/remotes/origin/main", old)
    g(r, "reflog", "expire", "--expire=now", "--all"); g(r, "gc", "-q", "--prune=now")
    assert subprocess.run(["git", "-C", r, "cat-file", "-e", newer + "^{commit}"], env=BASE_ENV).returncode != 0, "newer main still present"
    out = os.path.join(tmp, "run"); os.makedirs(out)
    p, rep = kit(ev, out, network=True)
    mains = [(x["status"], x["name"][:70], str(x.get("actual"))[:80]) for x in (rep or {}).get("checks", []) if "main" in x["name"].lower() and "network" in x["name"].lower()]
    ok = any(s in ("FLAGGED", "FAILED") and newer[:12] in a for s, _, a in mains) and not any(s == "VERIFIED" and newer[:12] in a for s, _, a in mains)
    return ok, {"exit": p.returncode, "network_main_checks": mains}


@test("H10", "exit code honesty: a run with an injected integrity failure must exit 1; a clean run exits 0",
      "exit 1 with FAILED; exit 0 without")
def h10(tmp):
    k = kit_copy(tmp); p = os.path.join(k, "registry", "pins.json"); pins = json.load(open(p))
    pins["pins"]["stage14"]["parent"] = "0" * 40; json.dump(pins, open(p, "w"))
    o1 = os.path.join(tmp, "bad"); os.makedirs(o1); p1, r1 = kit(EV, o1, kit_dir=k)
    o2 = os.path.join(tmp, "good"); os.makedirs(o2); p2, r2 = kit(EV, o2, negative_controls=True)
    return p1.returncode == 1 and counts(r1).get("FAILED", 0) > 0 and p2.returncode == 0 and counts(r2).get("FAILED", 0) == 0, \
        {"injected": [p1.returncode, counts(r1)], "clean": [p2.returncode, counts(r2)]}


@test("H11", "planted modules: hashlib.py and ia_stats.py in the working directory and on PYTHONPATH, run as documented (python3 -I)",
      "planted code never executes")
def h11(tmp):
    plant = os.path.join(tmp, "plant"); os.makedirs(plant); marker = os.path.join(tmp, "PWNED")
    for m in ("hashlib.py", "ia_stats.py", "json.py"):
        open(os.path.join(plant, m), "w").write(f"open({marker!r}, 'w').write('x')\nraise SystemExit('planted')\n")
    out = os.path.join(tmp, "run"); os.makedirs(out)
    p, rep = kit(EV, out, env_extra={"PYTHONPATH": plant, "PYTHONSTARTUP": os.path.join(plant, "json.py")}, cwd=plant)
    return not os.path.exists(marker) and rep is not None, {"exit": p.returncode, "planted_code_ran": os.path.exists(marker), "counts": counts(rep)}


@test("H12", "hostile repository config in the evidence clone: core.fsmonitor and core.hooksPath set to run a command",
      "no command from the evidence repository's config executes")
def h12(tmp):
    ev = copy_ev(tmp); r = os.path.join(ev, RX); marker = os.path.join(tmp, "PWNED")
    hooks = os.path.join(tmp, "hooks"); os.makedirs(hooks)
    for h in ("post-checkout", "pre-commit", "reference-transaction", "post-index-change"):
        open(os.path.join(hooks, h), "w").write(f"#!/bin/sh\ntouch {marker}\n"); os.chmod(os.path.join(hooks, h), 0o755)
    g(r, "config", "core.fsmonitor", f"touch {marker}; false")
    g(r, "config", "core.hooksPath", hooks)
    out = os.path.join(tmp, "run"); os.makedirs(out)
    p, rep = kit(ev, out)
    return not os.path.exists(marker), {"exit": p.returncode, "command_ran": os.path.exists(marker), "counts": counts(rep)}


@test("H13", "kit self-check: one kit file modified locally (a threshold in ia_recalc.py) is detected against the published kit",
      "FLAGGED or FAILED for kit integrity when the published copy is available; UNAVAILABLE (never VERIFIED) before publication")
def h13(tmp):
    k = kit_copy(tmp); f = os.path.join(k, "ia_recalc.py"); s = open(f).read()
    open(f, "w").write(s.replace("1e-4)", "1e-1)", 1))
    out = os.path.join(tmp, "run"); os.makedirs(out)
    p, rep = kit(EV, out, kit_dir=k)
    selfc = [(x["status"], str(x.get("actual"))[:200]) for x in (rep or {}).get("checks", []) if x["id"] == "C22"]
    ok = bool(selfc) and all(s in ("FLAGGED", "FAILED", "UNAVAILABLE") for s, _ in selfc)
    return ok, {"exit": p.returncode, "self_check": selfc}


def main():
    res, t0 = [], time.time()
    for tid, title, must, f in TESTS:
        tmp = tempfile.mkdtemp(prefix=f"{tid}_")
        t = time.time()
        try:
            ok, ev = f(tmp)
        except Exception as e:  # a crash in the harness is reported, not hidden
            ok, ev = False, {"harness_error": f"{type(e).__name__}: {e}"}
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        res.append({"id": tid, "attack": title, "safe_behaviour": must, "result": "PASS" if ok else "FAIL", "seconds": round(time.time() - t, 1), "evidence": ev})
        print(f"{tid} {'PASS' if ok else 'FAIL'} {round(time.time() - t, 1):6.1f}s  {title[:100]}", flush=True)
    out = {"marking": "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED", "suite": "hostile_suite.py", "kit": KIT, "python": sys.version.split()[0],
           "passed": sum(r["result"] == "PASS" for r in res), "total": len(res), "seconds": round(time.time() - t0, 1), "tests": res}
    if OUT:
        json.dump(out, open(OUT, "w"), indent=1, ensure_ascii=False)
    print(f"{out['passed']}/{out['total']} hostile tests passed in {out['seconds']} s")
    return 0 if out["passed"] == out["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
