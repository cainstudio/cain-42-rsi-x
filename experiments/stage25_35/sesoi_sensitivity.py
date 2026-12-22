#!/usr/bin/env python3
"""How the required sample size moves with the uncertain pilot SD. Selects no threshold."""
import math
from statistics import NormalDist

N = 10
REPORTED = 0.054199  # population formula (divides by n), as published in Stage 25.33
SD = REPORTED * math.sqrt(N / (N - 1))  # sample SD of the same ten differences
CHI2_9 = (2.700389, 19.022768)  # 2.5% and 97.5% quantiles of chi-square with 9 df
lo, hi = SD * math.sqrt((N - 1) / CHI2_9[1]), SD * math.sqrt((N - 1) / CHI2_9[0])
z = NormalDist().inv_cdf(1 - 0.05 / 3 / 2) + NormalDist().inv_cdf(0.8)
print(f"reported SD {REPORTED}, sample SD {SD:.6f}, 95% interval if normal: [{lo:.4f}, {hi:.4f}]")
for d in (0.01, 0.02, 0.03, 0.05):
    print(f"| {d} | " + " | ".join(str(math.ceil((z * s / d) ** 2)) for s in (lo, SD, hi)) + " |")
