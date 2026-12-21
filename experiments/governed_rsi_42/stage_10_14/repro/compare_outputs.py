#!/usr/bin/env python3
"""Compare two Stage 10.14 output trees file-by-file (SHA-256).
  python3 -I compare_outputs.py PUBLISHED_OUT_DIR YOUR_OUT_DIR
Exit 0 iff the same set of files with identical hashes."""
import hashlib, sys
from pathlib import Path
def t(r):
    r = Path(r)
    return {str(p.relative_to(r)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(r.rglob("*")) if p.is_file()}
a, b = t(sys.argv[1]), t(sys.argv[2])
only_a, only_b = sorted(set(a) - set(b)), sorted(set(b) - set(a))
diff = sorted(k for k in set(a) & set(b) if a[k] != b[k])
print(f"files: {len(a)} vs {len(b)}; only-in-first {len(only_a)}; only-in-second {len(only_b)}; differing {len(diff)}")
for k in (only_a + only_b + diff)[:50]:
    print("  ", k)
# Known, documented nondeterminism of the workload: reports/summary.json carries a
# wall-clock "generated_at". It is reported, then compared with only that key removed.
import json
if diff == ["reports/summary.json"] and not (only_a or only_b):
    ja = json.loads((Path(sys.argv[1]) / diff[0]).read_text()); jb = json.loads((Path(sys.argv[2]) / diff[0]).read_text())
    ja.pop("generated_at", None); jb.pop("generated_at", None)
    if ja == jb:
        print("EQUIVALENT: only reports/summary.json:generated_at (wall clock) differs")
        sys.exit(0)
sys.exit(0 if not (only_a or only_b or diff) else 1)
