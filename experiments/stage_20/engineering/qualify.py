"""Engineering qualification. Every test is stored with command, compiler, environment, source hash, exit code, output hash and log.
usage: qualify.py OUTDIR [workers]     (benchmark: bench.py, run alone)"""
import concurrent.futures as cf, hashlib, json, os, platform, subprocess, sys, time; from pathlib import Path
E = Path(__file__).resolve().parent; S = E.parent; OUT = Path(sys.argv[1]).resolve(); OUT.mkdir(parents=True, exist_ok=True); W = int(sys.argv[2]) if len(sys.argv) > 2 else 3
B = OUT / "bin"; B.mkdir(exist_ok=True); sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
sh = lambda c: subprocess.run(c, shell=True, capture_output=True, text=True).stdout.strip()
ENV = {"compiler": sh("gcc --version | head -1"), "libc": sh("ldd --version | head -1"), "python": sys.version.split()[0], "kernel": platform.release(), "cpu": sh("grep -m1 'model name' /proc/cpuinfo | cut -d: -f2"), "cpu_flags": sorted(set(sh("grep -m1 flags /proc/cpuinfo").split()) & {"avx", "avx2", "avx512f", "fma"})}
CUR = S / "src/rsi19.c"; H = {v: E / f"engine_history/{v}.c" for v in ("v0", "v1", "v3", "v4", "v5", "v6")}; ALL = {**H, "v7": CUR}
base = "-std=gnu11 -ffp-contract=off -fno-math-errno"; tests = []
def T(name, cmd, src=CUR, expect="hash", ref="v7", rc=0): tests.append(dict(name=name, cmd=cmd, source=str(Path(src).relative_to(S)), source_sha256=sha(src), expect=expect, ref=ref, expect_rc=rc))
def har(name, flags, args="24 2", src=CUR, pre="", **k):
    old = "" if src == CUR else "-DOLDAPI "; b = B / f"h_{name}"
    T("harness:" + name, f"gcc {flags} {base} {old}-DENGINE='\"{src}\"' {E}/harness.c -o {b} -lm -lpthread && {pre}{b} {args}", src, **k)
har("v7", "-O3 -march=native"); har("avx2", "-O3 -mavx2"); har("sse2_portable", "-O3 -march=x86-64"); har("O0", "-O0 -march=x86-64"); har("no_shortcut", "-O3 -march=native -DNO_SHORTCUT")
for t in (1, 3, 6, 16): har(f"threads{t}", "-O3 -march=native", f"24 {t}")
for i in range(3): har(f"repeat{i}", "-O3 -march=native")
har("asan_ubsan_leak", "-g -O1 -fsanitize=address,undefined -fno-sanitize-recover=all -fsanitize=bounds-strict,float-cast-overflow", pre="ASAN_OPTIONS=detect_leaks=1:detect_stack_use_after_return=1:strict_string_checks=1 ")
har("tsan", "-g -O1 -fsanitize=thread", pre="setarch -R ")
har("stack_uninit_pattern", "-O3 -march=native -ftrivial-auto-var-init=pattern"); har("fortify_strict", "-O2 -D_FORTIFY_SOURCE=3 -fstack-protector-all -Wall -Wextra -Wno-misleading-indentation")
for v in ("v4", "v5", "v6"): har(v, "-O3 -march=native", src=H[v])
for v in ("v0", "v1", "v3"): har(v, "-O3 -march=native", "4 3", src=H[v], expect="record")      # different ts/log semantics by declaration: recorded, not required equal
T("gcc_analyzer", f"gcc -O1 -fanalyzer {base} -c {CUR} -o /dev/null 2>&1 | tee /dev/stderr | grep -c 'Wanalyzer' | sed 's/^/analyzer warnings: /'", expect="record")
for v, p in ALL.items(): T(f"corpus:{v}", f"gcc -O3 -march=native {base} -shared -fPIC {p} -o {B}/{v}.so -lm -lpthread && {sys.executable} {E}/corpus.py {B}/{v}.so {OUT}/corpus_{v}.txt", p, expect="record")
T("corpus:sse2", f"gcc -O3 -march=x86-64 {base} -shared -fPIC {CUR} -o {B}/sse2.so -lm -lpthread && {sys.executable} {E}/corpus.py {B}/sse2.so {OUT}/corpus_sse2.txt", expect="record")
for s in range(3): T(f"independent_7200:{s}", f"{sys.executable} {E}/xcheck.py {s} 3 2400", expect="rc")
for s in range(6): T(f"independent_expanded:{s}", f"{sys.executable} {E}/xcheck.py {s} 6 14400", expect="rc")   # 43,200 runs incl. the first 7,200
T("boundary_invalid", f"{sys.executable} {E}/boundary.py", expect="rc")
T("clean_build", f"d=$(mktemp -d -p {OUT}) && STAGE19_BUILD=$d {sys.executable} {E}/boundary.py && sha256sum $d/*.so && STAGE19_BUILD=$d/b {sys.executable} -c \"import sys;sys.path.insert(0,'{S}/src');import lib19\" && cmp $d/*.so $d/b/*.so && echo identical rebuild", expect="rc")
def run(t):
    t0 = time.time(); r = subprocess.run(["bash", "-o", "pipefail", "-c", t["cmd"]], capture_output=True, text=True, timeout=570); o = r.stdout
    (OUT / "logs").mkdir(exist_ok=True); lg = OUT / "logs" / (t["name"].replace(":", "_") + ".log"); lg.write_text(f"$ {t['cmd']}\n--- stdout\n{o}--- stderr\n{r.stderr}--- exit {r.returncode}\n")
    h = o.split("hash ")[-1].split()[0] if "hash " in o else None
    rec = {**t, "exit": r.returncode, "output_hash": h, "stdout_sha256": hashlib.sha256(o.encode()).hexdigest()[:16], "tail": o.strip()[-160:], "seconds": round(time.time() - t0, 1), "log": str(lg.relative_to(OUT))}
    (OUT / "results").mkdir(exist_ok=True); (OUT / "results" / (t["name"].replace(":", "_") + ".json")).write_text(json.dumps(rec, indent=1)); return rec
with cf.ThreadPoolExecutor(W) as ex: R = list(ex.map(run, tests))
stable = all(sha(S / t["source"]) == t["source_sha256"] for t in tests)          # sources must not change while the suite runs
ref = next(r["output_hash"] for r in R if r["name"] == "harness:v7")
for r in R: r["pass"] = r["exit"] == r["expect_rc"] and (r["expect"] != "hash" or r["output_hash"] == ref)
C = {v: (OUT / f"corpus_{v}.txt").read_text().split("\n")[:-1] for v in list(ALL) + ["sse2"]}; cmpx = {}
for v in C:
    d = {}
    for a, b in zip(C[v], C["v7"]):
        tag = b.split()[1]; k = d.setdefault(tag, [0, 0]); k[0] += 1; k[1] += a != b
    cmpx[v] = {"cases": len(C[v]), "by_tag[total,differing_from_v7]": d, "differing": sum(x[1] for x in d.values())}
must0 = {v: cmpx[v]["differing"] for v in ("v4", "v5", "v6", "sse2")}; neutral = {v: cmpx[v]["by_tag[total,differing_from_v7]"]["-"][1] for v in ("v0", "v1", "v3")}
res = {"env": ENV, "harness_reference_hash": ref, "tests": R, "corpus_vs_v7": cmpx, "tags": "T uses ts (bandit), L uses log, W wearing arms; - none", "sources_unchanged_during_run": stable, "corpus_pass": stable and not any(must0.values()) and not any(neutral.values()), "passed": sum(r["pass"] for r in R), "total": len(R)}
(OUT / "QUALIFICATION.json").write_text(json.dumps(res, indent=1).replace(str(S) + "/", "").replace(str(OUT), "OUT"))
for r in R: print("PASS" if r["pass"] else "FAIL", f"{r['name']:32s} rc {r['exit']} {r['seconds']:6.1f}s {r['output_hash'] or ''} {r['tail'].splitlines()[-1][:90] if r['tail'] else ''}")
print("corpus: must be identical to v7", must0, "| cases without ts/log/wearing, old engines", neutral, "| v0/v1/v3 differing", {v: (cmpx[v]['differing'], cmpx[v]['by_tag[total,differing_from_v7]']) for v in ('v1', 'v3')}); print("sources unchanged during run:", stable); print(res["passed"], "/", res["total"], "corpus_pass", res["corpus_pass"])
