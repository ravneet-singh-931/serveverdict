import pytest

from serveverdict.calculators.cost import blended_cost, cost_per_1m_tokens
from serveverdict.calculators.gpu_selector import check_gpu_fit
from serveverdict.calculators.kv_cache import calculate_kv_cache_bytes
from serveverdict.calculators.latency import (
    littles_law_concurrency,
    littles_law_wait_s,
    md1_wait_s,
    mm1_wait_s,
)


def test_latency_formulas_and_instability():
    assert mm1_wait_s(0.5, 1.0).value_s == pytest.approx(1.0)
    assert md1_wait_s(0.5, 1.0).value_s == pytest.approx(0.5)
    unstable = mm1_wait_s(1.0, 1.0)
    assert unstable.unstable is True
    assert unstable.value_s is None
    assert littles_law_concurrency(2.0, 3.0).value_s == 6.0
    assert littles_law_wait_s(6.0, 2.0).value_s == 3.0


def test_blended_cost_uses_blended_throughput_not_weighted_unit_costs():
    result = blended_cost(3600.0, 100.0, 300.0, input_share=0.5)
    # blended rate = 200 tokens/s; 3600 / (200 * 3600) * 1e6 = 5000.
    assert result.cost_per_1m_blended_tokens_usd == pytest.approx(5000.0)
    assert result.cost_per_1m_input_tokens_usd == pytest.approx(10000.0)
    assert result.cost_per_1m_output_tokens_usd == pytest.approx(3333.3333333333)
    assert blended_cost(3600.0, 0.0, 0.0).cost_per_1m_blended_tokens_usd is None
    assert cost_per_1m_tokens(0.0, 10.0) == 0.0
    with pytest.raises(ValueError):
        blended_cost(3600.0, -1.0, 10.0)


def test_gpu_fit_and_positional_kv_signature():
    fit = check_gpu_fit(16.0, 10.0, 2.0, gpu_memory_utilization=0.9)
    assert fit.required_vram_gib == pytest.approx(13.2)
    assert fit.usable_vram_gib == pytest.approx(14.4)
    assert fit.headroom_gib == pytest.approx(1.2)
    assert fit.fits is True
    assert calculate_kv_cache_bytes(28, 4, 128, "float16") == 57344
    with pytest.raises(ValueError):
        check_gpu_fit(16.0, 10.0, 2.0, gpu_memory_utilization=0.0)
