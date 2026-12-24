"""Forgeries that passed quick_verify.sh in the third Grokbot audit (F07-F26), plus committed and disguised variants."""
import json, os, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
G = ["git", "-c", "user.name=x", "-c", "user.email=x@example.invalid"]


def add(name, text="\nforged\n"):
    def f(r): p = r / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text((p.read_text() if p.exists() else "") + text)
    return f


def commit(f):
    def g(r): f(r); subprocess.run([*G, "add", "-Af"], cwd=r, check=True); subprocess.run([*G, "commit", "-qm", "x"], cwd=r, check=True)
    return g


def hidden(r):
    subprocess.run([*G, "update-index", "--assume-unchanged", "README.md"], cwd=r, check=True); add("README.md")(r)


def link(r):
    p = r / "generations/G2/mechanism.json"; q = r.parent / "m.json"; shutil.copy(p, q); p.unlink(); p.symlink_to(q)


def replaced(r):
    old = subprocess.run([*G, "rev-parse", "HEAD"], cwd=r, capture_output=True, text=True).stdout.strip()
    commit(add("README.md"))(r); new = subprocess.run([*G, "rev-parse", "HEAD"], cwd=r, capture_output=True, text=True).stdout.strip()
    subprocess.run([*G, "replace", old, new], cwd=r, check=True); subprocess.run([*G, "update-ref", "HEAD", old], cwd=r, check=True)


CASES = {
    "F07 quick_verify.sh edited": add("quick_verify.sh", "\n# x\n"),
    "F08 rerun statistics": add("experiments/higher_order_rerun_2026-12-20/REPORT.md"),
    "F09 replication status": add("EXTERNAL_REPLICATION_STATUS.json", " "),
    "F11 claims forged and committed": commit(add("README.md")),
    "F13 correction deleted": lambda r: shutil.rmtree(r / "experiments/second_order_correction_2026-12-23"),
    "F15 invented generation": add("generations/G99/lineage.json", "{}"),
    "F15 invented generation, committed": commit(add("generations/G99/lineage.json", "{}")),
    "F19 commit message forged": lambda r: subprocess.run([*G, "commit", "-q", "--amend", "-m", "forged"], cwd=r, check=True),
    "F20 evidence list edited": add("EVIDENCE_MANIFEST.sha256"),
    "F23 protocol evidence edited": add("experiments/higher_order_protocol_2026-12-20/independent_eval.py", "\n#\n"),
    "F25 code and tamper test edited": commit(lambda r: (add("run_campaign2.py", "\n#\n")(r), add("verification/tamper_tests/tamper_test.py", "\n#\n")(r))),
    "F26 rerun neutered": add("verification/reexecute.py", "\n#\n"),
    "older version": lambda r: subprocess.run([*G, "checkout", "-q", "HEAD~1"], cwd=r, check=True),
    "ignored file added": add("improver/x.pyc", "x"),
    "edit hidden from git status": hidden,
    "symbolic link": link,
    "executable bit": lambda r: os.chmod(r / "README.md", 0o755),
    "git replace": replaced,
    "F28 empty generation folder": lambda r: (r / "generations/G99").mkdir(),
    "F39 nested .git folder": add("improver/.git/payload.py", "x"),
    "F41 quick_verify.sh replaced": lambda r: (r / "quick_verify.sh").write_text("echo VERDICT=PASS\n"),
    "F47 assume-unchanged": hidden,
    "F48 skip-worktree": lambda r: (subprocess.run([*G, "update-index", "--skip-worktree", "README.md"], cwd=r, check=True), add("README.md")(r)),
}


class Forgeries(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.r = Path(self.t.name) / "r"
        subprocess.run(["git", "clone", "-q", "--no-hardlinks", str(ROOT), str(self.r)], check=True)
        self.c = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.r, capture_output=True, text=True).stdout.strip()

    def tearDown(self): self.t.cleanup()

    def run_it(self, *a):
        p = subprocess.run([sys.executable, "-I", "-B", str(ROOT / "verification/authenticate.py"), "--root", str(self.r), *a], capture_output=True, text=True)
        return p.returncode, json.loads(p.stdout)

    def test_clean_copy_is_accepted(self): self.assertEqual(self.run_it("--commit", self.c)[0], 0)

    def test_a_hostile_git_setting_does_not_run(self):          # F36
        mark = Path(self.t.name) / "ran"; hook = Path(self.t.name) / "hook.sh"
        hook.write_text(f"#!/bin/sh\ntouch {mark}\n"); hook.chmod(0o755)
        subprocess.run([*G, "config", "core.fsmonitor", str(hook)], cwd=self.r, check=True)
        add("README.md")(self.r); self.assertEqual(self.run_it("--commit", self.c)[0], 1); self.assertFalse(mark.exists())

    def test_short_or_wrong_id_is_refused(self):
        self.assertEqual(self.run_it("--commit", self.c[:12])[0], 1); self.assertEqual(self.run_it("--commit", "0" * 40)[0], 1)


for name, forge in CASES.items():
    def t(self, forge=forge):
        forge(self.r); self.assertEqual(self.run_it("--commit", self.c)[0], 1)
    setattr(Forgeries, "test_" + name.replace(" ", "_").replace(",", "").replace(".", "_"), t)

if __name__ == "__main__": unittest.main()
