"""stats.py -- Deterministic statistics: percentiles, bootstrap CI, TPS (D22, D24).

The caller assigns one of the four assembly confidence labels. Numerical
results here are not measurements by themselves.
"""

from __future__ import annotations

from typing import Optional, Sequence, Tuple

import numpy as np


def percentile(values: Sequence[float], q: float) -> Optional[float]:
    """Linear-interpolation percentile. q in [0, 100]. None for empty input."""
    if not values:
        return None
    if not 0.0 <= q <= 100.0:
        raise ValueError(f"q must be in [0, 100], got {q}")
    arr = np.asarray(values, dtype=float)
    return float(np.percentile(arr, q, method="linear"))


def decode_tps(output_tokens: Optional[int], decode_s: Optional[float]) -> Optional[float]:
    """D22: decode_tps = (output_tokens - 1) / decode_s; None if output_tokens < 2."""
    if output_tokens is None or output_tokens < 2:
        return None
    if decode_s is None or decode_s <= 0:
        return None
    return (output_tokens - 1) / decode_s


def bootstrap_mean_ci(
    values: Sequence[float],
    n_resamples: int = 2000,
    seed: int = 0,
    alpha: float = 0.05,
) -> Optional[Tuple[float, float]]:
    """Seeded bootstrap CI for the mean. Deterministic for a given seed."""
    arr = np.asarray(list(values), dtype=float)
    if arr.size == 0:
        return None
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, arr.size, size=(n_resamples, arr.size))
    means = arr[idx].mean(axis=1)
    lo = float(np.quantile(means, alpha / 2))
    hi = float(np.quantile(means, 1.0 - alpha / 2))
    return lo, hi


def bootstrap_delta_ci(
    a: Sequence[float],
    b: Sequence[float],
    n_resamples: int = 2000,
    seed: int = 0,
    alpha: float = 0.05,
) -> Optional[Tuple[float, float]]:
    """Seeded bootstrap CI on mean(a) - mean(b) (arm delta, D24). Independent resampling."""
    arr_a = np.asarray(list(a), dtype=float)
    arr_b = np.asarray(list(b), dtype=float)
    if arr_a.size == 0 or arr_b.size == 0:
        return None
    rng = np.random.default_rng(seed)
    ia = rng.integers(0, arr_a.size, size=(n_resamples, arr_a.size))
    ib = rng.integers(0, arr_b.size, size=(n_resamples, arr_b.size))
    deltas = arr_a[ia].mean(axis=1) - arr_b[ib].mean(axis=1)
    lo = float(np.quantile(deltas, alpha / 2))
    hi = float(np.quantile(deltas, 1.0 - alpha / 2))
    return lo, hi


def ci_excludes_zero(ci: Optional[Tuple[float, float]]) -> bool:
    """Effect can be called only if the CI on the delta excludes 0 (D24)."""
    if ci is None:
        return False
    lo, hi = ci
    return (lo > 0.0) or (hi < 0.0)
