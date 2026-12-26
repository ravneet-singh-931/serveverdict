import pytest

from serveverdict.metrics.records import MetricStatus
from serveverdict.runner.budget import (
    BudgetExceeded,
    RollingTimeoutWatch,
    SessionClock,
    open_loop_budget,
)


def test_open_loop_budget_caps_and_steady_window():
    budget = open_loop_budget(2.0)
    assert budget.max_requests == 360
    assert budget.max_in_flight == 64
    assert budget.timeout_s == 120
    assert budget.steady_window_s == 120


def test_rolling_timeout_watch_threshold_and_min_samples():
    watch = RollingTimeoutWatch(min_samples=3)
    watch.record(MetricStatus.OK, t=0.0)
    assert watch.abort_reason() is None
    watch.record(MetricStatus.TIMEOUT, t=0.1)
    watch.record(MetricStatus.TIMEOUT, t=0.2)
    assert watch.abort_reason() is not None


def test_session_clock_raises_after_budget(monkeypatch):
    clock = SessionClock(max_block_s=10)
    clock._start = 0.0
    monkeypatch.setattr("serveverdict.runner.budget.time.monotonic", lambda: 11.0)
    with pytest.raises(BudgetExceeded):
        clock.check()
