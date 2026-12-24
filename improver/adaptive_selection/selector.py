"""Adaptive selection: UCB bandit over operator families + acceptance bookkeeping."""
from __future__ import annotations
import math
from typing import Dict, Any

class AdaptiveSelector:
    def __init__(self, policy: Dict[str,Any]):
        self.c = float(policy.get("selection_ucb_c", 0.5))
        self.counts: Dict[str,int] = {}
        self.rewards: Dict[str,float] = {}
        self.total = 0

    def observe(self, origin: str, reward: float):
        if type(reward) not in (int, float) or not -1 <= reward <= 1:
            raise ValueError("invalid bounded selector reward")
        origin = origin or "unknown"
        self.counts[origin] = self.counts.get(origin, 0) + 1
        self.rewards[origin] = self.rewards.get(origin, 0.0) + float(reward)
        self.total += 1

    def score(self, origin: str) -> float:
        n = self.counts.get(origin, 0)
        if n == 0: return 1e9
        mean = self.rewards[origin] / n
        return mean + self.c * math.sqrt(math.log(max(1,self.total)) / n)

    def stats(self) -> Dict[str,Any]:
        return {k: {"n": self.counts[k], "mean_reward": self.rewards[k]/self.counts[k],
                    "ucb": self.score(k)} for k in self.counts}
