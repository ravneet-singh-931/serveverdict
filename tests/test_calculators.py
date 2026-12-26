"""tests/test_calculators.py -- Unit tests for KV cache and model size calculators against exact test vectors."""

import pytest
from serveverdict.calculators.kv_cache import calculate_kv_cache_bytes, calculate_kv_cache_gib
from serveverdict.calculators.model_size import calculate_model_weight_gib


def test_kv_cache_test_vector_qwen_7b():
    """Verify Qwen2.5-7B test vector: 28 layers, 4 KV heads, head_dim 128, float16.

    Calculated:
      bytes_per_token = 2 * 28 * 4 * 128 * 2 = 57,344 bytes.
      8 concurrent * 4096 context = 1.75 GiB.
    """
    bytes_per_token = calculate_kv_cache_bytes(
        num_layers=28,
        num_kv_heads=4,
        head_dim=128,
        dtype="float16",
    )
    assert bytes_per_token == 57344

    gib = calculate_kv_cache_gib(
        num_layers=28,
        num_kv_heads=4,
        head_dim=128,
        context_tokens=4096,
        concurrency=8,
        dtype="float16",
    )
    assert round(gib, 4) == 1.7500


def test_model_size_test_vector_qwen_7b_fp16():
    """Verify Qwen2.5-7B FP16 weight size: 7.62B parameters -> 14.193 GiB."""
    gib = calculate_model_weight_gib(param_count=7.62e9, bits_per_weight=16.0)
    assert round(gib, 2) == 14.19


def test_kv_cache_unsupported_dtype():
    with pytest.raises(ValueError, match="Unsupported dtype"):
        calculate_kv_cache_bytes(
            num_layers=28,
            num_kv_heads=4,
            head_dim=128,
            dtype="invalid_precision",
        )
