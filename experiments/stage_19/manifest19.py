"""usage: manifest19.py write | verify.  SHA-256 of every tracked file of Stage 19 except the manifest itself. Verify also reports unlisted and missing files."""
import hashlib, subprocess, sys; from pathlib import Path
S = Path(__file__).resolve().parent; M = S / "SHA256SUMS"; POST = "publication/"          # files written after publication (clone checks) are listed separately
def files(): return sorted(p for p in subprocess.run(["git", "ls-files", "."], cwd=S, capture_output=True, text=True, check=True).stdout.splitlines() if p != "SHA256SUMS" and not p.startswith(POST))
h = lambda p: hashlib.sha256((S / p).read_bytes()).hexdigest()
if sys.argv[1] == "write": F = files(); M.write_text("".join(f"{h(p)}  {p}\n" for p in F)); print(len(F), "files listed")
else:
    L = dict(reversed(l.split("  ", 1)) for l in M.read_text().splitlines()); bad = [p for p in L if not (S / p).is_file() or h(p) != L[p]]; extra = sorted(set(files()) - set(L))
    print(f"{len(L)} listed, {len(L) - len(bad)} match, {len(bad)} wrong or missing, {len(extra)} unlisted", bad[:10], extra[:10]); sys.exit(bool(bad or extra) or not L)
