"""Seeded deterministic routing scenario (simulated)."""

from __future__ import annotations

import random
from typing import Optional, Sequence

from serveverdict.simulators.base import SimResult, require_int, require_seed


def simulate_routing(
    *,
    seed: int,
    num_requests: int,
    num_replicas: int,
    weights: Optional[Sequence[float]] = None,
) -> SimResult:
    require_seed(seed)
    require_int("num_requests", num_requests, 0)
    require_int("num_replicas", num_replicas, 1)
    if weights is None:
        weights = [1.0] * num_replicas
    if len(weights) != num_replicas or any(
        not isinstance(w, (int, float)) or w < 0 for w in weights
    ):
        raise ValueError("weights must contain one nonnegative number per replica")
    if sum(weights) <= 0:
        raise ValueError("weights must have a positive sum")
    rng = random.Random(seed)
    counts = [0] * num_replicas
    for _ in range(num_requests):
        choice = rng.choices(range(num_replicas), weights=weights, k=1)[0]
        counts[choice] += 1
    return SimResult(
        name="routing",
        seed=seed,
        assumptions=["independent weighted choices", "no routing skew beyond supplied weights"],
        metrics={"counts": counts, "num_requests": num_requests, "weights": list(weights)},
    )
