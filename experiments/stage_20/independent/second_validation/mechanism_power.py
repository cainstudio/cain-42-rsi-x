"""Power and null error for Stage 20 mechanism arms (SELF minus one mechanism), assumed variances until the pilot gives real ones. numpy, scipy.
Decision: crossed random-effects t (as registered), Holm over M mechanism contrasts, plus 99% CI above 0. One contrast is real in the power runs, the others null, all sharing the SELF arm (correlated).
usage: mechanism_power.py OUT.json"""
import sys, json, numpy as np; from scipy import stats as ss
M, F, N = 8, 48, 4000; g = np.random.default_rng(20)
def run(R, mu, sr, sf, se):
    r = lambda s: g.standard_normal((N, M+1, R))*s; f = g.standard_normal((N, M+1, F))*sf          # component 0 belongs to SELF, 1..M to the removal arms
    rep = r(sr/2**.5); D = rep[:, :1]-rep[:, 1:]; fam = f[:, :1]-f[:, 1:]; fam = fam/2**.5; eff = np.zeros(M); eff[0] = mu
    ME = se*se*g.chisquare((R-1)*(F-1), (N, M))/((R-1)*(F-1)); eb = g.standard_normal((N, M, R))*se/F**.5; ec = g.standard_normal((N, M, F))*se/R**.5          # cell noise enters both margins; its small shared part is ignored
    A = D+eb; B = fam+ec; m = eff+D.mean(2)+fam.mean(2)+g.standard_normal((N, M))*se/(R*F)**.5; MR = F*A.var(2, ddof=1); MF = R*B.var(2, ddof=1)
    T = MR+MF-ME; h = np.maximum(MR, MF); fl = T <= h; df = np.maximum(1, np.where(fl, np.where(MR >= MF, R-1, F-1), T*T/(MR**2/(R-1)+MF**2/(F-1)+ME**2/((R-1)*(F-1))))); s = np.sqrt(np.where(fl, h, T)/(R*F))
    p = ss.t.sf(m/s, df); ci = m-ss.t.ppf(.995, df)*s > 0; o = np.sort(p, 1); k = np.maximum.accumulate(np.minimum(1, o*(M-np.arange(M))), 1); q = np.take_along_axis(k, np.argsort(np.argsort(p, 1), 1), 1); ok = (q < .05) & ci
    return float(ok[:, 0].mean()), float(ok[:, 1:].any(1).mean())
o = {"mechanism_contrasts": M, "families": F, "sims": N, "assumed": {"sd_family": .003, "sd_cell": .008}, "table": []}
print("bar 0.0039; columns: power at 1x, 2x, 4x the bar | any false claim when all are null")
for sr in (.002, .004, .008):
    for R in (6, 8, 10, 12, 16):
        w = [run(R, k*.0039, sr, .003, .008)[0] for k in (1, 2, 4)]; z = run(R, 0, sr, .003, .008); e = max(z); any_ = z[1]; o["table"].append({"sd_replicate": sr, "R": R, "power_1x_2x_4x": w, "false_claim_other_7": any_}); print(f"replicate SD {sr}: R {R:2d}  {w[0]:.2f} {w[1]:.2f} {w[2]:.2f} | {any_:.3f}")
json.dump(o, open(sys.argv[1], "w"), indent=1)
