import pytest

from serveverdict.metrics.aggregate import summarize
from serveverdict.metrics.records import MetricStatus
from serveverdict.metrics.stats import percentile
from tests.helpers import make_record


def test_percentile_linear_and_empty():
    assert percentile([], 50) is None
    assert percentile([0.0, 10.0], 50) == 5.0
    assert percentile([0.0, 10.0], 95) == 9.5
    with pytest.raises(ValueError):
        percentile([1.0], 101)


def test_summarize_percentiles_are_ok_only():
    ok = make_record()
    error = make_record(
        request_id="err",
        status=MetricStatus.ERROR,
        t_first_token=None,
        ttft_s=None,
        decode_s=None,
        decode_tps=None,
        finish_reason=None,
    )
    timeout = make_record(
        request_id="timeout",
        status=MetricStatus.TIMEOUT,
        t_first_token=None,
        ttft_s=None,
        decode_s=None,
        decode_tps=None,
        finish_reason=None,
    )
    summary = summarize(
        "run",
        "b1",
        "mock",
        "classifier",
        [ok, error, timeout],
        confidence_label="simulated",
    )
    assert summary.n_requests == 3
    assert summary.n_ok == 1
    assert summary.ttft_p50 == 0.2
    assert summary.error_rate == pytest.approx(1 / 3)
    assert summary.timeout_rate == pytest.approx(1 / 3)
