"""Write RAW_EXPERIMENT_RESULTS.json, DISCLOSURE.json, EVIDENCE_MANIFEST.json and SHA256SUMS.txt for this folder. Run last."""
import hashlib, json
from pathlib import Path
HERE = Path(__file__).resolve().parent
h = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
SANITIZED = {"ADVERSARIAL_TEST_RESULTS.json": "temporary folder names replaced"}
WHAT = {"dev-A": "design 1, development names", "dev-B": "design 2, development names", "fresh-1": "design 2, final run on fresh names"}
runs = {n: {"what": w, "file": f"{n}.json", "sha256": h(HERE / f"{n}.json"), "observations": len(json.loads((HERE / f"{n}.json").read_text())["rows"]),
            "statistics": (HERE / f"{n}.txt").read_text().splitlines()} for n, w in WHAT.items()}
(HERE / "RAW_EXPERIMENT_RESULTS.json").write_text(json.dumps({"kind": "exploratory", "every_run_is_listed": True,
    "also_run": "one pair for timing, before the plan was committed; used for no result", "runs": runs}, indent=1) + "\n")
names = lambda: sorted(p.name for p in HERE.iterdir() if p.is_file())
files = sorted({*names(), "DISCLOSURE.json", "EVIDENCE_MANIFEST.json", "SHA256SUMS.txt"})
(HERE / "DISCLOSURE.json").write_text(json.dumps({"files": {n: "SANITIZED_PUBLIC" if n in SANITIZED else "PUBLIC" for n in files}, "sanitized": SANITIZED}, indent=1) + "\n")
listed = [n for n in files if n not in ("EVIDENCE_MANIFEST.json", "SHA256SUMS.txt")]
(HERE / "EVIDENCE_MANIFEST.json").write_text(json.dumps({"stage": "20.33", "code_commit": json.loads((HERE / "IMPROVEMENT_LINEAGE.json").read_text())["commit"],
    "not_included": {"EXPERIMENT_PREREGISTRATION.json": "nothing was frozen for a confirmatory test"},
    "files": {n: {"sha256": h(HERE / n), "bytes": (HERE / n).stat().st_size} for n in listed}}, indent=1) + "\n")
(HERE / "SHA256SUMS.txt").write_text("".join(f"{h(HERE / n)}  {n}\n" for n in files if n != "SHA256SUMS.txt"))
