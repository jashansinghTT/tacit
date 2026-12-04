# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025-2026 Tenstorrent USA, Inc.

"""Statistics for honest robot numbers: intervals, paired tests and sample sizes.

Everything here is exact or closed-form and dependency-free (no scipy):

- `wilson(k, n)`: Wilson score 95% interval, the default for success rates (20/20 -> [83.9, 100]).
- `clopper_pearson(k, n)`: exact (conservative) binomial interval.
- `mcnemar_exact(b, c)`: two-sided exact McNemar p-value from the discordant pairs of a paired
  evaluation (b: only the target succeeded, c: only the baseline succeeded).
- `paired_diff(target, baseline)`: success difference on identical seeds with Newcombe's
  hybrid-score interval for paired proportions (method 10 of Newcombe 1998: Wilson marginals and a
  continuity-corrected correlation; ratesci calls it MOVER-NW) and the exact McNemar p.
- `sample_size(p, half_width)`: episodes needed for a 95% interval of a given half-width.
- `rate(k, n)`: the `Rate` shape of the API, `{k, n, rate, ci: [lo, hi]}`.
"""

from __future__ import annotations

import math
from typing import Sequence

Z95 = 1.959963984540054


def wilson(k: int, n: int, z: float = Z95) -> tuple[float, float]:
    """Wilson score interval for k successes out of n. (0, 1) when n is 0."""
    _check(k, n)
    if n == 0:
        return 0.0, 1.0
    p = k / n
    z2 = z * z
    den = 1.0 + z2 / n
    centre = (p + z2 / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / den
    lo, hi = max(0.0, centre - half), min(1.0, centre + half)
    # Exact ends: k = 0 has lower bound 0, k = n upper bound 1 (rounding can miss by 1e-17).
    return (0.0 if k == 0 else lo), (1.0 if k == n else hi)


def _log_pmf(i: int, n: int, p: float) -> float:
    if p <= 0.0:
        return 0.0 if i == 0 else -math.inf
    if p >= 1.0:
        return 0.0 if i == n else -math.inf
    return (math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1)
            + i * math.log(p) + (n - i) * math.log1p(-p))


def binom_cdf(k: int, n: int, p: float) -> float:
    """P(X <= k) for X ~ Binomial(n, p)."""
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    return min(1.0, sum(math.exp(_log_pmf(i, n, p)) for i in range(k + 1)))


def clopper_pearson(k: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Exact binomial interval by bisection on the binomial CDF."""
    _check(k, n)
    if n == 0:
        return 0.0, 1.0

    # Lower bound: P(X >= k | p) = alpha/2 (increasing in p). Upper: P(X <= k | p) = alpha/2.
    lower = 0.0 if k == 0 else _bisect(lambda p: 1.0 - binom_cdf(k - 1, n, p), alpha / 2, increasing=True)
    upper = 1.0 if k == n else _bisect(lambda p: binom_cdf(k, n, p), alpha / 2, increasing=False)
    return lower, upper


def _bisect(f, want: float, increasing: bool) -> float:
    lo, hi = 0.0, 1.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if (f(mid) < want) == increasing:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def mcnemar_exact(b: int, c: int) -> float:
    """Two-sided exact McNemar p-value for discordant counts b and c (1.0 when there are none)."""
    if b < 0 or c < 0:
        raise ValueError("discordant counts must be non-negative")
    m = b + c
    if m == 0:
        return 1.0
    return min(1.0, 2.0 * binom_cdf(min(b, c), m, 0.5))


def paired_table(target: Sequence[bool], baseline: Sequence[bool]) -> tuple[int, int, int, int]:
    """(a, b, c, d): both succeed, only target, only baseline, neither. Same seeds, same order."""
    if len(target) != len(baseline):
        raise ValueError("paired outcomes need the same episodes in both arms")
    a = b = c = d = 0
    for t, s in zip(target, baseline):
        t, s = bool(t), bool(s)
        if t and s:
            a += 1
        elif t:
            b += 1
        elif s:
            c += 1
        else:
            d += 1
    return a, b, c, d


def paired_diff(target: Sequence[bool], baseline: Sequence[bool], z: float = Z95) -> dict:
    """Paired success difference (target - baseline) with Newcombe's interval and McNemar's p.

    Returns {diff, ci: [lo, hi], mcnemar_p, table: {a, b, c, d}}; diff and ci are proportions.
    """
    a, b, c, d = paired_table(target, baseline)
    n = a + b + c + d
    if n == 0:
        return {"diff": 0.0, "ci": [-1.0, 1.0], "mcnemar_p": 1.0, "table": {"a": 0, "b": 0, "c": 0, "d": 0}}
    p1, p2 = (a + b) / n, (a + c) / n
    l1, u1 = wilson(a + b, n, z)
    l2, u2 = wilson(a + c, n, z)
    den = (a + b) * (c + d) * (a + c) * (b + d)
    num = a * d - b * c
    if num > 0:
        num = max(num - n / 2, 0.0)       # Newcombe's continuity correction to phi (method 10)
    phi = num / math.sqrt(den) if den > 0 else 0.0
    diff = p1 - p2
    lo = diff - math.sqrt(max(0.0, (p1 - l1) ** 2 - 2 * phi * (p1 - l1) * (u2 - p2) + (u2 - p2) ** 2))
    hi = diff + math.sqrt(max(0.0, (u1 - p1) ** 2 - 2 * phi * (u1 - p1) * (p2 - l2) + (p2 - l2) ** 2))
    return {"diff": diff, "ci": [max(-1.0, lo), min(1.0, hi)], "mcnemar_p": mcnemar_exact(b, c),
            "table": {"a": a, "b": b, "c": c, "d": d}}


def sample_size(p: float, half_width: float, z: float = Z95) -> int:
    """Episodes for a 95% interval of +-half_width around a success rate near p (normal approx.)."""
    if not 0.0 < half_width < 1.0:
        raise ValueError("half_width must be in (0, 1)")
    p = min(max(p, 0.0), 1.0)
    return max(1, math.ceil(z * z * p * (1 - p) / (half_width * half_width) - 1e-9))


def rate(k: int, n: int) -> dict:
    """The API's Rate: {k, n, rate, ci: [lo, hi]} with a Wilson 95% interval. Six decimals, so a display
    that rounds to 0.1 percentage points rounds once (99.447% must not become 99.45%, then 99.5%)."""
    lo, hi = wilson(k, n)
    return {"k": int(k), "n": int(n), "rate": round(k / n, 6) if n else 0.0, "ci": [round(lo, 6), round(hi, 6)]}


def fmt_rate(r: dict) -> str:
    """'93/100 = 93% (95% CI 86.3-96.6)' (bounds recomputed from k and n: no double rounding)."""
    lo, hi = wilson(r["k"], r["n"])
    return f"{r['k']}/{r['n']} = {100 * r['rate']:.0f}% (95% CI {100 * lo:.1f}-{100 * hi:.1f})"


def _check(k: int, n: int) -> None:
    if n < 0 or k < 0 or k > n:
        raise ValueError(f"need 0 <= k <= n, got k={k}, n={n}")
