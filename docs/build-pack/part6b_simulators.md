### ServeVerdict Part 6 Chunk 2 of 3: Simulators

```python
# src/serveverdict/simulators/base.py
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List

SIMULATED = "simulated"


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise ValueError(msg)


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def require_num(name: str, v: Any, *, pos: bool = False, nonneg: bool = False) -> None:
    require(_is_num(v), f"{name} must be a finite number, got {v!r}")
    if pos:
        require(v > 0, f"{name} must be > 0, got {v!r}")
    if nonneg:
        require(v >= 0, f"{name} must be >= 0, got {v!r}")


def require_int(name: str, v: Any, lo: int) -> None:
    require(
        isinstance(v, int) and not isinstance(v, bool) and v >= lo,
        f"{name} must be an int >= {lo}, got {v!r}",
    )


def require_frac(name: str, v: Any, *, low_open: bool = False, high_open: bool = False) -> None:
    require_num(name, v)
    lo_ok = v > 0 if low_open else v >= 0
    hi_ok = v < 1 if high_open else v <= 1
    require(lo_ok and hi_ok, f"{name} out of range, got {v!r}")


def require_seed(seed: Any) -> None:
    require(isinstance(seed, int) and not isinstance(seed, bool), f"seed must be int, got {seed!r}")


def mean_or_none(xs: List[float]) -> Any:
    return sum(xs) / len(xs) if xs else None


@dataclass(frozen=True)
class SimResult:
    name: str
    seed: int
    assumptions: List[str]
    metrics: Dict[str, Any]
    confidence_label: str = SIMULATED

    def __post_init__(self) -> None:
        require(
            self.confidence_label == SIMULATED,
            "simulator results must carry confidence_label='simulated'",
        )
        require(len(self.assumptions) > 0, "simulator results must list explicit assumptions")
```

```python
# src/serveverdict/simulators/continuous_batching.py
from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass
from typing import Any, Deque, List, Optional, Sequence

from serveverdict.metrics.stats import percentile
from serveverdict.simulators.base import (
    SimResult,
    mean_or_none,
    require,
    require_int,
    require_num,
    require_seed,
    _is_num,
)


@dataclass
class _Req:
    arrival_s: float
    prompt_left: int
    output_left: int
    start_s: Optional[float] = None
    first_token_s: Optional[float] = None
    end_s: Optional[float] = None


def _poisson_arrivals(rate_rps: float, duration_s: float, seed: int) -> List[float]:
    rng = random.Random(seed)
    t, out = 0.0, []
    while True:
        t += rng.expovariate(rate_rps)
        if t > duration_s:
            return out
        out.append(t)


def simulate_continuous_batching(
    *,
    seed: int,
    duration_s: float,
    prompt_tokens: int,
    output_tokens: int,
    max_num_seqs: int,
    max_num_batched_tokens: int,
    prefill_tokens_per_step: int,
    decode_step_s: float,
    prefill_s_per_token: float,
    arrival_rate_rps: Optional[float] = None,
    arrivals_s: Optional[Sequence[float]] = None,
    max_queue_len: Optional[int] = None,
    max_steps: int = 2_000_000,
) -> SimResult:
    require_seed(seed)
    require_num("duration_s", duration_s, pos=True)
    require_int("prompt_tokens", prompt_tokens, 1)
    require_int("output_tokens", output_tokens, 1)
    require_int("max_num_seqs", max_num_seqs, 1)
    require_int("max_num_batched_tokens", max_num_batched_tokens, 1)
    require_int("prefill_tokens_per_step", prefill_tokens_per_step, 1)
    require(
        prefill_tokens_per_step <= max_num_batched_tokens,
        "prefill_tokens_per_step must be <= max_num_batched_tokens",
    )
    require_num("decode_step_s", decode_step_s, pos=True)
    require_num("prefill_s_per_token", prefill_s_per_token, pos=True)
    require(
        (arrival_rate_rps is None) != (arrivals_s is None),
        "give exactly one of arrival_rate_rps or arrivals_s",
    )
    if max_queue_len is not None:
        require_int("max_queue_len", max_queue_len, 0)

    if arrival_rate_rps is not None:
        require_num("arrival_rate_rps", arrival_rate_rps, nonneg=True)
        arrivals = (
            _poisson_arrivals(arrival_rate_rps, duration_s, seed) if arrival_rate_rps > 0 else []
        )
    else:
        arrivals = [float(a) for a in arrivals_s or []]
        require(all(_is_num(a) and a >= 0 for a in arrivals), "arrivals_s must be finite and >= 0")
        require(arrivals == sorted(arrivals), "arrivals_s must be sorted")
        require(all(a <= duration_s for a in arrivals), "arrivals_s must be <= duration_s")

    reqs = [_Req(arrival_s=a, prompt_left=prompt_tokens, output_left=output_tokens) for a in arrivals]
    waiting: Deque[_Req] = deque()
    running: List[_Req] = []
    done_all: List[_Req] = []
    shed = 0
    nxt = 0
    t = 0.0
    steps = 0

    while t < duration_s:
        while nxt < len(reqs) and reqs[nxt].arrival_s <= t:
            r = reqs[nxt]
            nxt += 1
            if max_queue_len is not None and len(waiting) >= max_queue_len:
                shed += 1
            else:
                waiting.append(r)

        while waiting and len(running) < max_num_seqs:
            r = waiting.popleft()
            r.start_s = t
            running.append(r)

        if not running:
            if nxt >= len(reqs):
                break
            t = reqs[nxt].arrival_s
            continue

        steps += 1
        require(steps <= max_steps, "max_steps exceeded; reduce duration or arrival rate")

        decode_reqs = [r for r in running if r.prompt_left == 0][:max_num_batched_tokens]
        budget = min(prefill_tokens_per_step, max_num_batched_tokens - len(decode_reqs))
        prefill_tok = 0
        completing: List[_Req] = []
        for r in [r for r in running if r.prompt_left > 0]:
            if budget <= 0:
                break
            take = min(r.prompt_left, budget)
            r.prompt_left -= take
            budget -= take
            prefill_tok += take
            if r.prompt_left == 0:
                completing.append(r)

        step_s = (decode_step_s if decode_reqs else 0.0) + prefill_tok * prefill_s_per_token
        t_next = t + step_s
        for r in decode_reqs + completing:
            r.output_left -= 1
            if r.first_token_s is None:
                r.first_token_s = t_next
        for r in running:
            if r.output_left == 0 and r.end_s is None:
                r.end_s = t_next
                done_all.append(r)
        running = [r for r in running if r.output_left > 0]
        t = t_next

    offered = len(arrivals)
    done = [r for r in done_all if r.end_s is not None and r.end_s <= duration_s]
    lat = [r.end_s - r.arrival_s for r in done]
    ttft = [r.first_token_s - r.arrival_s for r in done if r.first_token_s is not None]
    qwait = [r.start_s - r.arrival_s for r in done if r.start_s is not None]
    unfinished = offered - shed - len(done)
    queued_at_horizon = len(waiting) + (len(reqs) - nxt)

    return SimResult(
        name="continuous_batching",
        seed=seed,
        assumptions=[
            "fixed prompt_tokens and output_tokens per request",
            "step time = decode_step_s (if any decode seq) + prefill tokens in step * prefill_s_per_token",
            "prefill budget per step = min(prefill_tokens_per_step, max_num_batched_tokens - decode seqs)",
            "arrivals: seeded Poisson when arrival_rate_rps is given, else explicit arrivals_s",
            "no KV-cache capacity limit, no preemption, no prefix caching",
            "not a trace of any real engine scheduler; parameters must be calibrated before comparison",
        ],
        metrics={
            "offered": offered,
            "completed": len(done),
            "shed": shed,
            "queued_at_horizon": queued_at_horizon,
            "unfinished_at_horizon": unfinished,
            "shed_fraction": (shed / offered) if offered else 0.0,
            "output_throughput_tps": len(done) * output_tokens / duration_s,
            "mean_latency_s": mean_or_none(lat),
            "p95_latency_s": percentile(lat, 95.0),
            "mean_ttft_s": mean_or_none(ttft),
            "mean_queue_wait_s": mean_or_none(qwait),
            "engine_steps": steps,
            "caveats": [
                "throughput window includes ramp-up; no warmup trimming",
                "completions after duration_s are counted as unfinished",
            ],
        },
    )
```

```python
# src/serveverdict/simulators/prefill_saturation.py
from __future__ import annotations

import math
from typing import Any, Dict, List, Optional, Sequence

from serveverdict.runner.plan import _unused_placeholder  # noqa: F401  (replaced below)
```

Correction: the line above is invalid. Use this file instead.

```python
# src/serveverdict/simulators/prefill_saturation.py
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
```

```python
# src/serveverdict/simulators/prefix_caching.py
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
```

```python
# src/serveverdict/simulators/speculative_decoding_bound.py
from __future__ import annotations

import random
from typing import Any, Dict

from serveverdict.simulators.base import (
    SimResult,
    require,
    require_frac,
    require_int,
    require_num,
    require_seed,
)


def simulate_speculative_bound(
    *,
    seed: int,
    gamma: int,
    acceptance_alpha: float,
    draft_cost_ratio: float,
    verify_cost_ratio: float = 1.0,
    n_trials: int = 0,
) -> SimResult:
    """Theoretical speedup bound for draft-and-verify decoding.

    E[tokens per verify step] = (1 - alpha^(gamma+1)) / (1 - alpha), including the
    bonus/correction token, under i.i.d. per-position acceptance.
    Cost per step = gamma * draft_cost_ratio + verify_cost_ratio (decode-step units).
    """
    require_seed(seed)
    require_int("gamma", gamma, 1)
    require_frac("acceptance_alpha", acceptance_alpha)
    require_num("draft_cost_ratio", draft_cost_ratio, nonneg=True)
    require_num("verify_cost_ratio", verify_cost_ratio, pos=True)
    require_int("n_trials", n_trials, 0)

    if acceptance_alpha < 1.0:
        expected = (1.0 - acceptance_alpha ** (gamma + 1)) / (1.0 - acceptance_alpha)
    else:
        expected = float(gamma + 1)

    step_cost = gamma * draft_cost_ratio + verify_cost_ratio
    speedup_bound = expected / step_cost

    metrics: Dict[str, Any] = {
        "gamma": gamma,
        "acceptance_alpha": acceptance_alpha,
        "expected_tokens_per_step": expected,
        "step_cost_decode_units": step_cost,
        "speedup_bound": speedup_bound,
        "bound_exceeds_one": speedup_bound > 1.0,
        "caveats": [
            "speedup_bound is a model bound, not a measured speedup",
            "acceptance_alpha must be measured per workload; this module does not estimate it",
            "n-gram draft_cost_ratio must be measured separately before any use",
        ],
    }

    if n_trials > 0:
        rng = random.Random(seed)
        total = 0
        for _ in range(n_trials):
            accepted = 0
            for _pos in range(gamma):
                if rng.random() < acceptance_alpha:
                    accepted += 1
                else:
                    break
            total += accepted + 1
        metrics["mc_trials"] = n_trials
        metrics["mc_expected_tokens_per_step"] = total / n_trials

    return SimResult(
        name="speculative_decoding_bound",
        seed=seed,
        assumptions=[
            "i.i.d. per-position acceptance with probability alpha",
            "verifying gamma+1 positions costs verify_cost_ratio decode steps (memory-bound assumption)",
            "draft cost is linear in gamma with ratio draft_cost_ratio per token",
            "no batching effects, no scheduling overhead, no rejection-sampling overhead",
        ],
        metrics=metrics,
    )
```

```python
# src/serveverdict/simulators/quantization_impact.py
from __future__ import annotations

from typing import Any, Dict, Optional

from serveverdict.calculators.gpu_selector import check_gpu_fit
from serveverdict.simulators.base import (
    SimResult,
    require,
    require_frac,
    require_int,
    require_num,
    require_seed,
)

GIB = 2**30


def _weight_bytes(n_params: float, bits: float) -> float:
    # Local formula: weights only (KV handled by caller-supplied kv_bytes_per_token).
    # AWQ scale/zero-point overhead is not modeled.
    return n_params * bits / 8.0


def simulate_quantization_impact(
    *,
    seed: int,
    n_params: float,
    bits_before: float,
    bits_after: float,
    memory_bandwidth_gb_s: float,
    kv_bytes_per_token: float,
    context_tokens: int,
    batch_size: int,
    gpu_vram_gib: float,
    gpu_memory_utilization: float = 0.90,
    activation_overhead_fraction: float = 0.10,
    quality_delta_pp: Optional[float] = None,
) -> SimResult:
    require_seed(seed)
    require_num("n_params", n_params, pos=True)
    require_num("bits_before", bits_before, pos=True)
    require_num("bits_after", bits_after, pos=True)
    require(bits_before <= 32 and bits_after <= 32, "bits must be <= 32")
    require_num("memory_bandwidth_gb_s", memory_bandwidth_gb_s, pos=True)
    require_num("kv_bytes_per_token", kv_bytes_per_token, nonneg=True)
    require_int("context_tokens", context_tokens, 1)
    require_int("batch_size", batch_size, 1)
    require_num("gpu_vram_gib", gpu_vram_gib, pos=True)
    require_frac("gpu_memory_utilization", gpu_memory_utilization, low_open=True)
    require_frac("activation_overhead_fraction", activation_overhead_fraction, high_open=True)
    if quality_delta_pp is not None:
        require_num("quality_delta_pp", quality_delta_pp)

    kv_gib = kv_bytes_per_token * context_tokens * batch_size / GIB

    def arm(bits: float) -> Dict[str, Any]:
        w_bytes = _weight_bytes(n_params, bits)
        w_gib = w_bytes / GIB
        fit = check_gpu_fit(
            gpu_vram_gib=gpu_vram_gib,
            model_weight_gib=w_gib,
            kv_cache_gib=kv_gib,
            gpu_memory_utilization=gpu_memory_utilization,
            activation_overhead_fraction=activation_overhead_fraction,
        )
        bytes_per_step = w_bytes + kv_bytes_per_token * context_tokens * batch_size
        step_s = bytes_per_step / (memory_bandwidth_gb_s * 1e9)
        return {
            "weight_gib": w_gib,
            "kv_cache_gib": kv_gib,
            "fits": fit.fits,
            "required_vram_gib": fit.required_vram_gib,
            "headroom_gib": fit.headroom_gib,
            "bandwidth_bound_step_s": step_s,
            "bandwidth_bound_tokens_per_s_upper": batch_size / step_s,
        }

    before = arm(bits_before)
    after = arm(bits_after)

    return SimResult(
        name="quantization_impact",
        seed=seed,
        assumptions=[
            "weight bytes = n_params * bits / 8",
            "decode step reads all weights once plus KV for batch_size x context_tokens",
            "bandwidth-bound step time = bytes per step / memory_bandwidth_gb_s (caller-supplied)",
            "fit check via calculators.gpu_selector; necessary but not sufficient",
            "no compute bound, dequantization overhead, or kernel efficiency modeled",
        ],
        metrics={
            "before": before,
            "after": after,
            "bandwidth_bound_step_ratio_before_over_after": (
                before["bandwidth_bound_step_s"] / after["bandwidth_bound_step_s"]
            ),
            "quality_delta_pp_caller_supplied": quality_delta_pp,
            "caveats": [
                "bandwidth ratio is a theoretical bound, not a measured speedup",
                "quality impact not estimated; only caller-supplied quality_delta_pp is echoed"
                if quality_delta_pp is not None
                else "no quality delta supplied; no quality impact is claimed",
            ],
        },
    )
```

```python
# src/serveverdict/simulators/autoscaling_threshold.py
from __future__ import annotations

import math
from typing import Any, Dict, Optional

from serveverdict.calculators.cost import cost_per_1m_tokens
from serveverdict.calculators.latency import md1_wait_s, mm1_wait_s, utilization
from serveverdict.simulators.base import (
    SimResult,
    require,
    require_frac,
    require_int,
    require_num,
    require_seed,
)


def simulate_autoscaling_threshold(
    *,
    seed: int,
    arrival_rate_rps: float,
    service_rate_rps_per_replica: float,
    target_utilization: float,
    min_replicas: int,
    max_replicas: int,
    cooldown_s: float,
    mean_output_tokens: Optional[float] = None,
    hourly_cost_per_replica_usd: Optional[float] = None,
) -> SimResult:
    require_seed(seed)
    require_num("arrival_rate_rps", arrival_rate_rps, nonneg=True)
    require_num("service_rate_rps_per_replica", service_rate_rps_per_replica, pos=True)
    require_frac("target_utilization", target_utilization, low_open=True, high_open=True)
    require_int("min_replicas", min_replicas, 1)
    require_int("max_replicas", max_replicas, 1)
    require(min_replicas <= max_replicas, "min_replicas must be <= max_replicas")
    require_num("cooldown_s", cooldown_s, nonneg=True)
    if mean_output_tokens is not None:
        require_num("mean_output_tokens", mean_output_tokens, pos=True)
    if hourly_cost_per_replica_usd is not None:
        require_num("hourly_cost_per_replica_usd", hourly_cost_per_replica_usd, nonneg=True)

    needed_raw = arrival_rate_rps / (service_rate_rps_per_replica * target_utilization)
    needed = max(min_replicas, math.ceil(needed_raw))
    replicas = min(needed, max_replicas)
    capped = needed > max_replicas

    per_replica_arrival = arrival_rate_rps / replicas
    util = utilization(per_replica_arrival, service_rate_rps_per_replica)
    mm1 = mm1_wait_s(per_replica_arrival, service_rate_rps_per_replica)
    md1 = md1_wait_s(per_replica_arrival, service_rate_rps_per_replica)
    unstable = mm1.unstable or md1.unstable

    caveats = [
        "cooldown_s recorded as assumption only; transient scaling dynamics not simulated",
        "replica cold-start time not modeled (see D27 for measured cold-start components)",
    ]
    if capped:
        caveats.append("replica demand exceeds max_replicas; queue unstable under this cap")
    if unstable:
        caveats.append("per-replica utilization >= 1; wait estimates unavailable")

    metrics: Dict[str, Any] = {
        "replicas_needed_unbounded": needed,
        "replicas": replicas,
        "capped_by_max_replicas": capped,
        "per_replica_utilization": util,
        "per_replica_arrival_rps": per_replica_arrival,
        "md1_queue_wait_s": md1.value_s,
        "mm1_queue_wait_s": mm1.value_s,
        "unstable": unstable,
        "cooldown_s_assumed": cooldown_s,
        "caveats": caveats,
    }

    if hourly_cost_per_replica_usd is not None:
        total_hourly = replicas * hourly_cost_per_replica_usd
        metrics["cost_per_hour_usd_caller_supplied"] = total_hourly
        if mean_output_tokens is not None and arrival_rate_rps > 0:
            served_tps = arrival_rate_rps * mean_output_tokens
            metrics["cost_per_1m_output_tokens_usd_theoretical"] = cost_per_1m_tokens(
                total_hourly, served_tps
            )

    return SimResult(
        name="autoscaling_threshold",
        seed=seed,
        assumptions=[
            "replicas_needed = ceil(arrival / (service_rate * target_utilization)), clamped to [min, max]",
            "load split evenly across replicas (no routing skew)",
            "M/M/1 and M/D/1 single-server wait formulas per replica (theoretical)",
            "hourly cost is caller-supplied; no cloud price data embedded",
        ],
        metrics=metrics,
    )
```

---

Part 6 chunk 2 is complete.

#### Coordination Locks for Part 6 Chunk 3 (Docs, Runbook, Failure Journal, README, Assembly Prompt)

1. **Simulator public API (exact names):** `simulate_continuous_batching`, `simulate_prefill_saturation`, `simulate_prefix_caching`, `simulate_speculative_bound`, `simulate_quantization_impact`, `simulate_autoscaling_threshold`. All return `SimResult(name, seed, assumptions, metrics, confidence_label="simulated")`. `SimResult` enforces the label and non-empty assumptions in `__post_init__`. Caveats live in `metrics["caveats"]`.
2. **Simulator output is never a measured result.** `Summary`, verdict cards, and README headline tables use measured records only. Simulator output may appear in docs only in a separate, labeled "simulated" section.
3. **Verify before assembly:** `serveverdict.calculators.kv_cache.calculate_kv_cache_bytes(num_layers, num_kv_heads, head_dim, dtype)` import path and positional order (Part 3 example call). `prefix_caching.py` depends on it; `quantization_impact.py` takes `kv_bytes_per_token` as caller input and does not duplicate the KV formula.
4. **Weight formula** lives locally in `quantization_impact.py` (`n_params * bits / 8`). Note this in README limitations; AWQ scale overhead is not modeled.
5. **Test file `tests/test_simulators.py`** (deferred to assembly) must cover: determinism per seed for every simulator; invalid-input rejection (negative rates, `rho >= 1` flags, `bits > 32`, `target_utilization` outside (0,1), `prefill_tokens_per_step > max_num_batched_tokens`); label enforcement (`confidence_label != "simulated"` raises); continuous-batching conservation (`offered == completed + shed + unfinished_at_horizon`); prefix-caching LRU eviction case with capacity below distinct prefixes.
6. **Runbook separation:** `serveverdict run` never invokes simulators. Runbook sessions A and B use the Part 5 CLI only; simulator commands go in a separate "analysis" section.
7. **Failure journal seeds (D30):** include simulator-to-measured mismatches as entries only after a measured run exists; do not pre-fill outcomes.
8. **README:** headline table = measured records only; limitations must state that simulators are uncalibrated models, speculative bounds assume i.i.d. acceptance, and quantization bandwidth ratios exclude compute and dequantization cost.
9. **Assembly prompt:** single file manifest across Parts 1–6 chunks, pinned dependency list from Part 1/3 unchanged, file-by-file ordering so `pip install -e .` and `ruff check` run before tests.

Reply CONTINUE for chunk 3.
