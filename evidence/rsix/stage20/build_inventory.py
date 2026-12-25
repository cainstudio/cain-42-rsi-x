#!/usr/bin/env python3
"""Write evidence_inventory.json. evidence/validate_registry.py checks it; this only builds it.

Committed artifacts are pinned to the commit that last changed them in 4bdea26..304c6e0 and hashed
from that commit's Git blob. The code of Stages 20.31 to 20.33 is pinned the same way to STAGE31, STAGE32, STAGE33 and STAGE33M. Files in this folder are hashed from the working tree.
"""
import hashlib, json, re, subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BASE, HEAD = "4bdea264adc3bfad0a2e7b965a0b6d9e672cc1a1", "304c6e0bbe0bea6692cedfe88f7a54e5c2112a97"
CHECKPOINT = "d021ae5093d4d2aaa34885798abf5e8d5661ae46"
STAGE31 = "57a5494bcf9365dc47fb82fb58c5367a61edd589"  # the code that the Stage 20.31 evidence was recorded with
STAGE32 = "fdf821c2fb501ab89f402a7a66018e18825ad4fc"  # the same for Stage 20.32
STAGE33 = "018b838d93b1bc8a569a5650709c82c4ffce461e"  # the same for Stage 20.33
STAGE33M = "924d12365ad2414279fbfdb1b22a7f03b216a760"  # the same for the second level of Stage 20.33
STAGE34 = "81997efbba362594f9afb9143348e669a058073a"  # repaired checkers and the prepared campaign, Stage 20.34
PUBLIC31 = "f705ae6093588496b66907ed7602a4f9b06dc6b3"
PUSHED32 = True  # the owner authorised this push on 2026-12-25
STAGE31_PATHS = ["improver", "run_rsix.py", "scripts", "tests", "verification/ledger_verifier.py", "verification/receipt_verifier.py", ".github"]
STAGE25 = "a7b7138c70857d086fcf5979dae78f4119251309"
CI = {"304c6e0bbe0bea6692cedfe88f7a54e5c2112a97": {"rsix-hardening-tests": 51716166171,
      "evidence-registry-validation": 51716166118, "verify-evidence": 51716166016}}
ACTIONS = "https://github.com/cainstudio/cain-42-rsi-x/actions/runs/"


def git(*args):
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True).stdout


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def kind(path):
    for prefix, name in ((".github/", "workflow"), ("tests/", "test"), ("evidence/schemas/", "schema"),
                         ("verification/SHA256SUMS", "manifest"), ("evidence/claim_registry", "claim registry"),
                         ("evidence/investor", "manifest"), ("improver/", "source"), ("run_rsix", "source"),
                         ("verification/", "verifier")):
        if path.startswith(prefix):
            return name
    return "document" if path.endswith(".md") else "data"


# tests that rsix-hardening-tests really ran at 304c6e0 (tests/authorization is not among them)
CI_RAN = ("tests/receipts/", "tests/adversarial/", "tests/isolation/", "tests/governance/")
NOTES = {
    "improver/governance/authorization.py": ("Durable single-use local authorization ledger", ["IMPLEMENTED", "TESTED", "VERIFIED LOCALLY", "PUBLISHED"],
        ["Local development only", "Accepts unregistered authorizations (probe 3)", "Its tests were not run by CI at this commit"]),
    "improver/evaluation_engine/evaluator.py": ("Program evaluation asks for authorization", ["IMPLEMENTED", "TESTED", "VERIFIED LOCALLY", "PUBLISHED", "PARTIAL"],
        ["Can be switched off by environment (probe 4)", "solve_task bypasses it (probe 5)", "Policy search refuses every program (probe 2)"]),
    "run_rsix.py": ("Adoption authorization hook", ["IMPLEMENTED", "PUBLISHED", "PARTIAL"],
        ["A default full run stops with an error (probe 1)", "Off by default (probe 7)", "Issues its own execution approvals (probe 6)", "No test covers the hook"]),
    "improver/evaluation_engine/security_profile.py": ("Receipts bind candidate, task, policy, controls and result by hash",
        ["IMPLEMENTED", "TESTED", "VERIFIED LOCALLY", "PUBLISHED", "CI-CONFIRMED"], ["Unsigned by default", "Task contents not bound (probe 8)"]),
    "verification/receipt_verifier.py": ("Receipts can be checked without the evaluator", ["IMPLEMENTED", "TESTED", "VERIFIED LOCALLY", "PUBLISHED", "CI-CONFIRMED"],
        ["Refuses receipts of parameter candidates (probe 10)", "Integrity only: a changed receipt with a recomputed hash passes unless signed"]),
    "evidence/claim_registry.json": ("Claims bound to artifacts", ["PUBLISHED", "PARTIAL"], ["Two claims cited a commit that does not exist; corrected in this release"]),
    "evidence/investor_evidence_manifest.json": ("Evidence manifest", ["PUBLISHED", "PARTIAL"], ["Had a placeholder instead of a commit; corrected in this release"]),
    "evidence/baseline_inventory_2026-12-25.json": ("Baseline record", ["PUBLISHED", "PARTIAL"], ["Cites a commit that does not exist; see errata", "Time 00:00:00Z is a placeholder"]),
    "evidence/GITHUB_WIDE_PUBLICATION_REPORT.md": ("Publication report", ["PUBLISHED", "PARTIAL"], ["Cites a commit that does not exist; see errata"]),
    "evidence/github_wide_publication_ledger_2026-12-25_increment.json": ("Publication ledger", ["PUBLISHED", "PARTIAL"], ["Cites a commit that does not exist; see errata", "Final commit and CI still say pending"]),
    "verification/SHA256SUMS.txt": ("File digests", ["PUBLISHED", "PARTIAL"], ["quick_verify.sh pinned an older digest, so quick_verify fails at this commit; corrected in this release"]),
    "GOVERNANCE_MODEL.md": ("Governance model", ["PUBLISHED"], ["Written for Stage 20.25: says no authorization object exists, which Stage 20.26 changed"]),
}


def committed():
    for path in git("diff", "--name-only", BASE, HEAD).decode().split():
        commit = git("log", "-1", "--format=%H", HEAD, "--", path).decode().strip()
        category = kind(path)
        claim, classes, limits = NOTES.get(path, (None, None, None))
        if claim is None:
            ran = path.startswith(CI_RAN)
            claim = "Tests pass" if category == "test" else f"Published {category}"
            classes = ["PUBLISHED"] + (["TESTED", "VERIFIED LOCALLY"] if category == "test" else []) + (["CI-CONFIRMED"] if ran else [])
            limits = ["Not run by CI at this commit"] if path.startswith("tests/authorization/") else []
        entry = {"path": path, "type": category, "sha256": sha(git("cat-file", "blob", f"{commit}:{path}")), "commit": commit,
                 "increment": "20.26" if commit == HEAD else "20.25", "source": "branch rsix-max-evolution-2026-12-25",
                 "evidence_date": git("show", "-s", "--format=%cI", commit).decode().strip(),
                 "verification_method": "Git blob at the named commit hashed by evidence/validate_registry.py",
                 "verification_result": "PASS", "publication_status": "PUBLISHED", "classification": classes,
                 "claim": claim, "limitations": limits}
        if "CI-CONFIRMED" in classes:
            entry["ci"] = {"head_sha": HEAD, "runs": {name: ACTIONS + str(run) for name, run in CI[HEAD].items()}}
        yield entry


def increment(name):
    found = re.match(r"(?:STAGE20_|stage20\.)(\d\d)", name)
    return f"20.{found[1]}" if found else "20.27"


def code_of(start, end, stage, branch, pushed=True):
    """Code, tests and tools changed since the stage before, as they were when the evidence was recorded."""
    for path in git("diff", "--name-only", "--diff-filter=AM", start, end, "--", *STAGE31_PATHS).decode().split():
        category = kind(path)
        limits = ["Development runs approve themselves"] if path.endswith("authorization.py") and category == "source" else []
        limits += ["Opt-in; not shown to end better than the default engine"] if "/improvement_engine/" in path else []
        yield {"path": path, "type": category, "sha256": sha(git("cat-file", "blob", f"{end}:{path}")), "commit": end,
               "increment": stage, "source": f"branch {branch}",
               "evidence_date": git("show", "-s", "--format=%cI", end).decode().strip(),
               "verification_method": "Git blob at the named commit hashed by evidence/validate_registry.py",
               "verification_result": "PASS", "publication_status": "PUBLISHED" if pushed else "LOCAL, NOT PUBLISHED",
               "classification": (["PUBLISHED"] if pushed else []) + ["VERIFIED LOCALLY"] + (["IMPLEMENTED", "TESTED"] if category == "source" else []),
               "claim": f"Stage {stage} {category}", "limitations": limits}


def is_public(path):
    """True if this file is byte for byte part of the published Stage 20.31 commit."""
    found = subprocess.run(["git", "-C", str(ROOT), "cat-file", "blob", f"{PUBLIC31}:{path.relative_to(ROOT).as_posix()}"], capture_output=True)
    return PUSHED32 or (found.returncode == 0 and found.stdout == path.read_bytes())


def released():
    for path in sorted(p for p in HERE.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        name = path.relative_to(HERE).as_posix()
        if name in ("evidence_inventory.json", "STAGE20_27_PUBLICATION_REPORT.md"):
            continue  # an inventory cannot hash itself; the report is written after CI
        checkpoint = name.startswith("stage20.24-checkpoint/")
        entry = {"path": path.relative_to(ROOT).as_posix(),
                 "type": "raw result" if "/raw/" in name or "/results/" in name else {".bundle": "git bundle", ".patch": "patch", ".py": "tool", ".json": "raw result"}.get(path.suffix, "document"),
                 "sha256": sha(path.read_bytes()), "commit": None, "increment": "20.24" if checkpoint else increment(name),
                 "source": "bundle rsix-stage20-24-governance.bundle and its session results" if checkpoint else "this release",
                 "evidence_date": None, "verification_method": "File hashed by evidence/validate_registry.py",
                 "verification_result": "PASS", "publication_status": "PRESERVED, NOT INTEGRATED" if checkpoint else "PUBLISHED" if is_public(path) else "LOCAL, NOT PUBLISHED",
                 "classification": ["PUBLISHED", "NOT INTEGRATED"] if checkpoint else ["PUBLISHED"] if is_public(path) else ["VERIFIED LOCALLY"],
                 "claim": "Historical checkpoint evidence" if checkpoint else "Stage 20 release evidence", "limitations": []}
        if checkpoint:
            entry["checkpoint_commit"] = CHECKPOINT
        if "/raw/offline/" in name:
            entry["limitations"] = ["The commit that ran this is not recorded"]
        if "failed-first-run" in name:
            entry["limitations"] = ["Failed: the temporary disk was full. Rerun on another disk passed"]
        if name.endswith(("pub-quick-verify.txt", "pub-default-run.txt")):
            entry["limitations"] = ["A real failure at 304c6e0, not a pass"]
        yield entry


changed = [{"status": s, "path": p, "blob": git("rev-parse", f"{CHECKPOINT}:{p}").decode().strip()}
           for s, p in (line.split("\t") for line in git("diff", "--name-status", "--no-renames", BASE, CHECKPOINT).decode().splitlines())]
published = set(git("diff", "--name-only", BASE, HEAD).decode().split())
for item in changed:
    item["also_changed_on_published_branch"] = item["path"] in published
artifacts = [*committed(), *code_of(HEAD, STAGE31, "20.31", "stage20.31-durable-adoption-transaction"),
             *code_of(STAGE31, STAGE32, "20.32", "stage20.32-measurable-improvement", PUSHED32),
             *code_of(STAGE32, STAGE33, "20.33", "stage20.33-adaptive-improver"),
             *code_of(STAGE33, STAGE33M, "20.33", "stage20.33-meta-learning"),
             *code_of(STAGE33M, STAGE34, "20.34", "stage20.33-meta-learning"), *released()]
document = {
    "schema": "rsix.stage20_evidence_inventory.v1", "repository": "https://github.com/cainstudio/cain-42-rsi-x",
    "published_range": {"base": BASE, "head": HEAD, "stage20_25_code": STAGE25},
    "stage20_31_code": {"commit": STAGE31, "paths": STAGE31_PATHS},
    "stage20_32_code": {"commit": STAGE32, "paths": STAGE31_PATHS},
    "stage20_33_code": {"commit": STAGE33, "paths": STAGE31_PATHS},
    "stage20_33m_code": {"commit": STAGE33M, "paths": STAGE31_PATHS},
    "stage20_34_code": {"commit": STAGE34, "paths": STAGE31_PATHS},
    "checkpoint": {"commit": CHECKPOINT, "base": BASE, "integrated": False,
                   "bundle": "evidence/rsix/stage20/stage20.24-checkpoint/rsix-stage20-24-governance.bundle",
                   "patch": "evidence/rsix/stage20/stage20.24-checkpoint/checkpoint.patch",
                   "ref": "refs/heads/stage20.24-governance-checkpoint", "changed_files": changed},
    "withheld": [{"what": "Session folder paths and temporary folder names in test logs", "why": "Private to the machine",
                  "action": "Replaced by <clone> and <tmp>; nothing else was changed", "original_kept": True}],
    "claim_boundaries": {"AGI": "NOT ESTABLISHED", "Scientific RSI": "NOT ESTABLISHED", "Level E": "NOT ESTABLISHED",
                         "independent_scientific_replications": 0, "independent_security_audit_of_this_increment": "NOT PERFORMED"},
    "artifact_count": len(artifacts), "artifacts": artifacts}
(HERE / "evidence_inventory.json").write_text(json.dumps(document, indent=1, ensure_ascii=False) + "\n")
print(len(artifacts), "artifacts")
