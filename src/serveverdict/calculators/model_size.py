"""model_size.py -- Model weight memory calculator by parameter count and quantization.

Formula:
  weight_gib = (param_count * bits_per_weight / 8) / (1024^3)

Test Vector (Qwen2.5-7B, 7.62B params, FP16):
  (7.62e9 * 16 / 8) / (1024^3) = 14.193 GiB.
"""

from __future__ import annotations


def calculate_model_weight_gib(
    param_count: float,
    bits_per_weight: float = 16.0,
    overhead_factor: float = 1.0,
) -> float:
    """Calculate raw model weight memory footprint in GiB.

    Args:
        param_count: Total parameter count (e.g. 7.62e9 for Qwen2.5-7B).
        bits_per_weight: Precision bits (16 for FP16, 4 for AWQ/Q4, etc.).
        overhead_factor: Multiplier for scale/quantization metadata (default 1.0).
    """
    total_bytes = (param_count * (bits_per_weight / 8.0)) * overhead_factor
    return total_bytes / (1024 ** 3)
