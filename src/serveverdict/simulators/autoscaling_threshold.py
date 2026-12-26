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
