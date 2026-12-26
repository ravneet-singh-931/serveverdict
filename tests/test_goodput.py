import pytest

from serveverdict.metrics.aggregate import summarize
from serveverdict.metrics.records import MetricStatus
from tests.helpers import make_record


SLO = {"ttft_max_s": 1.0, "total_max_s": 2.0, "decode_tps_min": 15.0}


def _non_ok(status):
    return make_record(
        status=status,
        t_first_token=None,
        ttft_s=None,
        decode_s=None,
        decode_tps=None,
        finish_reason=None,
    )


def test_goodput_slo_gates_and_offered_denominator():
    short = make_record(output_tokens=4, decode_tps=0.0)
    long_slow = make_record(request_id="long", output_tokens=16, decode_tps=1.0)
    records = [short, long_slow, _non_ok(MetricStatus.ERROR), _non_ok(MetricStatus.CLIENT_SHED)]
    summary = summarize(
        "run", "b1", "mock", "classifier", records,
        confidence_label="simulated", slo_row=SLO, offered=4,
    )
    # The short output ignores the TPS gate; the long slow output fails it.
    assert summary.goodput == pytest.approx(0.25)
    assert summary.error_rate == pytest.approx(0.25)
    assert summary.shed_rate == pytest.approx(0.25)


def test_goodput_requires_ttft_and_total_latency():
    missing_ttft = make_record(ttft_s=None, t_first_token=None)
    slow_total = make_record(request_id="slow", service_total_s=3.0, user_total_s=3.0)
    summary = summarize(
        "run", "b1", "mock", "classifier", [missing_ttft, slow_total],
        confidence_label="simulated", slo_row=SLO,
    )
    assert summary.goodput == 0.0


def test_goodput_without_slo_is_explicitly_unevaluated():
    summary = summarize(
        "run", "b1", "mock", "classifier", [make_record()],
        confidence_label="simulated",
    )
    assert summary.goodput == 0.0
    assert any("goodput not evaluated" in c for c in summary.caveats)
