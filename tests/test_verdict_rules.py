from serveverdict.verdict.rules import evaluate_verdict
from tests.helpers import make_summary


def _summary(**overrides):
    values = {
        "ttft_p95": 0.4,
        "service_total_p95": 1.0,
        "decode_p95_s": 0.4,
        "quality_pass_rate": 1.0,
        "output_len_compliance": 1.0,
        "cache_hit_rate": 0.9,
    }
    values.update(overrides)
    return make_summary(**values)


def test_prefill_verdict_expected_effect_stays_theoretical():
    result = evaluate_verdict(
        _summary(ttft_p95=0.8, decode_p95_s=0.1, cache_hit_rate=None)
    )
    assert result.bottleneck == "prefill"
    assert result.expected_effect.startswith("[theoretical]")
    assert result.confidence == "measured"


def test_inconclusive_data_quality_paths():
    for summary in (
        _summary(n_requests=5, n_ok=5),
        _summary(caveats=["engine counter decreased"]),
        _summary(output_len_compliance=0.5),
        _summary(quality_pass_rate=None),
        _summary(confidence_label="simulated"),
    ):
        result = evaluate_verdict(summary)
        assert result.bottleneck == "inconclusive"
        assert result.expected_effect.startswith("[theoretical]")


def test_no_rule_and_tie_priority():
    assert evaluate_verdict(_summary()).bottleneck == "inconclusive"
    tied = evaluate_verdict(
        _summary(
            ttft_p95=0.9,
            decode_p95_s=0.1,
            cache_hit_rate=None,
            gauge_peak={"gpu_cache_usage_factor": 0.9},
        )
    )
    # KV and prefill both have strength .9; RULE_PRIORITY puts KV first.
    assert tied.bottleneck == "kv_capacity"
    assert tied.expected_effect.startswith("[theoretical]")
