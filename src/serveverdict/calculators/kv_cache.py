"""kv_cache.py -- Deterministic KV cache memory formulas.

Formula:
  bytes_per_token = 2 (K+V) * num_layers * num_kv_heads * head_dim * bytes_per_element
  total_bytes = bytes_per_token * context_length * concurrency

Test Vector (Qwen2.5-7B, float16):
  28 layers, 4 KV heads, head_dim 128, 2 bytes/element:
  2 * 28 * 4 * 128 * 2 = 57,344 bytes/token.
  8 concurrent * 4096 context = 1,879,048,192 bytes = 1.75 GiB.
"""

from __future__ import annotations


def calculate_kv_cache_bytes(
    num_layers: int,
    num_kv_heads: int,
    head_dim: int,
    dtype: str = "float16",
) -> int:
    """Calculate KV cache footprint per token in bytes (both K and V vectors)."""
    dtype_map = {
        "float32": 4,
        "float16": 2,
        "bfloat16": 2,
        "fp8": 1,
        "int8": 1,
        "int4": 0.5,
    }
    if dtype not in dtype_map:
        raise ValueError(f"Unsupported dtype: {dtype}. Must be one of {list(dtype_map.keys())}")

    bytes_per_element = dtype_map[dtype]
    # 2 accounts for separate Key and Value caches
    bytes_per_token = 2 * num_layers * num_kv_heads * head_dim * bytes_per_element
    return int(bytes_per_token)


def calculate_kv_cache_gib(
    num_layers: int,
    num_kv_heads: int,
    head_dim: int,
    context_tokens: int,
    concurrency: int = 1,
    dtype: str = "float16",
) -> float:
    """Calculate total KV cache memory required in GiB (binary gigabytes)."""
    bytes_per_token = calculate_kv_cache_bytes(
        num_layers=num_layers,
        num_kv_heads=num_kv_heads,
        head_dim=head_dim,
        dtype=dtype,
    )
    total_bytes = bytes_per_token * context_tokens * concurrency
    return total_bytes / (1024 ** 3)
