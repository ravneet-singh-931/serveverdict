"""Deterministic theoretical calculators for memory, latency, cost, and fit."""

from serveverdict.calculators.cost import blended_cost, cost_per_1m_tokens
from serveverdict.calculators.gpu_selector import check_gpu_fit, estimate_required_vram_gib
from serveverdict.calculators.kv_cache import calculate_kv_cache_bytes, calculate_kv_cache_gib
from serveverdict.calculators.latency import (
    littles_law_concurrency,
    littles_law_wait_s,
    md1_wait_s,
    mm1_wait_s,
    utilization,
)
from serveverdict.calculators.model_size import calculate_model_weight_gib

__all__ = [
    "calculate_kv_cache_bytes",
    "calculate_kv_cache_gib",
    "calculate_model_weight_gib",
    "blended_cost",
    "cost_per_1m_tokens",
    "check_gpu_fit",
    "estimate_required_vram_gib",
    "littles_law_concurrency",
    "littles_law_wait_s",
    "md1_wait_s",
    "mm1_wait_s",
    "utilization",
]
