"""Write DISCLOSURE.json, EVIDENCE_MANIFEST.json and SHA256SUMS.txt for this folder. Run last."""
import hashlib, json
from pathlib import Path
HERE = Path(__file__).resolve().parent; MADE = ("DISCLOSURE.json", "EVIDENCE_MANIFEST.json", "SHA256SUMS.txt")
h = lambda n: hashlib.sha256((HERE / n).read_bytes()).hexdigest()
files = sorted({p.relative_to(HERE).as_posix() for p in HERE.rglob("*") if p.is_file() and "__pycache__" not in p.parts} | set(MADE))
(HERE / "DISCLOSURE.json").write_text(json.dumps({"files": {n: "PUBLIC" for n in files}, "sanitized": {}}, indent=1) + "\n")
(HERE / "EVIDENCE_MANIFEST.json").write_text(json.dumps({"stage": "20.33 second level", "status": "exploratory", "governed_run_commit": json.loads((HERE / "GENERATIONAL_LINEAGE.json").read_text())["commit"],
    "files": {n: {"sha256": h(n), "bytes": (HERE / n).stat().st_size} for n in files if n not in MADE[1:]}}, indent=1) + "\n")
(HERE / "SHA256SUMS.txt").write_text("".join(f"{h(n)}  {n}\n" for n in files if n != "SHA256SUMS.txt"))
