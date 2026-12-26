from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

FORMULA_LABEL = "theoretical"


@dataclass(frozen=True)
class LatencyResult:
    value_s: Optional[float]
    formula: str
    assumptions: List[str] = field(default_factory=list)
    unstable: bool = False
    message: Optional[str] = None


def utilization(arrival_rate_per_s: float, service_rate_per_s: float) -> float:
    if service_rate_per_s <= 0:
        raise ValueError("service_rate_per_s must be > 0")
    if arrival_rate_per_s < 0:
        raise ValueError("arrival_rate_per_s must be >= 0")
    return arrival_rate_per_s / service_rate_per_s


def mm1_wait_s(arrival_rate_per_s: float, service_rate_per_s: float) -> LatencyResult:
    """M/M/1 mean queue wait Wq = rho / (mu - lambda). Theoretical."""
    rho = utilization(arrival_rate_per_s, service_rate_per_s)
    if rho >= 1.0:
        return LatencyResult(
            value_s=None,
            formula=FORMULA_LABEL,
            assumptions=["M/M/1: Poisson arrivals, exponential service, single server"],
            unstable=True,
            message=f"unstable queue: rho={rho:.3f} >= 1 (arrival >= service rate)",
        )
    wq = rho / (service_rate_per_s - arrival_rate_per_s)
    return LatencyResult(
        value_s=wq,
        formula=FORMULA_LABEL,
        assumptions=["M/M/1: Poisson arrivals, exponential service, single server"],
    )


def md1_wait_s(arrival_rate_per_s: float, service_rate_per_s: float) -> LatencyResult:
    """M/D/1 mean queue wait Wq = rho / (2*mu*(1-rho)). Theoretical."""
    rho = utilization(arrival_rate_per_s, service_rate_per_s)
    if rho >= 1.0:
        return LatencyResult(
            value_s=None,
            formula=FORMULA_LABEL,
            assumptions=["M/D/1: Poisson arrivals, deterministic service, single server"],
            unstable=True,
            message=f"unstable queue: rho={rho:.3f} >= 1 (arrival >= service rate)",
        )
    wq = rho / (2.0 * service_rate_per_s * (1.0 - rho))
    return LatencyResult(
        value_s=wq,
        formula=FORMULA_LABEL,
        assumptions=["M/D/1: Poisson arrivals, deterministic service, single server"],
    )


def littles_law_concurrency(throughput_per_s: float, mean_latency_s: float) -> LatencyResult:
    """Little's Law L = lambda * W (mean in-system concurrency). Theoretical."""
    if throughput_per_s < 0 or mean_latency_s < 0:
        raise ValueError("throughput_per_s and mean_latency_s must be >= 0")
    return LatencyResult(
        value_s=throughput_per_s * mean_latency_s,
        formula=FORMULA_LABEL,
        assumptions=["Little's Law: stable system, long-run averages"],
    )


def littles_law_wait_s(mean_in_system: float, throughput_per_s: float) -> LatencyResult:
    """Little's Law W = L / lambda (mean time in system). Theoretical."""
    if mean_in_system < 0:
        raise ValueError("mean_in_system must be >= 0")
    if throughput_per_s <= 0:
        raise ValueError("throughput_per_s must be > 0")
    return LatencyResult(
        value_s=mean_in_system / throughput_per_s,
        formula=FORMULA_LABEL,
        assumptions=["Little's Law: stable system, long-run averages"],
    )
