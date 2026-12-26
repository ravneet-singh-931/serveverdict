from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

FORMULA_LABEL = "theoretical"


@dataclass(frozen=True)
class GpuFitResult:
    fits: bool
    required_vram_gib: float
    usable_vram_gib: float
    headroom_gib: float
    formula: str
    assumptions: List[str] = field(default_factory=list)


def estimate_required_vram_gib(
    model_weight_gib: float,
    kv_cache_gib: float,
    activation_overhead_fraction: float = 0.10,
) -> float:
    if model_weight_gib < 0 or kv_cache_gib < 0:
        raise ValueError("model_weight_gib and kv_cache_gib must be >= 0")
    if not (0.0 <= activation_overhead_fraction < 1.0):
        raise ValueError("activation_overhead_fraction must be in [0, 1)")
    subtotal = model_weight_gib + kv_cache_gib
    return subtotal * (1.0 + activation_overhead_fraction)


def check_gpu_fit(
    gpu_vram_gib: float,
    model_weight_gib: float,
    kv_cache_gib: float,
    gpu_memory_utilization: float = 0.90,
    activation_overhead_fraction: float = 0.10,
) -> GpuFitResult:
    """Binary fit check with explicit inputs. No GPU ranking or price claims.
    KV estimate comes from caller (e.g. calculators.kv_cache). Theoretical."""
    if gpu_vram_gib <= 0:
        raise ValueError("gpu_vram_gib must be > 0")
    if not (0.0 < gpu_memory_utilization <= 1.0):
        raise ValueError("gpu_memory_utilization must be in (0, 1]")

    required = estimate_required_vram_gib(
        model_weight_gib, kv_cache_gib, activation_overhead_fraction
    )
    usable = gpu_vram_gib * gpu_memory_utilization
    headroom = usable - required

    return GpuFitResult(
        fits=headroom >= 0.0,
        required_vram_gib=required,
        usable_vram_gib=usable,
        headroom_gib=headroom,
        formula=FORMULA_LABEL,
        assumptions=[
            f"gpu_memory_utilization={gpu_memory_utilization:.2f}",
            f"activation_overhead_fraction={activation_overhead_fraction:.2f}",
            "kv_cache_gib supplied by caller (e.g. calculators.kv_cache)",
            "fit is necessary-but-not-sufficient; does not predict performance",
        ],
    )
