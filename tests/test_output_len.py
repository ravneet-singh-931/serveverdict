from serveverdict.metrics.aggregate import output_len_compliance, tps_comparison_caveat
from serveverdict.metrics.records import MetricStatus
from tests.helpers import make_record


def test_output_len_compliance_and_tps_caveat():
    hit = make_record(output_tokens_target=16, output_len_hit=True)
    miss = make_record(request_id="miss", output_tokens_target=16, output_len_hit=False)
    warmup = make_record(
        request_id="warm", phase="warmup", output_tokens_target=16, output_len_hit=False
    )
    non_ok = make_record(
        request_id="err", status=MetricStatus.ERROR, output_tokens_target=16,
        output_len_hit=False,
    )
    assert output_len_compliance([hit, miss, warmup, non_ok]) == 0.5
    assert output_len_compliance([hit]) == 1.0
    assert output_len_compliance([make_record()]) is None
    assert "TPS comparison caveat" in tps_comparison_caveat(0.5)
    assert tps_comparison_caveat(0.8) is None
    assert tps_comparison_caveat(None) is None
