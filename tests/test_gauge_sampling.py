import pytest

from serveverdict.metrics.engine_metrics import GaugeSampler


def test_gauge_peak_mean_and_empty():
    sampler = GaugeSampler(["kv", "waiting"])
    assert sampler.summarize() == ({}, {})
    sampler.record({"kv": 0.2, "waiting": 1}, t=0.0)
    sampler.record({"kv": 0.8, "waiting": 3}, t=1.0)
    peak, mean = sampler.summarize()
    assert peak == {"kv": 0.8, "waiting": 3}
    assert mean["kv"] == pytest.approx(0.5)
    assert mean["waiting"] == pytest.approx(2.0)


@pytest.mark.asyncio
async def test_gauge_sampler_run_uses_supplied_fetch():
    sampler = GaugeSampler(["kv"])
    values = iter([0.1, 0.3, 0.5])

    async def fetch():
        return {"kv": next(values, 0.5)}

    await sampler.run(fetch, duration_s=0.025, interval_s=0.005)
    peak, mean = sampler.summarize()
    assert peak["kv"] >= 0.1
    assert mean["kv"] >= 0.1
