"""Replicate count for Stage 19 from pilot variance components. Development data only.
usage: power.py PREREG.json OUT.json [PILOT_VERIFY.json]      (numpy, scipy)
Decision = strictest Holm step (p < alpha/3) AND CI99 lower > 0. Two power definitions:
  detect: decision holds when the true effect equals the SESOI;  verdict 'SUPPORTED' also needs estimate >= SESOI, so it cannot exceed ~50% there,
  hence power is also given at 1.5 and 2 x the bar for the full verdict.
The bar for P3 is the larger of the SESOI and sesoi_relative_P3 x G0's mean gain in the pilot (added 2026-12-22 before any pilot on the new families)."""
import sys, json, numpy as np; from scipy import stats as ss
C = json.load(open(sys.argv[1])); SE = C["sesoi"]; N = 20000
def sim(sr, sf, se, R, F, mu, seed=1, bar=None):
    g = np.random.default_rng([seed, R, F, int(mu*1e6), int(sr*1e6), int(sf*1e6)])          # sufficient statistics: exact under normality, no matrices needed
    MR = (se*se+F*sr*sr)*g.chisquare(R-1, N)/(R-1); MF = (se*se+R*sf*sf)*g.chisquare(F-1, N)/(F-1); ME = se*se*g.chisquare((R-1)*(F-1), N)/((R-1)*(F-1))
    m = mu+g.standard_normal(N)*np.sqrt(sr*sr/R+sf*sf/F+se*se/R/F); T = MR+MF-ME; h = np.maximum(MR, MF); fl = T <= h
    df = np.maximum(1, np.where(fl, np.where(MR >= MF, R-1, F-1), T*T/(MR**2/(R-1)+MF**2/(F-1)+ME**2/((R-1)*(F-1))))); s = np.sqrt(np.where(fl, h, T)/(R*F)); ok = (ss.t.sf(m/s, df) < .05/3) & (m > ss.t.ppf(.995, df)*s)
    return float(ok.mean()), float((ok & (m >= (bar or SE))).mean())
o = {"sesoi": SE, "sims": N, "grid_detect_at_sesoi": {}, "from_pilot": {}}; Rs = (10, 12, 16, 20, 24, 32)
print("detection power at SESOI, by true replicate SD (family SD .003, cell SD .008, F=48)")
for sr in (.001, .002, .003, .004, .006): o["grid_detect_at_sesoi"][sr] = {R: sim(sr, .003, .008, R, 48, SE)[0] for R in Rs}; print(sr, o["grid_detect_at_sesoi"][sr])
if len(sys.argv) > 3:
    V = json.load(open(sys.argv[3]))["contrasts"]
    for k in ("P1", "P2", "P3"):
        bar = max(SE, C.get("sesoi_relative_P3", 0)*V["P1"]["mean_b"]) if k == "P3" else SE; x = V[k]; v = x["variance_components"]; R0, F0 = x["n_rep"], x["n_fam"]; se = np.sqrt(v["cell"]); MR = v["rep"]*F0+v["cell"]; MF = v["fam"]*R0+v["cell"]
        up = lambda M, d, q: max(0., (M*d/ss.chi2.ppf(q, d)-v["cell"]))          # upper confidence limit of the mean square, turned into a component
        for lab, a, b in (("point", max(0, v["rep"])**.5, max(0, v["fam"])**.5), ("upper80", (up(MR, R0-1, .2)/F0)**.5, (up(MF, F0-1, .2)/R0)**.5)):
            t = {R: {f"{m}x": sim(a, b, se, R, 48, m*bar, bar=bar) for m in (1, 1.5, 2)} for R in Rs}; o["from_pilot"][k+" "+lab] = {"sd_rep": a, "sd_fam": b, "sd_cell": float(se), "pilot_diff": x["diff"], "bar": bar, "power[detect,verdict]": t}
            print(k, lab, f"bar {bar:.5f} sd rep {a:.5f} fam {b:.5f} cell {se:.5f}", {R: [round(t[R]['1x'][0], 2), round(t[R]['1.5x'][1], 2), round(t[R]['2x'][1], 2)] for R in Rs})
json.dump(o, open(sys.argv[2], "w"), indent=1)
