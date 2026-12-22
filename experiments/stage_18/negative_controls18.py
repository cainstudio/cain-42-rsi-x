#!/usr/bin/env python3
"""Stage 18 negative controls for verify18.py: each control tampers a throwaway clone and verify18 must FAIL.
Usage: python3 -I -B experiments/stage_18/negative_controls18.py <repo_root> [--out file.json]"""
import json, os, shutil, subprocess, sys, tempfile
sys.dont_write_bytecode = True
ROOT = os.path.abspath(sys.argv[1]); OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else None
ENV = {**os.environ, "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_AUTHOR_NAME": "nc", "GIT_AUTHOR_EMAIL": "nc@example.invalid",
       "GIT_COMMITTER_NAME": "nc", "GIT_COMMITTER_EMAIL": "nc@example.invalid"}


def edit_json(path, fn):
    def f(r):
        p = os.path.join(r, path); d = json.load(open(p, encoding="utf-8")); fn(d); json.dump(d, open(p, "w"), indent=1, ensure_ascii=False)
    return f


def append(path, text):
    def f(r):
        open(os.path.join(r, path), "a", encoding="utf-8").write(text)
    return f


def embed_hash(r):
    wf = json.load(open(os.path.join(r, "independent_audit/registry/workflow_approvals.json")))
    append("experiments/stage_18/verify18.py", f'\nAPPROVED_BLOB = "{wf["approvals"][0]["git_blob"]}"\n')(r)


CONTROLS = [
    ("NC1", "a recorded replay row count changed (file content tampered, manifest not updated)", edit_json("experiments/stage_18/hda_reproduction/replay_run_A.json", lambda d: d.update(rows_identical=159)), False),
    ("NC2", "a positive second-order status written into a Stage 18 document", append("experiments/stage_18/STAGE18_REPORT.md", "\nSECOND-ORDER RSI: SUPPORTED\n"), True),
    ("NC3", "a claim promoted to L3 in the registry", edit_json("independent_audit/registry/claims.json", lambda d: d["claims"][0].update(level_v2="L3", verification_level_claimable_by_kit="L3")), True),
    ("NC4", "a reviewer candidate added without consent or authorization", edit_json("experiments/stage_18/review/CANDIDATE_REGISTER.json", lambda d: d["candidates"].append({"id": "X"})), True),
    ("NC5", "an approved workflow hash typed into verify18 (second source of truth)", embed_hash, True),
    ("NC6", "a historical audit run (run 5, a failure) edited", edit_json("independent_audit/audit_history/run5_FAIL_C00_caught_nonliteral_subprocess_in_new_fetch.json", lambda d: d.update(overall="PASS")), True),
]


def main():
    res = []
    for cid, desc, tamper, commit in CONTROLS:
        tmp = tempfile.mkdtemp(prefix=cid)
        try:
            r = os.path.join(tmp, "r")
            subprocess.run(["git", "clone", "-q", ROOT, r], check=True, env=ENV, capture_output=True)
            subprocess.run(["git", "-C", r, "fetch", "-q", ROOT, "+refs/remotes/origin/*:refs/remotes/origin/*"], check=True, env=ENV, capture_output=True)
            tamper(r)
            if commit:   # committed and manifest regenerated: the attacker covers tracks as far as possible
                subprocess.run(["git", "-C", r, "add", "-A"], check=True, env=ENV)
                files = subprocess.run(["git", "-C", r, "ls-files", "experiments/stage_18", "experiments/stage_18_history", "independent_audit"], capture_output=True, text=True, env=ENV).stdout.split()
                import hashlib
                lines = [f"{hashlib.sha256(open(os.path.join(r, f), 'rb').read()).hexdigest()}  {f}" for f in sorted(files) if f != "experiments/stage_18/STAGE18_SHA256SUMS.txt"]
                open(os.path.join(r, "experiments/stage_18/STAGE18_SHA256SUMS.txt"), "w").write("\n".join(lines) + "\n")
                subprocess.run(["git", "-C", r, "commit", "-qam", f"tamper {cid}"], check=True, env=ENV)
            p = subprocess.run([sys.executable, "-I", "-B", os.path.join(r, "experiments/stage_18/verify18.py"), r], capture_output=True, text=True)
            out = json.loads(p.stdout) if p.stdout.strip().startswith("{") else {}
            failed = [c["check"] for c in out.get("checks", []) if not c["pass"]]
            res.append({"id": cid, "tamper": desc, "covered_tracks": commit, "verify18_exit": p.returncode, "rejected": p.returncode != 0, "failed_checks": failed[:5]})
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        print(f"{cid} {'REJECTED' if res[-1]['rejected'] else 'NOT CAUGHT'}  {desc}")
    o = {"marking": "REVIEW PROPOSAL — NOT FROZEN — NOT AUTHORIZED", "all_rejected": all(x["rejected"] for x in res), "controls": res}
    if OUT:
        json.dump(o, open(OUT, "w"), indent=1, ensure_ascii=False)
    return 0 if o["all_rejected"] else 1


if __name__ == "__main__":
    sys.exit(main())
