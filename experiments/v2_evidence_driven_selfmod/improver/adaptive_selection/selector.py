"""Adaptive selection: UCB bandit over operator families + acceptance bookkeeping.

v2: supports cross-generation inheritance (serialize/merge) so operator credit
compounds instead of resetting each generation.
"""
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

    def to_dict(self) -> Dict[str, Any]:
        return {"c": self.c, "counts": dict(self.counts), "rewards": dict(self.rewards), "total": self.total}

    @classmethod
    def from_dict(cls, d: Dict[str, Any], policy: Dict[str,Any]) -> "AdaptiveSelector":
        s = cls(policy)
        s.c = float(d.get("c", s.c))
        s.counts = {k: int(v) for k, v in (d.get("counts") or {}).items()}
        s.rewards = {k: float(v) for k, v in (d.get("rewards") or {}).items()}
        s.total = int(d.get("total", sum(s.counts.values())))
        return s

    def merge_inherited(self, prior: Dict[str, Any], decay: float = 0.5):
        """Merge prior-generation stats with decay so old evidence informs but doesn't dominate."""
        if not prior:
            return
        for k, n in (prior.get("counts") or {}).items():
            n = int(n)
            r = float((prior.get("rewards") or {}).get(k, 0.0))
            if n <= 0:
                continue
            self.counts[k] = self.counts.get(k, 0) + max(1, int(round(n * decay)))
            self.rewards[k] = self.rewards.get(k, 0.0) + r * decay
        self.total = sum(self.counts.values())
