from __future__ import annotations

import random
from collections import OrderedDict
from typing import Any, Dict, List

from serveverdict.calculators.kv_cache import calculate_kv_cache_bytes
from serveverdict.simulators.base import SimResult, require, require_int, require_num, require_seed


def simulate_prefix_caching(
    *,
    seed: int,
    prefix_tokens: int,
    suffix_tokens: int,
    num_requests: int,
    num_distinct_prefixes: int,
    cache_capacity_bytes: float,
    model_num_layers: int,
    model_num_kv_heads: int,
    model_head_dim: int,
    prefill_tokens_per_s: float,
    kv_dtype: str = "float16",
) -> SimResult:
    require_seed(seed)
    require_int("prefix_tokens", prefix_tokens, 1)
    require_int("suffix_tokens", suffix_tokens, 1)
    require_int("num_requests", num_requests, 1)
    require_int("num_distinct_prefixes", num_distinct_prefixes, 1)
    require_num("cache_capacity_bytes", cache_capacity_bytes, nonneg=True)
    require_num("prefill_tokens_per_s", prefill_tokens_per_s, pos=True)

    # Part 3 KV calculator: positional (num_layers, num_kv_heads, head_dim, dtype) -> bytes per token.
    kv_bytes_per_token = calculate_kv_cache_bytes(
        model_num_layers, model_num_kv_heads, model_head_dim, kv_dtype
    )
    require(kv_bytes_per_token > 0, "KV calculator returned non-positive bytes per token")

    capacity_tokens = int(cache_capacity_bytes // kv_bytes_per_token)
    slots = capacity_tokens // prefix_tokens  # whole prefixes that fit

    rng = random.Random(seed)
    cache: "OrderedDict[int, None]" = OrderedDict()
    hits = 0
    evictions = 0
    for _ in range(num_requests):
        pid = rng.randrange(num_distinct_prefixes)
        if pid in cache:
            hits += 1
            cache.move_to_end(pid)
        elif slots > 0:
            if len(cache) >= slots:
                cache.popitem(last=False)
                evictions += 1
            cache[pid] = None

    misses = num_requests - hits
    saved_tokens = hits * prefix_tokens
    baseline_prefill_tokens = num_requests * (prefix_tokens + suffix_tokens)
    cached_prefill_tokens = num_requests * suffix_tokens + misses * prefix_tokens

    ttft_base = (prefix_tokens + suffix_tokens) / prefill_tokens_per_s
    ttft_cached = (hits * suffix_tokens + misses * (prefix_tokens + suffix_tokens)) / (
        num_requests * prefill_tokens_per_s
    )
    change_pct = (ttft_cached - ttft_base) / ttft_base * 100.0

    caveats: List[str] = [
        "TTFT change is a prefill-token estimate, not a measured TTFT (no decode interference)",
        "KV block granularity and in-flight prefix sharing are not modeled",
    ]
    if evictions > 0:
        caveats.append(
            f"eviction caveat: {evictions} LRU evictions; cache capacity limits reuse"
        )
    if slots == 0:
        caveats.append("cache capacity below one prefix; no reuse possible")

    metrics: Dict[str, Any] = {
        "kv_bytes_per_token": kv_bytes_per_token,
        "cache_capacity_tokens": capacity_tokens,
        "cache_slots_prefixes": slots,
        "num_requests": num_requests,
        "hits": hits,
        "misses": misses,
        "hit_rate": hits / num_requests,
        "evictions": evictions,
        "saved_prefill_tokens": saved_tokens,
        "saved_prefill_fraction": saved_tokens / baseline_prefill_tokens,
        "cached_prefill_tokens_total": cached_prefill_tokens,
        "mean_ttft_baseline_s": ttft_base,
        "mean_ttft_cached_s": ttft_cached,

        "mean_ttft_change_pct": change_pct,
        "caveats": caveats,
    }

    return SimResult(
        name="prefix_caching",
        seed=seed,
        assumptions=[
            "requests pick one of num_distinct_prefixes uniformly at random (seeded)",
            "LRU eviction over whole-prefix slots; slots = floor(capacity tokens / prefix_tokens)",
            "cache hit saves prefix prefill; suffix is always computed",
            "prefill time = tokens / prefill_tokens_per_s (caller-supplied)",
        ],
        metrics=metrics,
    )
