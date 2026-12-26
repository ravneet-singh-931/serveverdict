"""Theoretical cost formulas with caller-supplied prices and throughput."""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import List, Optional

FORMULA_LABEL = "theoretical"
SECONDS_PER_HOUR = 3600.0


@dataclass(frozen=True)
class CostResult:
    cost_per_1m_input_tokens_usd: Optional[float]
    cost_per_1m_output_tokens_usd: Optional[float]
    cost_per_1m_blended_tokens_usd: Optional[float]
    formula: str
    assumptions: List[str] = field(default_factory=list)


def cost_per_1m_tokens(hourly_cost_usd: float, tokens_per_s: float) -> float:
    if not math.isfinite(hourly_cost_usd) or hourly_cost_usd < 0:
        raise ValueError("hourly_cost_usd must be a finite value >= 0")
    if not math.isfinite(tokens_per_s) or tokens_per_s <= 0:
        raise ValueError("tokens_per_s must be a finite value > 0")
    tokens_per_hour = tokens_per_s * SECONDS_PER_HOUR
    return hourly_cost_usd / (tokens_per_hour / 1_000_000.0)


def blended_cost(
    hourly_cost_usd: float,
    input_tokens_per_s: float,
    output_tokens_per_s: float,
    input_share: float = 0.5,
) -> CostResult:
    """Compute cost per million blended tokens from explicit inputs.

    The blended rate is ``input_share * input_rate + (1-input_share) *
    output_rate`` and the cost is ``hourly / (blended_rate * 3600) * 1e6``.
    This is not a weighted average of the two per-token costs.
    """
    if not math.isfinite(hourly_cost_usd) or hourly_cost_usd < 0:
        raise ValueError("hourly_cost_usd must be a finite value >= 0")
    if not math.isfinite(input_tokens_per_s) or input_tokens_per_s < 0:
        raise ValueError("input_tokens_per_s must be a finite value >= 0")
    if not math.isfinite(output_tokens_per_s) or output_tokens_per_s < 0:
        raise ValueError("output_tokens_per_s must be a finite value >= 0")
    if not math.isfinite(input_share) or not 0.0 <= input_share <= 1.0:
        raise ValueError("input_share must be in [0, 1]")

    per_1m_in = (
        cost_per_1m_tokens(hourly_cost_usd, input_tokens_per_s)
        if input_tokens_per_s > 0
        else None
    )
    per_1m_out = (
        cost_per_1m_tokens(hourly_cost_usd, output_tokens_per_s)
        if output_tokens_per_s > 0
        else None
    )
    blended_rate = (
        input_share * input_tokens_per_s
        + (1.0 - input_share) * output_tokens_per_s
    )
    per_1m_blended = (
        cost_per_1m_tokens(hourly_cost_usd, blended_rate) if blended_rate > 0 else None
    )

    return CostResult(
        cost_per_1m_input_tokens_usd=per_1m_in,
        cost_per_1m_output_tokens_usd=per_1m_out,
        cost_per_1m_blended_tokens_usd=per_1m_blended,
        formula=FORMULA_LABEL,
        assumptions=[
            "hourly_cost_usd supplied by caller; no cloud price data embedded",
            "throughput values supplied by caller; utilization 100% assumed",
            f"blended mix: input_share={input_share:.2f}",
            "blended cost = hourly / (blended_tokens_per_s * 3600) * 1e6",
        ],
    )
