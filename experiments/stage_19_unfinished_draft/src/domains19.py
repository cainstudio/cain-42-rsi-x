"""CAIN-42 Stage 19 Multi-Domain Algorithmic Synthesis Benchmark (4 Distinct Domains).

Domains:
  Class 0 (BANDIT):   Multi-regime sequential exploration/decision (decoy-trap large-arm BAI,
                      wearing/decaying arms, sparse rewards, non-stationary phase shift).
                      Used for DEV meta-evolution AND near/shift held-out evaluation (T1..T4).
  Class 1 (BINPACK):  Online Bin Packing (UNSEEN FAR TRANSFER DOMAIN T5_binpack).
  Class 2 (DISPATCH): Single-Machine Weighted Tardiness Scheduling (UNSEEN FAR TRANSFER DOMAIN T6_dispatch).
  Class 3 (KNAPSACK): Online Stochastic Knapsack Admission (UNSEEN FAR TRANSFER DOMAIN T7_knapsack).

All 4 domains share the exact 10-slot DSL interface and universal naive baseline S0 = ("f", "m").
All randomness is counter-based SplitMix64 (zero platform drift; exact mirror in SCORING_SPEC.md).
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple

from .dsl19 import compile_expr, expand_macros
from .rng19 import Stream64, h2, hkey, u01


def _expr_uses_feature(expr, feat: str) -> bool:
    stack = [expr]
    while stack:
        e = stack.pop()
        if e[0] == "f":
            if e[1] == feat:
                return True
        elif e[0] not in ("c", "M"):
            stack.extend(e[1:])
    return False


@dataclass(frozen=True)
class TaskFamily:
    domain_class: int  # 0=BANDIT, 1=BINPACK, 2=DISPATCH, 3=KNAPSACK
    stratum: str
    family_idx: int
    family_key: int
    params: Dict[str, Any]


# ------------------------------------------------------------------ Family Generators
def generate_family(salt: str, stratum: str, family_idx: int) -> TaskFamily:
    fkey = hkey(salt, "family", stratum, family_idx)
    st = Stream64(fkey)

    if stratum in ("DEV", "T1_near"):
        regime = family_idx % 4
        n_arms = 10 + st.randrange(7)   # 10..16
        budget = 24 + st.randrange(13)  # 24..36
        noise = st.uniform_range(0.15, 0.35)
        decay = st.uniform_range(0.66, 0.80) if regime == 1 else 1.0
        sparsity = st.uniform_range(0.25, 0.50) if regime == 2 else 1.0
        shift_frac = st.uniform_range(0.30, 0.55) if regime == 3 else 1.0
        params = {
            "regime": regime,
            "n_arms": n_arms,
            "budget": budget,
            "noise": round(noise, 4),
            "decay": round(decay, 4),
            "sparsity": round(sparsity, 4),
            "shift_frac": round(shift_frac, 4),
        }
        return TaskFamily(0, stratum, family_idx, fkey, params)

    if stratum == "T2_large_arms":
        regime = family_idx % 4
        n_arms = 16 + st.randrange(9)   # 16..24 (larger arm count shift)
        budget = 28 + st.randrange(15)  # 28..42
        noise = st.uniform_range(0.20, 0.40)
        decay = st.uniform_range(0.64, 0.78) if regime == 1 else 1.0
        sparsity = st.uniform_range(0.22, 0.46) if regime == 2 else 1.0
        shift_frac = st.uniform_range(0.28, 0.55) if regime == 3 else 1.0
        params = {
            "regime": regime,
            "n_arms": n_arms,
            "budget": budget,
            "noise": round(noise, 4),
            "decay": round(decay, 4),
            "sparsity": round(sparsity, 4),
            "shift_frac": round(shift_frac, 4),
        }
        return TaskFamily(0, stratum, family_idx, fkey, params)

    if stratum == "T3_tight_budget":
        regime = family_idx % 4
        n_arms = 12 + st.randrange(7)   # 12..18
        budget = 14 + st.randrange(9)   # 14..22 (tight budget shift)
        noise = st.uniform_range(0.20, 0.42)
        decay = st.uniform_range(0.62, 0.76) if regime == 1 else 1.0
        sparsity = st.uniform_range(0.22, 0.45) if regime == 2 else 1.0
        shift_frac = st.uniform_range(0.30, 0.55) if regime == 3 else 1.0
        params = {
            "regime": regime,
            "n_arms": n_arms,
            "budget": budget,
            "noise": round(noise, 4),
            "decay": round(decay, 4),
            "sparsity": round(sparsity, 4),
            "shift_frac": round(shift_frac, 4),
        }
        return TaskFamily(0, stratum, family_idx, fkey, params)

    if stratum == "T4_hard_regime":
        regime = 1 + (family_idx % 3)   # wearing, sparse, non-stationary stress
        n_arms = 14 + st.randrange(9)   # 14..22
        budget = 26 + st.randrange(15)  # 26..40
        noise = st.uniform_range(0.25, 0.45)
        decay = st.uniform_range(0.58, 0.74) if regime == 1 else 1.0
        sparsity = st.uniform_range(0.18, 0.38) if regime == 2 else 1.0
        shift_frac = st.uniform_range(0.25, 0.50) if regime == 3 else 1.0
        params = {
            "regime": regime,
            "n_arms": n_arms,
            "budget": budget,
            "noise": round(noise, 4),
            "decay": round(decay, 4),
            "sparsity": round(sparsity, 4),
            "shift_frac": round(shift_frac, 4),
        }
        return TaskFamily(0, stratum, family_idx, fkey, params)

    if stratum == "T5_binpack":
        n_items = 26 + st.randrange(15)  # 26..40 items
        lo = st.uniform_range(0.08, 0.22)
        hi = st.uniform_range(0.45, 0.72)
        burst_p = st.uniform_range(0.12, 0.35)
        burst_lo = st.uniform_range(0.55, 0.72)
        burst_hi = st.uniform_range(0.75, 0.94)
        params = {
            "n_items": n_items,
            "lo": round(lo, 4),
            "hi": round(hi, 4),
            "burst_p": round(burst_p, 4),
            "burst_lo": round(burst_lo, 4),
            "burst_hi": round(burst_hi, 4),
        }
        return TaskFamily(1, stratum, family_idx, fkey, params)

    if stratum == "T6_dispatch":
        n_jobs = 14 + st.randrange(9)   # 14..22 jobs
        p_lo = st.uniform_range(1.0, 2.5)
        p_hi = st.uniform_range(16.0, 32.0)
        w_lo = st.uniform_range(0.5, 1.5)
        w_hi = st.uniform_range(8.0, 18.0)
        due_lo = st.uniform_range(0.05, 0.18)
        due_hi = st.uniform_range(0.28, 0.50)
        params = {
            "n_jobs": n_jobs,
            "p_lo": round(p_lo, 4),
            "p_hi": round(p_hi, 4),
            "w_lo": round(w_lo, 4),
            "w_hi": round(w_hi, 4),
            "due_lo": round(due_lo, 4),
            "due_hi": round(due_hi, 4),
        }
        return TaskFamily(2, stratum, family_idx, fkey, params)

    if stratum == "T7_knapsack":
        n_items = 24 + st.randrange(13)  # 24..36 items
        cap_ratio = st.uniform_range(0.22, 0.40)
        val_spread = st.uniform_range(1.5, 4.0)
        params = {
            "n_items": n_items,
            "cap_ratio": round(cap_ratio, 4),
            "val_spread": round(val_spread, 4),
        }
        return TaskFamily(3, stratum, family_idx, fkey, params)

    raise ValueError(f"Unknown stratum: {stratum}")


# ------------------------------------------------------------------ Precomputed Instances (Fast & Exact CRN)
def make_instance(fam: TaskFamily, split: str, inst_idx: int) -> Dict[str, Any]:
    """Generate a deterministic, immutable task instance (exact CRN across all compared programs)."""
    ikey = hkey(fam.family_key, "inst", split, inst_idx)
    st = Stream64(ikey)
    p = fam.params

    if fam.domain_class == 0:
        n = p["n_arms"]
        B = p["budget"]
        regime = p["regime"]
        # Base low-quality arms
        q = [st.uniform_range(0.10, 0.34) for _ in range(n)]
        # Place tempting early decoys at low indices (so greedy lock-in is genuinely costly)
        # while hiding true peaks at random later indices.
        q[0] = st.uniform_range(0.52, 0.62)
        if n > 2:
            q[1] = st.uniform_range(0.46, 0.56)
        rest = list(range(2, n))
        st.shuffle(rest)
        n_best = 1 if regime in (0, 2) else 2
        for j in range(min(n_best, len(rest))):
            q[rest[j]] = st.uniform_range(0.86, 0.96)
        if len(rest) > n_best:
            q[rest[n_best]] = st.uniform_range(0.62, 0.72)

        q_after = list(q)
        shift_step = B + 1
        if regime == 3:
            shift_step = max(4, int(B * p["shift_frac"]))
            q_after[0] = st.uniform_range(0.12, 0.24)
            q_after[rest[0]] = st.uniform_range(0.14, 0.28)
            latent = rest[-1]
            q_after[latent] = st.uniform_range(0.90, 0.98)

        # Reference optimal & baseline scale
        if regime == 1:
            dec = p["decay"]
            rem = list(q)
            opt_cum = 0.0
            for _ in range(B):
                bi = max(range(n), key=lambda i: rem[i])
                opt_cum += rem[bi]
                rem[bi] *= dec
            opt_ref = opt_cum / B
        elif regime == 3:
            opt_ref = (shift_step * max(q) + (B - shift_step) * max(q_after)) / B
        else:
            opt_ref = max(q)

        noise = p["noise"]
        dec = p["decay"]
        sparsity = p["sparsity"]
        obs_pre = []
        obs_post = []
        for arm in range(n):
            row_pre = []
            row_post = []
            for k in range(B):
                h = h2(hkey(ikey, "pull", arm), k)
                u_n = u01(h)
                u_o = u01(h2(h, 7))
                if regime == 1:
                    eff_q = q[arm] * (dec ** k)
                    prob = min(1.0, max(0.0, eff_q + (2.0 * u_n - 1.0) * noise * 0.25))
                    row_pre.append(1.0 if u_o < prob else 0.0)
                elif regime == 2:
                    prob = min(1.0, max(0.0, q[arm] + (2.0 * u_n - 1.0) * noise * 0.25)) * sparsity
                    row_pre.append(1.0 if u_o < prob else 0.0)
                elif regime == 3:
                    p1 = min(1.0, max(0.0, q[arm] + (2.0 * u_n - 1.0) * noise * 0.28))
                    p2 = min(1.0, max(0.0, q_after[arm] + (2.0 * u_n - 1.0) * noise * 0.28))
                    row_pre.append(1.0 if u_o < p1 else 0.0)
                    row_post.append(1.0 if u_o < p2 else 0.0)
                else:
                    prob = min(1.0, max(0.0, q[arm] + (2.0 * u_n - 1.0) * noise * 0.28))
                    row_pre.append(1.0 if u_o < prob else 0.0)
            obs_pre.append(row_pre)
            if regime == 3:
                obs_post.append(row_post)

        u_steps = []
        z_steps = []
        st_step = Stream64(h2(ikey, 0x517CC1B7))
        for _ in range(B + 1):
            u_steps.append([st_step.uniform() for _ in range(n)])
            z_steps.append([st_step.bell_z() for _ in range(n)])

        return {
            "cls": 0,
            "ikey": ikey,
            "regime": regime,
            "n": n,
            "B": B,
            "q": q,
            "q_after": q_after,
            "decay": dec,
            "shift_step": shift_step,
            "opt_ref": max(1e-9, opt_ref),
            "obs_pre": obs_pre,
            "obs_post": obs_post,
            "u_steps": u_steps,
            "z_steps": z_steps,
        }

    if fam.domain_class == 1:
        B = p["n_items"]
        items = []
        for _ in range(B):
            x = st.uniform_range(p["lo"], p["hi"])
            if st.uniform() < p["burst_p"]:
                x = st.uniform_range(p["burst_lo"], p["burst_hi"])
            sz = max(1, min(99, int(math.floor(100.0 * x + 0.5))))
            items.append(sz)
        lb_bins = max(1, (sum(items) + 99) // 100)
        st_u = Stream64(h2(ikey, 0xB14AC1))
        u_steps = [[st_u.uniform() for _ in range(34)] for _ in range(B)]
        return {
            "cls": 1,
            "ikey": ikey,
            "B": B,
            "items": items,
            "lb_bins": lb_bins,
            "u_steps": u_steps,
        }

    if fam.domain_class == 2:
        n = p["n_jobs"]
        prs = []
        wts = []
        for _ in range(n):
            pr = st.uniform_range(p["p_lo"], p["p_hi"])
            wt = st.uniform_range(p["w_lo"], p["w_hi"])
            # Create negative correlation in ~35% of jobs (heavy slow traps vs light urgent fast jobs)
            if st.uniform() < 0.35:
                pr = st.uniform_range(p["p_hi"] * 0.7, p["p_hi"])
                wt = st.uniform_range(p["w_hi"] * 0.75, p["w_hi"])
            prs.append(pr)
            wts.append(wt)
        P = sum(prs)
        W = sum(wts)
        dus = [P * st.uniform_range(p["due_lo"], p["due_hi"]) for _ in range(n)]
        st_u = Stream64(h2(ikey, 0xD15A7C))
        u_steps = [[st_u.uniform() for _ in range(n)] for _ in range(n)]
        return {
            "cls": 2,
            "ikey": ikey,
            "n": n,
            "B": n,
            "prs": prs,
            "wts": wts,
            "dus": dus,
            "P": P,
            "W": W,
            "u_steps": u_steps,
        }

    if fam.domain_class == 3:
        B = p["n_items"]
        costs = []
        vals = []
        for _ in range(B):
            c = st.uniform_range(0.4, 2.2)
            dens = st.uniform_range(0.3, 0.3 + p["val_spread"])
            if st.uniform() < 0.25:
                dens *= st.uniform_range(1.4, 2.2)
            costs.append(c)
            vals.append(c * dens)
        cap = sum(costs) * p["cap_ratio"]
        order = sorted(range(B), key=lambda i: vals[i] / costs[i], reverse=True)
        rem = cap
        opt_val = 0.0
        for i in order:
            if rem <= 1e-12:
                break
            take = min(rem, costs[i])
            opt_val += vals[i] * (take / costs[i])
            rem -= take
        st_u = Stream64(h2(ikey, 0xA4A95A))
        u_steps = [[st_u.uniform(), st_u.uniform()] for _ in range(B)]
        return {
            "cls": 3,
            "ikey": ikey,
            "B": B,
            "costs": costs,
            "vals": vals,
            "cap": cap,
            "opt_val": max(1e-9, opt_val),
            "u_steps": u_steps,
        }

    raise ValueError(f"Unknown domain class: {fam.domain_class}")


def make_suite(fam: TaskFamily, split: str, count: int) -> List[Dict[str, Any]]:
    return [make_instance(fam, split, i) for i in range(count)]


# ------------------------------------------------------------------ Unified Exact Scoring (Optimized)
def score_compiled_on_instance(
    fn_s, fn_f, inst: Dict[str, Any], needs_ts_s: bool = True, needs_ts_f: bool = True
) -> Tuple[float, Dict[str, float]]:
    cls = inst["cls"]
    _sqrt = math.sqrt

    if cls == 0:
        n = inst["n"]
        B = inst["B"]
        regime = inst["regime"]
        q = inst["q"]
        q_after = inst["q_after"]
        dec = inst["decay"]
        shift_step = inst["shift_step"]
        obs_pre = inst["obs_pre"]
        obs_post = inst["obs_post"]
        u_steps = inst["u_steps"]
        z_steps = inst["z_steps"]

        pulls = [0] * n
        pulls_f = [0.0] * n
        wins = [0.0] * n
        m = [0.5] * n
        sd = [0.5] * n
        ts_sd = [_sqrt(0.25 / 3.0)] * n
        B_col = [float(B)] * n
        n_col = [float(n)] * n
        cum_quality = 0.0
        inv_B = 1.0 / B

        for step in range(B):
            if needs_ts_s:
                zs = z_steps[step]
                ts = [
                    0.0 if (v := m[i] + ts_sd[i] * zs[i]) < 0.0 else (1.0 if v > 1.0 else v)
                    for i in range(n)
                ]
            else:
                ts = m
            t_col = [(step + 1) * inv_B] * n
            r_col = [(B - step) * inv_B] * n
            cols = (m, pulls_f, wins, t_col, r_col, B_col, n_col, u_steps[step], ts, sd)
            sv = fn_s(cols, n)
            arm = 0
            best_s = sv[0]
            for j in range(1, n):
                if sv[j] > best_s:
                    best_s = sv[j]
                    arm = j
            k = pulls[arm]
            if regime == 3 and step >= shift_step:
                o = obs_post[arm][k]
                cum_quality += q_after[arm]
            else:
                o = obs_pre[arm][k]
                if regime == 1:
                    cum_quality += q[arm] * (dec ** k)
                else:
                    cum_quality += q[arm]
            nk = k + 1
            pulls[arm] = nk
            pulls_f[arm] = float(nk)
            nw = wins[arm] + o
            wins[arm] = nw
            nm = (nw + 1.0) / (nk + 2.0)
            m[arm] = nm
            var_m = nm * (1.0 - nm)
            sd[arm] = _sqrt(var_m / (nk + 1.0))
            ts_sd[arm] = _sqrt(var_m / (nk + 3.0))

        if regime in (1, 3):
            score = (cum_quality * inv_B) / inst["opt_ref"]
            distinct = sum(1 for x in pulls if x > 0)
            return min(1.0, max(0.0, score)), {"distinct_frac": distinct / n, "coverage_fail": 0.0}
        else:
            if needs_ts_f:
                zs = z_steps[B]
                ts = [
                    0.0 if (v := m[i] + ts_sd[i] * zs[i]) < 0.0 else (1.0 if v > 1.0 else v)
                    for i in range(n)
                ]
            else:
                ts = m
            cols = (m, pulls_f, wins, [1.0] * n, [0.0] * n, B_col, n_col, u_steps[B], ts, sd)
            fv = fn_f(cols, n)
            choice = -1
            best_key = (-1e300, -1, 0)
            for j in range(n):
                if pulls[j] > 0:
                    key = (fv[j], pulls[j], -j)
                    if key > best_key:
                        best_key = key
                        choice = j
            if choice < 0:
                choice = 0
            best_arm = max(range(n), key=lambda i: q[i])
            cov_fail = 1.0 if pulls[best_arm] == 0 else 0.0
            score = q[choice] / inst["opt_ref"]
            return min(1.0, max(0.0, score)), {"distinct_frac": sum(1 for x in pulls if x > 0) / n, "coverage_fail": cov_fail}

    if cls == 1:
        B = inst["B"]
        items = inst["items"]
        u_steps = inst["u_steps"]
        fills: List[int] = []
        counts: List[int] = []
        inv_B = 1.0 / B
        for step in range(B):
            x = items[step]
            cand_idx: List[int] = []
            for bi, fl in enumerate(fills):
                if fl + x <= 100:
                    cand_idx.append(bi)
                    if len(cand_idx) >= 32:
                        break
            has_new = len(fills) < 128
            k = len(cand_idx) + (1 if has_new else 0)
            m = []
            p_col = []
            w_col = []
            sd_col = []
            for bi in cand_idx:
                fl = fills[bi]
                m.append((100 - fl - x) * 0.01)
                p_col.append(float(counts[bi]))
                w_col.append(fl * 0.01)
                sd_col.append(0.0)
            if has_new:
                m.append((100 - x) * 0.01)
                p_col.append(0.0)
                w_col.append(0.0)
                sd_col.append(1.0)
            t_col = [(step + 1) * inv_B] * k
            r_col = [(B - step) * inv_B] * k
            B_col = [float(B)] * k
            n_col = [float(len(fills))] * k
            ts_col = [x * 0.01] * k
            u_col = u_steps[step][:k]
            cols = (m, p_col, w_col, t_col, r_col, B_col, n_col, u_col, ts_col, sd_col)
            sv = fn_s(cols, k)
            pick = 0
            best_s = sv[0]
            for j in range(1, k):
                if sv[j] > best_s:
                    best_s = sv[j]
                    pick = j
            if has_new and pick == len(cand_idx):
                fills.append(x)
                counts.append(1)
            else:
                bi = cand_idx[pick]
                fills[bi] += x
                counts[bi] += 1
        score = inst["lb_bins"] / max(1, len(fills))
        return min(1.0, max(0.0, score)), {"bins_opened": float(len(fills))}

    if cls == 2:
        n = inst["n"]
        prs = inst["prs"]
        wts = inst["wts"]
        dus = inst["dus"]
        P = inst["P"]
        W = inst["W"]
        inv_P = 1.0 / P
        u_steps = inst["u_steps"]
        waiting = list(range(n))
        rem_p = P
        now = 0.0
        tardiness = 0.0
        for step in range(n):
            k = len(waiting)
            m = [wts[j] for j in waiting]
            p_col = [prs[j] for j in waiting]
            w_col = [dus[j] * inv_P for j in waiting]
            t_col = [now * inv_P] * k
            r_col = [(dus[j] - now - prs[j]) * inv_P for j in waiting]
            B_col = [P] * k
            n_col = [float(k)] * k
            u_col = [u_steps[step][j] for j in waiting]
            ts_col = [wts[j] / prs[j] for j in waiting]
            sd_col = [rem_p / k] * k
            cols = (m, p_col, w_col, t_col, r_col, B_col, n_col, u_col, ts_col, sd_col)
            sv = fn_s(cols, k)
            pick = 0
            best_s = sv[0]
            for idx in range(1, k):
                if sv[idx] > best_s:
                    best_s = sv[idx]
                    pick = idx
            job = waiting.pop(pick)
            now += prs[job]
            rem_p -= prs[job]
            if now > dus[job]:
                tardiness += wts[job] * (now - dus[job])
        # Normalized exponential tardiness score in (0, 1]: sensitive across tight schedules
        score = math.exp(-2.0 * tardiness / (W * P))
        return min(1.0, max(0.0, score)), {"tardiness_ratio": tardiness / (W * P)}

    if cls == 3:
        B = inst["B"]
        costs = inst["costs"]
        vals = inst["vals"]
        cap = inst["cap"]
        inv_cap = 1.0 / cap
        inv_B = 1.0 / B
        u_steps = inst["u_steps"]
        rem = cap
        total_v = 0.0
        accepted = 0
        dens_sum = 0.0
        for step in range(B):
            c = costs[step]
            v = vals[step]
            d = v / c
            dens_sum += d
            mean_d = dens_sum / (step + 1)
            if c > rem + 1e-12:
                continue
            rem_f = rem * inv_cap
            after_f = (rem - c) * inv_cap
            t_f = (step + 1) * inv_B
            r_f = (B - step) * inv_B
            cols = (
                [0.0, v],
                [0.0, c * inv_cap],
                [rem_f, after_f],
                [t_f, t_f],
                [r_f, r_f],
                [cap, cap],
                [float(accepted), float(accepted)],
                u_steps[step],
                [mean_d, d],
                [0.0, 1.0],
            )
            sv = fn_s(cols, 2)
            if sv[1] > sv[0]:
                rem -= c
                total_v += v
                accepted += 1
        score = total_v / inst["opt_val"]
        return min(1.0, max(0.0, score)), {"accepted_frac": accepted * inv_B}

    raise ValueError(f"Unknown domain class: {cls}")


def evaluate_program(prog: Dict[str, Any], suite: List[Dict[str, Any]], ledger=None) -> Tuple[float, List[float], Dict[str, float]]:
    """Evaluate a DSL program on a task suite, charging ComputeLedger if supplied."""
    macros = prog.get("macros", {})
    fn_s = compile_expr(prog["S"], macros)
    fn_f = compile_expr(prog["F"], macros)
    exp_s = expand_macros(prog["S"], macros)
    exp_f = expand_macros(prog["F"], macros)
    needs_ts_s = _expr_uses_feature(exp_s, "ts")
    needs_ts_f = _expr_uses_feature(exp_f, "ts")
    scores = []
    cov_fails = 0.0
    for inst in suite:
        if ledger is not None:
            ledger.charge(1, inst["B"])
        sc, dg = score_compiled_on_instance(fn_s, fn_f, inst, needs_ts_s, needs_ts_f)
        scores.append(sc)
        cov_fails += dg.get("coverage_fail", 0.0)
    mean_sc = sum(scores) / len(scores) if scores else 0.0
    return mean_sc, scores, {"coverage_fail_rate": cov_fails / max(1, len(scores))}
