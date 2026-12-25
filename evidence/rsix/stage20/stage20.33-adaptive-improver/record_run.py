"""Record one complete governed run of the engine `adaptive`: signed approvals, an outside witness, offline check, replay.
usage: python3 -B record_run.py NEW_FOLDER     (needs openssl; from a clean checkout)

The approver and the witness each have their own key and process, but here they run on one machine, and the approver
signs whatever it is asked. So this shows that the mechanism works from end to end. It is not independent approval.
"""
import gzip, json, os, subprocess, sys, tempfile, threading, time
from pathlib import Path
HERE, ROOT = Path(__file__).resolve().parent, Path(__file__).resolve().parents[4]


def run(*args, **kw):
    return subprocess.run([str(a) for a in args], check=True, cwd=ROOT, **kw)


def main(out):
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp); key, public, witness = tmp / "approver.key", tmp / "approver.pub", tmp / "witness"
        run("openssl", "genpkey", "-algorithm", "ed25519", "-out", key, capture_output=True)
        run("openssl", "pkey", "-in", key, "-pubout", "-out", public, capture_output=True)
        run(sys.executable, "scripts/witness.py", "init", witness, capture_output=True)
        env = {**os.environ, "RSIX_PRODUCTION_MODE": "1", "RSIX_APPROVER_PUBLIC_KEY_FILE": str(public), "RSIX_APPROVAL_WAIT_SECONDS": "60",
               "RSIX_WITNESS_COMMAND": f"{sys.executable} {ROOT}/scripts/witness.py serve-one {witness}",
               "RSIX_WITNESS_PUBLIC_KEY_FILE": str(witness / "witness.pub")}
        loop = subprocess.Popen([sys.executable, "-B", "run_rsix.py", "run", "--approver", "production", "--engine", "adaptive", "--out", str(out)], cwd=ROOT, env=env)
        signed = 0
        while loop.poll() is None:
            for request in sorted((out / "governance/approvals").glob("*.request.json")):
                if not request.with_name(request.name.replace(".request.", ".approval.")).exists():
                    try:
                        json.loads(request.read_bytes())
                    except ValueError:
                        continue  # still being written
                    run(sys.executable, "scripts/sign_approval.py", request, "--key", key, "--issued-by", "demonstration-approver", input=b"yes\n", stdout=subprocess.DEVNULL)
                    signed += 1
            time.sleep(0.05)
        assert loop.returncode == 0
        export = out / "governance/ledger_export.json"
        verified = json.loads(run(sys.executable, "-B", "verification/ledger_verifier.py", export, capture_output=True).stdout)
        replayed = json.loads(run(sys.executable, "-B", "verification/replay_adaptive.py", export, capture_output=True).stdout)
        checked = json.loads(run(sys.executable, "scripts/witness.py", "check", witness, capture_output=True).stdout)
        (HERE / "adaptive-run-ledger.json.gz").write_bytes(gzip.compress(export.read_bytes(), 9, mtime=0))
        (HERE / "witness-log.jsonl").write_bytes((witness / "log.jsonl").read_bytes())
        (HERE / "witness.pub").write_bytes((witness / "witness.pub").read_bytes())
        summary = {"commit": run("git", "rev-parse", "HEAD", capture_output=True, text=True).stdout.strip(), "approvals_signed": signed,
                   "independent_approval": False, "ledger_verifier": verified, "replay": replayed, "witness": checked,
                   **json.loads((out / "results/lineage_table.json").read_text())}
        (HERE / "IMPROVEMENT_LINEAGE.json").write_text(json.dumps(summary, indent=1) + "\n")
        print(json.dumps({k: summary[k] for k in ("commit", "approvals_signed", "witness")}), verified["ok"], replayed["ok"])


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
