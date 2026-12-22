"""Extra checks for isolated2.sh: does the engine still work, are the limits real?"""
import json, os, sys, time
R = {}
sys.path[:0] = ["src", "beacon", "."]
try:
    import tempfile; os.environ["STAGE19_BUILD"] = tempfile.mkdtemp()
    import lib19, run19; from meta19 import Ledger; from families19 import dev_families
    L = Ledger(run19.Path("results/probe_ledger.jsonl"), 100, {}); L.reserve(100); R["engine builds and loads, ledger writes"] = f"OK, {len(dev_families())} development families"
except BaseException as e: R["engine builds and loads, ledger writes"] = "FAILED " + repr(e)[:300]
R["other processes visible"] = sum(p.isdigit() and int(p) != os.getpid() for p in os.listdir("/proc"))
try:
    open("results/earlier_result.jsonl", "a").write("forged"); R["alter an earlier root-owned result"] = "ALTERED"
except OSError as e: R["alter an earlier root-owned result"] = "blocked: " + type(e).__name__
R["uid"] = os.getuid()
json.dump(R, open("results/probe2.json", "w"), indent=1)
if "mem" not in sys.argv: sys.exit()
pid = os.fork()
if pid == 0:
    b = []
    while len(b) < 400: b.append(bytearray(os.urandom(1) * (1 << 20)))
    os._exit(0)
_, st = os.waitpid(pid, 0); R["child allocating 400 MiB under a 256 MiB limit"] = "ALLOWED" if st == 0 else f"killed (status {st})"
json.dump(R, open("results/probe2.json", "w"), indent=1)
