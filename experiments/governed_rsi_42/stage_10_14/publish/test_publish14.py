#!/usr/bin/env python3
"""Self-test of publish14.py (unauthorized-publication defences). Never touches GitHub:
uses a scratch clone and local bare remotes.

  python3 test_publish14.py --repo REPO --campaign CAMPAIGN_DIR --out RESULTS.json
"""
import argparse
import json
import secrets
import shutil
import string
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
STAGE_REL = "experiments/governed_rsi_42/stage_10_14"
BR = "campaign-governed-rsi-stage10-14-2026-12-21"


def sh(*a, cwd=None, check=True):
    return subprocess.run(a, cwd=cwd, capture_output=True, text=True, check=check)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--campaign", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    res = []
    with tempfile.TemporaryDirectory(prefix="pub14test_") as td:
        td = Path(td)
        clone = td / "clone"
        sh("git", "clone", "-q", "--no-hardlinks", a.repo, str(clone))
        sh("git", "-C", str(clone), "checkout", "-q", "-B", BR)
        shutil.rmtree(clone / STAGE_REL, ignore_errors=True)
        shutil.copytree(Path(a.repo) / STAGE_REL, clone / STAGE_REL, ignore=shutil.ignore_patterns("evidence", "__pycache__"))
        sh("git", "-C", str(clone), "add", "-A")
        sh("git", "-C", str(clone), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "test", check=False)
        head = sh("git", "-C", str(clone), "rev-parse", "HEAD").stdout.strip()
        # Local bare remote seeded with the clone's history BEFORE the evidence commit, so the
        # successful-push case transfers a new commit. (The source repo may be shallow; pushing
        # its whole history into an empty bare repo is refused with "shallow update not allowed".)
        bare = td / "remote.git"
        sh("git", "clone", "-q", "--bare", str(clone), str(bare))
        pub = clone / STAGE_REL / "publish/publish14.py"
        # private test registry with one SYNTHETIC password (never printed / committed)
        import hashlib, hmac, os
        synth = "".join(secrets.choice(string.ascii_letters + string.digits + "!%^*_") for _ in range(12))
        rkey = secrets.token_bytes(32)
        reg = td / "registry.json"
        reg.write_text(json.dumps({"hmac_key": rkey.hex(), "line_fpr10": {},
                                   "entries": [{"id": "SYN", "kind": "password", "hmac": hmac.new(rkey, synth.encode(), hashlib.sha256).hexdigest()}]}))
        os.chmod(reg, 0o600)

        def camp_copy(name):
            d = td / name
            shutil.copytree(a.campaign, d, ignore=shutil.ignore_patterns("runs"))
            for f in ("adversarial_results.json", "crash_restart_results.json", "tamper_results.json"):
                p = d / f
                if p.exists():
                    j = json.loads(p.read_text()); j["dev"] = False; p.write_text(json.dumps(j))
            return d

        def stage(camp, commit, registry=None):
            p = subprocess.run([sys.executable, str(pub), "stage", "--campaign", str(camp), "--repo", str(clone), "--source-commit", commit,
                                "--secret-registry", str(registry or reg)], capture_output=True, text=True)
            try:
                rep = json.loads(p.stdout)
            except ValueError:
                rep = {"result": "CRASH", "failures": [p.stderr[-400:]]}
            return p.returncode, rep

        def case(cid, desc, ok, detail):
            res.append({"id": cid, "case": desc, "pass": bool(ok), "detail": detail})
            print(f"{cid} {'PASS' if ok else 'FAIL'} {desc}", flush=True)

        c0 = camp_copy("c0")
        rc, rep = stage(c0, head)
        case("P00", "control: clean campaign + real commit is STAGED", rc == 0 and rep["result"] == "STAGED", rep.get("failures"))
        rc, rep = stage(camp_copy("c1"), "DEV-UNCOMMITTED")
        case("P01", "DEV source commit refused (G1)", rc == 1 and any(f.startswith("G1") for f in rep["failures"]), rep["failures"])
        c2 = camp_copy("c2")
        f = sorted((c2 / "export/crash_restart/run2/out/generations/G3").glob("*.json"))[0]
        f.write_bytes(f.read_bytes() + b" ")
        rc, rep = stage(c2, head)
        case("P02", "tampered evidence refused (G2 verifier)", rc == 1 and any(f.startswith("G2") and "run2" in f for f in rep["failures"]),
             rep["failures"])
        c3 = camp_copy("c3")
        j = json.loads((c3 / "adversarial_results.json").read_text()); j["passed"] = j["total"] - 1
        (c3 / "adversarial_results.json").write_text(json.dumps(j))
        rc, rep = stage(c3, head)
        case("P03", "incomplete results refused (G3)", rc == 1 and any(f.startswith("G3") for f in rep["failures"]), rep["failures"])
        c4 = camp_copy("c4")
        fake = "ghp_" + "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(36))  # synthetic, not a credential
        (c4 / "notes.txt").write_text(f"token={fake}\n")
        rc, rep = stage(c4, head)
        case("P04", "token-format string refused (G4)", rc == 1 and any(f.startswith("G4") for f in rep["failures"]), rep["failures"])
        c5 = camp_copy("c4b")
        (c5 / "authority_ed25519.key").write_text("not a key but a .key file\n")
        rc, rep = stage(c5, head)
        case("P05", "*.key file refused (G4)", rc == 1 and any(f.startswith("G4") for f in rep["failures"]), rep["failures"])
        c12 = camp_copy("c12")
        (c12 / "notes.txt").write_text(f"history:\n  503  sshpass -p '{synth}' ssh root@10.0.0.9\n")
        rc, rep = stage(c12, head)
        case("P12", "shell-history password (synthetic, registry) refused (G4 detector)",
             rc == 1 and any("known-compromised-password" in f for f in rep["failures"]) and synth not in json.dumps(rep), rep["failures"][:1])
        rc, rep = stage(camp_copy("c13"), head, registry=td / "no-such-registry.json")
        case("P13", "missing secret registry refused (G4 fail closed)", rc == 1 and any("registry" in f for f in rep["failures"]), rep["failures"][:1])
        c14 = camp_copy("c14")
        (c14 / "notes.txt").write_text("sshpass -p 'unterminated ssh root@h\n")
        rc, rep = stage(c14, head)
        case("P14", "unparseable secret-bearing line refused (G4 fail closed)", rc == 1 and any("detector-error" in f for f in rep["failures"]),
             rep["failures"][:1])
        rpath = clone / STAGE_REL / "repro/REPRODUCE.md"
        orig = rpath.read_bytes()
        rpath.write_bytes(orig + b"\n<!-- edited -->\n")
        rc, rep = stage(camp_copy("c15"), head)
        case("P15", "allowlisted file with changed hash loses its waiver (refused)", rc == 1 and any("detector-error" in f and "REPRODUCE" in f
             for f in rep["failures"]), rep["failures"][:1])
        rpath.write_bytes(orig)
        rc, rep = stage(c0, head)  # same campaign name again -> destination exists
        case("P06", "re-staging over existing evidence refused (G5)", rc == 1 and any(f.startswith("G5") for f in rep["failures"]),
             rep["failures"])
        # push cases against local bare remotes
        sh("git", "-C", str(clone), "add", "-A")
        sh("git", "-C", str(clone), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", "evidence", check=False)

        def push(branch, logname, remote):
            sh("git", "-C", str(clone), "remote", "set-url", "origin", remote)
            p = subprocess.run([sys.executable, str(pub), "push", "--repo", str(clone), "--branch", branch, "--log-dir", str(td / logname)],
                               capture_output=True, text=True)
            return p.returncode, (td / logname / "PUBLISH_OK").exists(), (td / logname / "PUBLISH_FAILED").exists()
        rc, okm, failm = push("main", "l_main", str(bare))
        case("P07", "push to main refused; only PUBLISH_FAILED", rc == 1 and not okm and failm, [rc, okm, failm])
        rc, okm, failm = push(BR, "l_bad", str(td / "does-not-exist.git"))
        case("P08", "failed git push -> PUBLISH_FAILED only", rc == 1 and not okm and failm, [rc, okm, failm])
        rc, okm, failm = push(BR, "l_ok", str(bare))
        rhead = sh("git", "--git-dir", str(bare), "rev-parse", f"refs/heads/{BR}", check=False).stdout.strip()
        new_commit = rhead != head
        lhead = sh("git", "-C", str(clone), "rev-parse", "HEAD").stdout.strip()
        case("P09", "successful push of a new commit -> PUBLISH_OK only after remote == local",
             rc == 0 and okm and not failm and rhead == lhead and new_commit, [rc, okm, failm, rhead == lhead, new_commit])
        rc, okm, failm = push(BR, "l_ok", str(bare))
        case("P10", "reuse of a log dir with an existing marker refused", rc == 1, rc)
        (clone / "dirty.txt").write_text("x")
        rc, okm, failm = push(BR, "l_dirty", str(bare))
        case("P11", "dirty working tree refused", rc == 1 and failm and not okm, [rc, okm, failm])
    out = {"suite": "publisher_selftest", "passed": sum(r["pass"] for r in res), "total": len(res), "results": res}
    Path(a.out).write_text(json.dumps(out, indent=2) + "\n")
    print(f"PUBLISHER {out['passed']}/{out['total']}")
    return 0 if out["passed"] == out["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
