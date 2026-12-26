from __future__ import annotations

import random
from collections import deque
from dataclasses import dataclass
from typing import Deque, List, Optional, Sequence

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
    # Explicit convention: zero means unbounded, not "shed every arrival".
    queue_limit = max_queue_len if max_queue_len else None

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
            if queue_limit is not None and len(waiting) >= queue_limit:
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
            "max_queue_len=0 explicitly means unbounded; positive values cap waiting requests",
            "no KV-cache capacity limit, no preemption, no prefix caching",
            "not a trace of any real engine scheduler; parameters must be calibrated before comparison",
        ],
        metrics={
            "offered": offered,
            "max_queue_len": max_queue_len,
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
