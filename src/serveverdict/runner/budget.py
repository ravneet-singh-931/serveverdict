"""budget.py -- Run caps and abort policies (D25, session block guard).

Labels: guards are policy, not measurements. Numbers mirror the brief:
timeout 120 s, max_in_flight 64, duration 150 s, trim 15/15 s,
max_requests = ceil(1.2 x rate x 150); rolling 30 s timeout rate > 10%
aborts the rate; session blocks aim to stay under 45 minutes.
"""
from __future__ import annotations

import math
import time
from collections import deque
from dataclasses import dataclass
from typing import Optional, Tuple

from serveverdict.metrics.records import MetricStatus


class BudgetExceeded(RuntimeError):
    """Session or block budget exceeded; caller decides how to stop."""


@dataclass(frozen=True)
class RunBudget:
    """Per-cell caps (D25 defaults)."""

    timeout_s: float = 120.0
    max_in_flight: int = 64
    max_requests: Optional[int] = None
    duration_s: float = 150.0
    trim_start_s: float = 15.0
    trim_end_s: float = 15.0

    @property
    def steady_window_s(self) -> float:
        return self.duration_s - self.trim_start_s - self.trim_end_s


def open_loop_budget(
    rate: float, duration_s: float = 150.0, factor: float = 1.2, **overrides
) -> RunBudget:
    """D25: max_requests = ceil(1.2 x rate x duration)."""
    max_requests = math.ceil(factor * rate * duration_s)
    defaults: dict = dict(
        timeout_s=120.0, max_in_flight=64, duration_s=duration_s,
        trim_start_s=15.0, trim_end_s=15.0)
    defaults.update(overrides)
    return RunBudget(max_requests=max_requests, **defaults)


class RollingTimeoutWatch:
    """D25: abort the rate when the rolling 30 s timeout rate exceeds 10%.

    min_samples avoids early noise (documented guard; the brief sets the
    window and threshold only).
    """

    def __init__(self, window_s: float = 30.0, threshold: float = 0.10,
                 min_samples: int = 10):
        self.window_s = window_s
        self.threshold = threshold
        self.min_samples = min_samples
        self._events: "deque[Tuple[float, bool]]" = deque()

    def record(self, status: MetricStatus, t: Optional[float] = None) -> None:
        t = time.monotonic() if t is None else t
        self._events.append((t, status == MetricStatus.TIMEOUT))
        while self._events and self._events[0][0] < t - self.window_s:
            self._events.popleft()

    def abort_reason(self) -> Optional[str]:
        if len(self._events) < self.min_samples:
            return None
        timeouts = sum(1 for _t, is_timeout in self._events if is_timeout)
        rate = timeouts / len(self._events)
        if rate > self.threshold:
            return (f"rolling {self.window_s:.0f}s timeout rate {rate:.2f} "
                    f"exceeds {self.threshold:.0%} (D25)")
        return None


class SessionClock:
    """Wall-clock guard: blocks aim to stay under 45 minutes (brief S10)."""

    def __init__(self, max_block_s: float = 45 * 60.0, label: str = "block"):
        self.max_block_s = max_block_s
        self.label = label
        self._start = time.monotonic()

    @property
    def elapsed_s(self) -> float:
        return time.monotonic() - self._start

    def check(self) -> None:
        if self.elapsed_s > self.max_block_s:
            raise BudgetExceeded(
                f"{self.label} exceeded {self.max_block_s / 60:.0f} min "
                f"({self.elapsed_s / 60:.1f} min elapsed)")
