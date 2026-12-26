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
