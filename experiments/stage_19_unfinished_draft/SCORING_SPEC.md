# CAIN-42 Stage 19 Exact Scoring & PRNG Specification

This document specifies every mathematical operation required to re-implement the Stage 19 PRNG, expression DSL, and all four algorithmic domains **from scratch** without importing any campaign code (`experiments/stage_19/src/`). All arithmetic is IEEE-754 binary64.

## 1. Deterministic Counter PRNG (SplitMix64)

Unsigned 64-bit arithmetic wraps modulo $2^{64}$ (`MASK64 = 0xFFFFFFFFFFFFFFFF`, `GAMMA = 0x9E3779B97F4A7C15`):

- `mix64(z)`:
  1. `z = z & MASK64`
  2. `z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64`
  3. `z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64`
  4. return `(z ^ (z >> 31)) & MASK64`
- `h2(a, b) = mix64(((a ^ b) + GAMMA) & MASK64)`
- `hkey(*parts)`: start `acc = 0x243F6A8885A308D3`. For each `p` in `parts`: if `isinstance(p, int)` then `v = p & MASK64`, else `v = int.from_bytes(sha256(str(p).encode('utf-8')).digest()[:8], 'big')`; update `acc = h2(acc, v)`.
- `u01(h) = ((h & MASK64) >> 11) * (1.0 / 2**53)`.
- `Stream64(key)`: initializes `state = key & MASK64`.
  - `next_u64()`: `state = (state + GAMMA) & MASK64; return mix64(state)`.
  - `uniform()`: `(next_u64() >> 11) * (1.0 / 2**53)`.
  - `uniform_range(lo, hi)`: `lo + (hi - lo) * uniform()`.
  - `randrange(n)`: `next_u64() % n`.
  - `shuffle(lst)`: Fisher-Yates for `i = len(lst)-1` down to `1`: `j = randrange(i + 1)`, swap `lst[i], lst[j]`.
  - `bell_z()`: `h = next_u64()`, sum the four 16-bit fields `(h & 0xFFFF)`, `((h>>16)&0xFFFF)`, `((h>>32)&0xFFFF)`, `((h>>48)&0xFFFF)`, divide by `65536.0`, subtract `2.0`, multiply by `1.7320508075688772`.

## 2. Sandboxed Expression DSL

Every program is `{"S": expr, "F": expr, "macros": {name: expr}}` with expanded node count $\le 32$ and depth $\le 7$.
Ten candidate feature columns (length $K$): `("m", "p", "w", "t", "r", "B", "n", "u", "ts", "sd")`.

Operators (evaluated elementwise; non-finite outputs replaced with `0.0`):
- `("c", float)` → constant vector `[v] * K`
- `("f", name)` → feature column
- `("M", name)` → recursive expansion of `macros[name]` (must be acyclic)
- Unary: `sqrt(x) = sqrt(|x|)`, `log(x) = log1p(|x|)`, `neg(x) = -x`, `inv(x) = 1/x if |x| > 1e-9 else 0.0`, `tanh(x) = math.tanh(x)` (`±1.0` if `|x| >= 50`)
- Binary: `add`, `sub`, `mul`, `div(x,y) = x/y if |y| > 1e-9 else x`, `min`, `max`
- Ternary: `ifpos(a, b, c) = b if a > 0.0 else c`

Start baseline program `S0` across all domains: `S = ["f", "m"]`, `F = ["f", "m"]`, `macros = {}`.

## 3. Family Generation & Exact Instance Scoring (4 Domains)

Family key: `fkey = hkey(salt, "family", stratum, family_idx)`, `st = Stream64(fkey)`.
Instance key: `ikey = hkey(fkey, "inst", split, inst_idx)`, `st = Stream64(ikey)`.

### Class 0 — Multi-Regime Bandits (`DEV`, `T1_near`, `T2_large_arms`, `T3_tight_budget`, `T4_hard_regime`)
- Parameters drawn in exact order: `n_arms`, `budget`, `noise`, `decay` (if `regime==1` else `1.0`), `sparsity` (if `regime==2` else `1.0`), `shift_frac` (if `regime==3` else `1.0`), rounded to 4 decimals.
- Instance draw order: `n` base qualities `U(0.10, 0.34)`; overwrite `q[0] = U(0.52, 0.62)`; if `n > 2`, `q[1] = U(0.46, 0.56)`; shuffle `rest = [2..n-1]`; for `j < min(n_best, len(rest))` (`n_best=1` if `regime in (0,2)` else `2`), `q[rest[j]] = U(0.86, 0.96)`; if `len(rest) > n_best`, `q[rest[n_best]] = U(0.62, 0.72)`.
- If `regime == 3`: `shift_step = max(4, int(B * shift_frac))`, copy `q_after = list(q)`, overwrite `q_after[0] = U(0.12, 0.24)`, `q_after[rest[0]] = U(0.14, 0.28)`, `q_after[rest[-1]] = U(0.90, 0.98)`.
- Per-arm observation `k = 0..B-1`: `h = h2(hkey(ikey, "pull", arm), k)`, `u_n = u01(h)`, `u_o = u01(h2(h, 7))`.
  - Regime 0: `prob = clip(q[arm] + (2*u_n - 1)*noise*0.28, 0, 1)`, obs = `1.0 if u_o < prob else 0.0`.
  - Regime 1 (wearing): `prob = clip(q[arm]*decay^k + (2*u_n - 1)*noise*0.25, 0, 1)`, obs = `1.0 if u_o < prob else 0.0`.
  - Regime 2 (sparse): `prob = clip(q[arm] + (2*u_n - 1)*noise*0.25, 0, 1) * sparsity`, obs = `1.0 if u_o < prob else 0.0`.
  - Regime 3 (non-stationary): `p1`/`p2` using `q`/`q_after` with `noise*0.28`.
- Step stream `Stream64(h2(ikey, 0x517CC1B7))` draws for `step = 0..B`: `n` uniforms `u_steps[step]`, then `n` `bell_z()` draws `z_steps[step]`.
- Features at `step`: `m_i = (w_i+1)/(p_i+2)`, `sd_i = sqrt(m_i(1-m_i)/(p_i+1))`, `ts_i = clip(m_i + sqrt(m_i(1-m_i)/(p_i+3))*z_i, 0, 1)`, `t = (step+1)/B`, `r = (B-step)/B`, `B = float(B)`, `n = float(n)`. First argmax of `S` is pulled.
- Score: for regimes `1, 3`, `(sum_t q_eff(arm_t)/B) / opt_ref`; for regimes `0, 2`, evaluate `F` at `step=B` (`t=1, r=0`), pick pulled arm maximizing `(F_j, pulls_j, -j)`, score `q[choice] / max(q)`.

### Class 1 — Online Bin Packing (`T5_binpack`, Unseen Far Transfer)
- Items `0..B-1`: draw `x = U(lo, hi)`; if `U(0,1) < burst_p` draw `x = U(burst_lo, burst_hi)`; `sz = clamp(floor(100*x + 0.5), 1, 99)`. `lb_bins = max(1, (sum(items)+99)//100)`.
- `u_steps` from `Stream64(h2(ikey, 0xB14AC1))`: `B` rows of `34` uniforms.
- Candidates: up to 32 open bins with `fill + x <= 100` (in opening order), plus 1 new bin (if `< 128` open).
- Slots: `m = (100 - fill - x)*0.01`, `p = counts`, `w = fill*0.01`, `t = (step+1)/B`, `r = (B-step)/B`, `B`, `n = open_bins`, `u = u_steps[step][:k]`, `ts = x*0.01`, `sd = 1.0` for new bin else `0.0`.
- Score: `clamp(lb_bins / max(1, len(fills)), 0, 1)`.

### Class 2 — Single-Machine Weighted Tardiness Scheduling (`T6_dispatch`, Unseen Far Transfer)
- For each of `n` jobs: `pr = U(p_lo, p_hi)`, `wt = U(w_lo, w_hi)`; if `U(0,1) < 0.35`: `pr = U(0.7*p_hi, p_hi)`, `wt = U(0.75*w_hi, w_hi)`. `P = sum(prs)`, `W = sum(wts)`. Then `n` due dates `du = P * U(due_lo, due_hi)`.
- `u_steps` from `Stream64(h2(ikey, 0xD15A7C))`: `n` rows of `n` uniforms.
- At each step over waiting jobs: `m = wt`, `p = pr`, `w = du/P`, `t = now/P`, `r = (du - now - pr)/P`, `B = P`, `n = waiting_count`, `u = u_steps[step][job_idx]`, `ts = wt/pr`, `sd = rem_p/waiting_count`.
- Score: `exp(-2.0 * sum(wt_j * max(0, C_j - du_j)) / (W * P))`.

### Class 3 — Online Stochastic Knapsack Admission (`T7_knapsack`, Unseen Far Transfer)
- For each of `B` items: `c = U(0.4, 2.2)`, `dens = U(0.3, 0.3 + val_spread)`; if `U(0,1) < 0.25`: `dens *= U(1.4, 2.2)`; `v = c * dens`. `cap = sum(costs) * cap_ratio`. `opt_val` = exact offline fractional knapsack upper bound.
- `u_steps` from `Stream64(h2(ikey, 0xA4A95A))`: `B` rows of 2 uniforms.
- When `c <= rem + 1e-12`, two candidates `[reject, accept]` with `m=[0, v]`, `p=[0, c/cap]`, `w=[rem/cap, (rem-c)/cap]`, `t=[(step+1)/B]*2`, `r=[(B-step)/B]*2`, `B=[cap]*2`, `n=[accepted]*2`, `u=u_steps[step]`, `ts=[mean_d_seen, v/c]`, `sd=[0, 1]`. Accept iff `S[1] > S[0]`.
- Score: `clamp(total_v / opt_val, 0, 1)`.

## 4. Synthetic Zero-Leakage Probes & Novelty Rule

- 24 fixed synthetic probes generated from `Stream64(hkey("S19-SYNTHETIC-PROBES-V1"))` (16 8-choice + 8 2-choice matrices; zero dependency on task salts).
- A program qualifies as a genuine CAIN invention iff:
  1. Behavioral distance on S-selection probes $\ge 3/24 = 0.125$ from ALL 8 human reference heuristics (`m`, `ts`, `ucb1`, `m+sd`, `-m`, `ts`, `-w`, `u`) and from prior ancestor programs;
  2. Zero dead-code macro introns (replacing any referenced macro with `0.0`, `1.0`, or `-1.0` changes probe behavior);
  3. Zero trivial syntactic padding (`add(x,0)`, `mul(x,1)`, `sub(x,x)`, constant `ifpos`);
  4. Expanded AST size $\ge 3$ nodes.
