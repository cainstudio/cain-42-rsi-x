"""Deterministic 64-bit SplitMix64 counter PRNG (zero platform/stdlib RNG drift).

Exact mathematical specification mirrored in SCORING_SPEC.md so any independent
implementation in Python, C, or Rust produces bit-identical random draws.
"""
from __future__ import annotations

import hashlib

MASK64 = 0xFFFFFFFFFFFFFFFF
GAMMA = 0x9E3779B97F4A7C15
INV_2_53 = 1.0 / (1 << 53)


def mix64(z: int) -> int:
    z &= MASK64
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
    return (z ^ (z >> 31)) & MASK64


def h2(a: int, b: int) -> int:
    return mix64(((a ^ b) + GAMMA) & MASK64)


def hkey(*parts) -> int:
    """Hash arbitrary ints/strings into a deterministic 64-bit unsigned key."""
    acc = 0x243F6A8885A308D3
    for p in parts:
        if isinstance(p, int):
            v = p & MASK64
        else:
            digest = hashlib.sha256(str(p).encode("utf-8")).digest()
            v = int.from_bytes(digest[:8], "big")
        acc = h2(acc, v)
    return acc


def u01(h: int) -> float:
    """Convert 64-bit integer to IEEE-754 binary64 uniform in [0, 1)."""
    return ((h & MASK64) >> 11) * INV_2_53


class Stream64:
    """Lightweight deterministic SplitMix64 stream."""

    __slots__ = ("state",)

    def __init__(self, key: int):
        self.state = key & MASK64

    def next_u64(self) -> int:
        self.state = (self.state + GAMMA) & MASK64
        return mix64(self.state)

    def uniform(self) -> float:
        return (self.next_u64() >> 11) * INV_2_53

    def uniform_range(self, lo: float, hi: float) -> float:
        return lo + (hi - lo) * self.uniform()

    def randrange(self, n: int) -> int:
        if n <= 0:
            raise ValueError("n must be positive")
        return self.next_u64() % n

    def choice(self, seq):
        return seq[self.randrange(len(seq))]

    def weighted_choice(self, items, weights):
        total = sum(weights)
        if total <= 0.0:
            return items[self.randrange(len(items))]
        r = self.uniform() * total
        acc = 0.0
        for item, w in zip(items, weights):
            acc += w
            if r <= acc:
                return item
        return items[-1]

    def shuffle(self, lst: list) -> None:
        for i in range(len(lst) - 1, 0, -1):
            j = self.randrange(i + 1)
            lst[i], lst[j] = lst[j], lst[i]

    def bell_z(self) -> float:
        """Zero-mean, unit-variance bounded bell-shaped draw (sum of four 16-bit uniforms)."""
        h = self.next_u64()
        s = (
            ((h & 0xFFFF) + ((h >> 16) & 0xFFFF) + ((h >> 32) & 0xFFFF) + ((h >> 48) & 0xFFFF))
            * (1.0 / 65536.0)
            - 2.0
        )
        return s * 1.7320508075688772
