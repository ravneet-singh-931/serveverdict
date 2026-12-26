import pytest

from serveverdict.metrics.engine_metrics import (
    counter_delta,
    filter_names,
    parse_prometheus_text,
)


def test_prometheus_parse_and_counter_deltas():
    pre = parse_prometheus_text(
        '# comment\nrequests_total{method="POST",code="200"} 4\n'
        'cache_usage 0.2\n'
    )
    post = parse_prometheus_text(
        'requests_total{code="200",method="POST"} 9\n'
        'requests_total{code="500",method="POST"} 2\n'
        'cache_usage 0.4\n'
    )
    key = "requests_total{code=200,method=POST}"
    assert pre[key] == 4
    delta = counter_delta(pre, post)
    assert delta[key] == 5
    assert delta["requests_total{code=500,method=POST}"] == 2
    assert delta["cache_usage"] == pytest.approx(0.2)
    assert filter_names(post, ["cache_usage"]) == {"cache_usage": 0.4}


def test_negative_counter_delta_is_preserved():
    assert counter_delta({"x": 10}, {"x": 3}) == {"x": -7}
