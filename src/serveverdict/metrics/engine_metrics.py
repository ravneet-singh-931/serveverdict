"""engine_metrics.py -- vLLM /metrics parsing, counter deltas, gauge sampling (D20).

Counters are cumulative: snapshot after warmup (pre) and at measured-phase
end (post); use per-label deltas only. Gauges are sampled every 1 second
during the measured phase; report peak and mean.
Metric names are TODO_VERIFY_DAY1 against the pinned version (D26).
"""

from __future__ import annotations

import asyncio
import re
import time
from typing import Awaitable, Callable, Dict, List, Optional, Sequence, Tuple

_METRIC_RE = re.compile(r"^([a-zA-Z_:][a-zA-Z0-9_:]*)(?:\{(.*)\})?\s+([-\d.eE+]+)")
_LABEL_RE = re.compile(r'([a-zA-Z_][a-zA-Z0-9_]*)="([^"]*)"')


def _canonical_key(name: str, labels: Optional[str]) -> str:
    if not labels:
        return name
    pairs = sorted(_LABEL_RE.findall(labels))
    return name + "{" + ",".join(f"{k}={v}" for k, v in pairs) + "}"


def parse_prometheus_text(text: str) -> Dict[str, float]:
    """Parse Prometheus text exposition. Key = name + canonical sorted labels."""
    out: Dict[str, float] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = _METRIC_RE.match(line)
        if not m:
            continue
        name, labels, value = m.group(1), m.group(2), m.group(3)
        try:
            out[_canonical_key(name, labels)] = float(value)
        except ValueError:
            continue
    return out


def counter_delta(pre: Dict[str, float], post: Dict[str, float]) -> Dict[str, float]:
    """Per-label cumulative counter delta (D20). Counters only in post get pre=0."""
    keys = set(pre) | set(post)
    return {k: float(post.get(k, 0.0)) - float(pre.get(k, 0.0)) for k in sorted(keys)}


def filter_names(metrics: Dict[str, float], names: Sequence[str]) -> Dict[str, float]:
    """Subset a parsed metrics dict to the given names (any label set)."""
    prefixes = tuple(names)
    return {k: v for k, v in metrics.items() if k.split("{")[0] in prefixes}


class GaugeSampler:
    """Samples gauge values during the measured phase (D20).

    Wiring (Part 5): fetch_fn = GET /metrics -> parse_prometheus_text ->
    filter_names(gauge names). summarize() returns (peak, mean).
    """

    def __init__(self, gauge_names: Sequence[str]):
        self.gauge_names = list(gauge_names)
        self._samples: List[Tuple[float, Dict[str, float]]] = []

    def record(self, values: Dict[str, float], t: Optional[float] = None) -> None:
        t = time.monotonic() if t is None else t
        row = {n: float(values[n]) for n in self.gauge_names if n in values}
        self._samples.append((t, row))

    def summarize(self) -> Tuple[Dict[str, float], Dict[str, float]]:
        if not self._samples:
            return {}, {}
        peak: Dict[str, float] = {}
        mean: Dict[str, float] = {}
        for name in self.gauge_names:
            vals = [row[name] for _t, row in self._samples if name in row]
            if not vals:
                continue
            peak[name] = max(vals)
            mean[name] = sum(vals) / len(vals)
        return peak, mean

    async def run(
        self,
        fetch_fn: Callable[[], Awaitable[Dict[str, float]]],
        duration_s: float,
        interval_s: float = 1.0,
    ) -> None:
        end = time.monotonic() + duration_s
        while time.monotonic() < end:
            try:
                self.record(await fetch_fn())
            except Exception:
                pass  # a missed scrape is data, not a crash
            remaining = end - time.monotonic()
            if remaining <= 0:
                break
            await asyncio.sleep(min(interval_s, remaining))
