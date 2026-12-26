from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

from serveverdict.calculators.latency import md1_wait_s
from serveverdict.simulators.base import (
    SimResult,
    require,
    require_frac,
    require_int,
    require_num,
    require_seed,
)


def simulate_prefill_saturation(
    *,
    seed: int,
    prompt_lengths_tokens: Sequence[int],
    prefill_tokens_per_s: float,
    chunk_token_budget: int,
    decode_interference_fraction: float = 0.0,
    per_chunk_overhead_s: float = 0.0,
    arrival_rate_rps: Optional[float] = None,
    ttft_budget_s: Optional[float] = None,
) -> SimResult:
    require_seed(seed)
    require(len(prompt_lengths_tokens) > 0, "prompt_lengths_tokens must be non-empty")
    for L in prompt_lengths_tokens:
        require_int("prompt_length_tokens", L, 1)
    require_num("prefill_tokens_per_s", prefill_tokens_per_s, pos=True)
    require_int("chunk_token_budget", chunk_token_budget, 1)
    require_frac("decode_interference_fraction", decode_interference_fraction, high_open=True)
    require_num("per_chunk_overhead_s", per_chunk_overhead_s, nonneg=True)
    if arrival_rate_rps is not None:
        require_num("arrival_rate_rps", arrival_rate_rps, nonneg=True)
    if ttft_budget_s is not None:
        require_num("ttft_budget_s", ttft_budget_s, pos=True)

    eff_rate = prefill_tokens_per_s * (1.0 - decode_interference_fraction)
    rows: List[Dict[str, Any]] = []
    for L in prompt_lengths_tokens:
        chunks = math.ceil(L / chunk_token_budget)
        ttft_s = L / eff_rate + chunks * per_chunk_overhead_s
        row: Dict[str, Any] = {
            "prompt_tokens": L,
            "chunks": chunks,
            "ttft_s": ttft_s,
            "over_ttft_budget": (ttft_budget_s is not None and ttft_s > ttft_budget_s),
        }
        if arrival_rate_rps is not None:
            service_rate_rps = eff_rate / L
            wait = md1_wait_s(arrival_rate_rps, service_rate_rps)
            row["prefill_utilization"] = arrival_rate_rps * L / eff_rate
            row["md1_queue_wait_s"] = wait.value_s
            row["unstable"] = wait.unstable
        rows.append(row)

    metrics: Dict[str, Any] = {
        "effective_prefill_tokens_per_s": eff_rate,
        "rows": rows,
        "caveats": [
            "TTFT is a prefill-only estimate; decode interference is a single fraction, not a schedule",
            "M/D/1 wait uses prefill service time per request as deterministic service",
            "prefill_tokens_per_s must be supplied by caller; no engine number is assumed",
        ],
    }
    if arrival_rate_rps is not None and arrival_rate_rps > 0:
        metrics["saturation_prompt_tokens"] = eff_rate / arrival_rate_rps
    if ttft_budget_s is not None:
        metrics["max_prompt_tokens_within_ttft_budget"] = ttft_budget_s * eff_rate
        metrics["caveats"].append(
            "max prompt length ignores per_chunk_overhead_s; treat as upper bound when overhead > 0"
        )

    return SimResult(
        name="prefill_saturation",
        seed=seed,
        assumptions=[
            "effective prefill rate = prefill_tokens_per_s * (1 - decode_interference_fraction)",
            "chunked prefill: total prefill time = prompt tokens / effective rate + chunks * per_chunk_overhead_s",
            "M/D/1 queue for prefill saturation (theoretical formula via calculators.latency)",
            "no KV-capacity limit or prefix reuse",
        ],
        metrics=metrics,
    )
