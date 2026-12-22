"""Which bandit-type problem families leave room for a better improver? G0 only, own seeds, development use. usage: elasticity.py STAGE19_DIR OUT.json N
Rule fixed 2026-12-22 14:12Z before any screen data: keep a type if quality(16x) - quality(1x) has a 99% CI lower limit of at least 0.0175 (5 x SESOI).
Changed before any screen data, at the campaign session's request: packing and dispatch removed (they stay held out for transfer); 1x is 3,296 runs as well as 13,184. The rule is applied to each base budget separately."""
import os, sys, json, math, random; from pathlib import Path
sys.dont_write_bytecode = True; S = Path(sys.argv[1]); os.environ.setdefault("STAGE19_BUILD", str(Path(__file__).resolve().parent/"build")); sys.path[:0] = [str(S), str(S/"src")]
import lib19 as X; from lib19 import h64; from families19 import core
N = int(sys.argv[3]); K = 16; T99 = 2.947; assert N % K == 0
def mod(kw, **post):
    def mk(r, n):
        f = core(r, n, **kw)
        for a, (lo, hi) in post.items(): setattr(f, a, round(r.uniform(lo, hi), 3))
        return f
    return mk
T = {"as now": mod({}), "large, tight budget": mod(dict(n=(60, 80), ratio=(.3, .8))), "large, ample budget": mod(dict(n=(48, 80), ratio=(1.2, 1.6))), "small, long horizon": mod(dict(n=(10, 24), ratio=(3, 5))), "very tight budget": mod(dict(n=(20, 40), ratio=(.2, .4))),
     "graded": mod(dict(rtype=1)), "sparse": mod(dict(rtype=2, ratio=(1, 3))), "wearing": mod(dict(rtype=3, ratio=(1, 3))), "mean reward": mod(dict(obj=1, ratio=(1, 3))), "wearing, mean reward": mod(dict(rtype=3, obj=1, ratio=(1, 3))), "high noise": mod({}, noise=(.7, 1.0))}
G = X.genome(); out = {"N": N, "families_per_type": K, "types": {k: {} for k in T}}
def run(k, F, B): return X.run([G], [(F[i % K], h64("elasticity", k, i, "s"), B, 800, i//K % 2, 0, 0) for i in range(N)])
for base in (3296, 13184):
    for k, mk in T.items():
        F = [mk(random.Random(h64("elasticity", k, i)), f"el-{k}-{i}") for i in range(K)]
        try: a, b = run(k, F, base), run(k, F, base*16)
        except ValueError as e: out["types"][k][base] = {"error": str(e)}; print(base, k, "Error", e, flush=True); continue
        d = [y.final_truth-x.final_truth for x, y in zip(a, b)]; fm = [sum(d[i::K])/(N//K) for i in range(K)]; g = [x.final_truth-x.start_truth for x in a]; mu = sum(d)/N; se = math.sqrt(sum((x-mu)**2 for x in fm)/K/(K-1)); mg = sum(g)/N; sg = math.sqrt(sum((x-mg)**2 for x in g)/N/(N-1))
        out["types"][k][base] = r = {"start": sum(x.start_truth for x in a)/N, "gain_1x": mg, "gain_1x_se": sg, "quality_1x": sum(x.final_truth for x in a)/N, "elasticity_16x": mu, "se": se, "ci99": [mu-T99*se, mu+T99*se], "ops_per_run": sum(x.ops for x in a)/sum(x.runs for x in a), "keep": mu-T99*se >= .0175}
        print(f"{base:6d} {k:22s} start {r['start']:.4f} gain {mg:.4f}±{sg:.4f} 16x {mu:+.4f}±{se:.4f} CI99 [{r['ci99'][0]:+.4f},{r['ci99'][1]:+.4f}] ops/run {r['ops_per_run']:.0f} {'KEEP' if r['keep'] else 'drop'}", flush=True); Path(sys.argv[2]).write_text(json.dumps(out, indent=1))
print("DONE", flush=True)
