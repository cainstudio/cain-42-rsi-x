# Scoring specification (enough to re-implement without reading the engine)

All arithmetic is IEEE-754 binary64. `mix` is the splitmix64 finaliser. `H(a,b) = mix((a XOR b) + 0x9E3779B97F4A7C15 mod 2^64)`, `H(a,b,c) = H(H(a,b),c)`, and so on. `U(h) = (h >> 11) / 2^53`. A stream with key k yields `k += 0x9E3779B97F4A7C15; U(mix(k))`.

**Bandit families (cls 0).** Stream key H(key, 11, family id). Arm qualities q_i = lo0 + (lo1−lo0)·u for all n arms. Partial Fisher–Yates picks nbest arms (q = b0 + (b1−b0)u) and nmed arms (q = max(q, m0 + (m1−m0)u)). For B steps the solver pulls the first arm with maximal S. Pull k (0-based) of arm i uses h = H(H(key,22,seed), 2, i, k): p = clip(q_i + (2U(h)−1)·noise·0.3), u2 = U(H(h,7)).
Reward type 0: u2 < p. Type 1 (graded): clip(q_i + (2·u2−1)·scale). Type 2 (sparse): u2 < p·scale. Type 3 (wearing): u2 < p·scale^k (repeated multiplication). Final choice: maximal F over pulled arms, ties by pulls, then lowest index. Score q_choice / q_best. Objective 1: mean quality of pulled arms / q_best.

Slots: m = (w+1)/(p+2), p pulls, w reward sum, t = step+1, r = B−step, B, n, u = U(H(rk,1,step,i)), sd = sqrt(m(1−m)/(p+1)), ts = clip(m + sqrt(m(1−m)/(p+3))·z) with z = (sum of the four 16-bit fields of H(rk,3,step,i)·2^-16 − 2)·sqrt(3), rk = H(key,22,seed).

Bandit arms are never masked; a pulled arm can be pulled again.

**Online bin packing (cls 1).** One stream with key H(key, 11, family id, seed). For item t = 0..B−1: draw x = lo0 + (lo1−lo0)·u; then draw u' and, if u' < scale, draw u'' and replace x by b0 + (b1−b0)·u''. Round: x = floor(100x + 0.5), at least 1. Bin capacity is 100. Candidates are the open bins that can still hold x, in opening order (at most 127 of them), then one new bin (if fewer than 256 bins are open). S scores every candidate; the first maximal one gets the item.
Slots per candidate: m = (100 − fill − x)/100, p = items already in the bin, w = fill/100, sd = 1 for the new bin and 0 otherwise (for the new bin fill = 0, p = 0). Shared slots: t = item number from 1, r = B − t(0-based), B, n = open bins, ts = x/100. u = U(H(key, 1, t(0-based), candidate position)), where key is the instance key. Score = ceil(sum of x / 100) / bins opened. F is not used.

**Single-machine weighted tardiness (cls 2).** One stream with key H(key, 11, family id, seed). For each of n jobs draw processing time pr = lo0 + (lo1−lo0)·u, then weight wt = b0 + (b1−b0)·u. P = Σpr, W = Σwt. After all jobs, draw due dates du = P·(m0 + (m1−m0)·u) in job order. While jobs remain, S scores every waiting job (in original order) and the first maximal one runs next.
Slots per job: m = wt, p = pr, w = du, r = du − now − pr, ts = wt/pr. Shared slots: t = now, B = P, n = waiting jobs, sd = (remaining processing time)/(waiting jobs). u = U(H(key, 1, waiting jobs, original job index)). Tardiness Σ wt·max(0, completion − du). Score = 1 − tardiness/(W·P). F is not used.

**Operators.** sqrt|x|, log(1+|x|) (atanh series in SPEC order, see `lg`), neg, inv (0 if |x| ≤ 1e-9), add, sub, mul, div (x if |y| ≤ 1e-9), min, max, ifpos(x,y,z) = y if x > 0 else z. Non-finite results become 0. Programs: at most 40 nodes, depth 8.

**Declared differences from the historical `core11` oracle:** random numbers are counter-based instead of Mersenne Twister streams; `ts` is a clipped bell-shaped posterior draw with the exact posterior mean and sd instead of a Beta draw. Fidelity: 20 of 20 domain × program cells agree within |z| < 1.3.

**Limits of the independent implementation.** `indep19.py` was written by the same author (an AI system) as the engine. It shares no code, but it could share a misunderstanding. It covers scoring, not the search; the search is reproduced by re-running the engine.
