"""Run the adversarial suite and write ADVERSARIAL_TEST_MATRIX.json (what is expected) and ADVERSARIAL_TEST_RESULTS.json (what happened).
usage: RSIX_REQUIRE_SANDBOX=1 python3 -B adversarial_results.py     A case that did not run or did not pass makes it fail."""
import json, os, re, subprocess, sys, tempfile, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
HERE, ROOT = Path(__file__).resolve().parent, Path(__file__).resolve().parents[4]
FILE = "tests/governance/test_stage33_adversarial.py"
REQUIRED = """valid authorization;missing authorization;invalid signature;expired authorization;replayed authorization;duplicate nonce;modified candidate
modified code;modified task definition;modified evaluation policy;modified receipt;modified adoption decision;stale generation;wrong parent;ledger rollback
ledger truncation;ledger replacement;concurrent approvals;concurrent executions;concurrent adoption;crash before execution;crash during execution
crash after execution;crash before receipt;crash after receipt;crash during adoption;recovery after interrupted transaction;missing sandbox
failed sandbox initialization;unauthorized state mutation;evidence-manifest tampering;confidential-data leakage""".replace("\n", ";").split(";")
PARTS = ("crash or recovery or concurrent", "not (crash or recovery or concurrent)")


def part(expression):
    with tempfile.TemporaryDirectory() as tmp:
        report, notes = Path(tmp) / "r.xml", Path(tmp) / "m.jsonl"
        subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={report}", FILE, "-k", expression],
                       cwd=ROOT, env={**os.environ, "RSIX_REQUIRE_SANDBOX": "1", "RSIX_MATRIX_OUT": str(notes)}, stdout=subprocess.DEVNULL)
        cases = {c.get("name"): not len([x for x in c if x.tag in ("failure", "error", "skipped")]) for c in ET.parse(report).iter("testcase")}
        text = notes.read_text().replace(tmp, "<tmp>") if notes.exists() else ""
        return cases, [json.loads(line) for line in text.splitlines()]


with ThreadPoolExecutor(2) as pool:
    parts = list(pool.map(part, PARTS))
cases = {k: v for c, _ in parts for k, v in c.items()}
notes = sorted((n for _, m in parts for n in m), key=lambda n: (n["id"], n["test"]))
commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
matrix = [{"case": n["id"], "attack": n["scenario"], "expected": n["expected"], "test": n["test"], "remaining_limit": n["remaining_limit"]} for n in notes]
results = [{"case": n["id"], "test": n["test"], "passed": cases.get(n["test"].split("::")[1], False), "measured": n["actual"]} for n in notes]
clean = lambda x: json.loads(re.sub(r"(/[\w.-]+)*/(?=(bwrap|l\.db|work)\b)", "", json.dumps(x)))
missing = [c for c in REQUIRED if not any(r["case"] == c and r["passed"] for r in results)]
summary = {"commit": commit, "tests_run": len(cases), "tests_passed": sum(cases.values()), "tests_failed_or_skipped": [k for k, v in cases.items() if not v],
           "required_cases": len(REQUIRED), "required_cases_missing": missing, "note": "Written by CAIN-42 and run on its own machine; not an outside audit."}
(HERE / "ADVERSARIAL_TEST_MATRIX.json").write_text(json.dumps({"cases": matrix}, indent=1) + "\n")
(HERE / "ADVERSARIAL_TEST_RESULTS.json").write_text(json.dumps({**summary, "results": clean(results)}, indent=1) + "\n")
print(json.dumps(summary, indent=1)); raise SystemExit(bool(missing or summary["tests_failed_or_skipped"]))
