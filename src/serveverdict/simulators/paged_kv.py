"""Deterministic paged-KV waste scenario (simulated, not measured)."""

from __future__ import annotations

import math

from serveverdict.simulators.base import SimResult, require_int, require_num, require_seed


def simulate_paged_kv(
    *,
    seed: int,
    prompt_tokens: int,
    num_requests: int,
    page_size_tokens: int = 16,
    contiguous_fragmentation_fraction: float = 0.2,
) -> SimResult:
    require_seed(seed)
    require_int("prompt_tokens", prompt_tokens, 1)
    require_int("num_requests", num_requests, 1)
    require_int("page_size_tokens", page_size_tokens, 1)
    require_num(
        "contiguous_fragmentation_fraction",
        contiguous_fragmentation_fraction,
        nonneg=True,
    )
    if contiguous_fragmentation_fraction > 1:
        raise ValueError("contiguous_fragmentation_fraction must be <= 1")
    paged_waste = math.ceil(prompt_tokens / page_size_tokens) * page_size_tokens - prompt_tokens
    contiguous_waste = prompt_tokens * contiguous_fragmentation_fraction
    return SimResult(
        name="paged_kv",
        seed=seed,
        assumptions=[
            "fixed prompt length and page size",
            "contiguous waste is a caller-supplied fragmentation fraction",
            "no real allocator or engine trace is modeled",
        ],
        metrics={
            "paged_waste_tokens_per_request": paged_waste,
            "contiguous_waste_tokens_per_request": contiguous_waste,
            "paged_waste_total_tokens": paged_waste * num_requests,
            "contiguous_waste_total_tokens": contiguous_waste * num_requests,
            "paged_below_contiguous": paged_waste < contiguous_waste,
        },
    )
