my ai reached its limit after this prompt

Part 4 of 6 — chunk 1 of 3 (metrics + quality). Runners in chunk 2, tests in chunk 3. Locks honored: prefix cache OFF for non-B8 (config-level, Part 3), runner sets `item_id`/`output_text`, `slo_key` resolves SLO, Summary counts + explicit `confidence_label`, no measured claims.

### `src/serveverdict/metrics/__init__.py` (replaces Part 3 version)

```python
"""Metrics schemas, records, aggregation, stats, and engine metric parsing."""

from serveverdict.metrics.aggregate import (
    output_len_compliance,
    summarize,
    tps_comparison_caveat,
)
from serveverdict.metrics.engine_metrics import (
    GaugeSampler,
    counter_delta,
    parse_prometheus_text,
)
from serveverdict.metrics.records import (
    MetricStatus,
    QualityResult,
    RequestRecord,
    RunManifest,
    Summary,
    VerdictCard,
)
from serveverdict.metrics.stats import (
    bootstrap_delta_ci,
    bootstrap_mean_ci,
    ci_excludes_zero,
    decode_tps,
    percentile,
)

__all__ = [
    "MetricStatus", "QualityResult", "RequestRecord", "RunManifest",
    "Summary", "VerdictCard",
    "output_len_compliance", "summarize", "tps_comparison_caveat",
    "GaugeSampler", "counter_delta", "parse_prometheus_text",
    "bootstrap_delta_ci", "bootstrap_mean_ci", "ci_excludes_zero",
    "decode_tps", "percentile",
]
```

### `src/serveverdict/metrics/stats.py`

```python
"""stats.py -- Deterministic statistics: percentiles, bootstrap CI, TPS (D22, D24).

Labels: function outputs are labeled by the caller ("derived" when computed
from measured records; "calculated" for synthetic inputs). Nothing here is
"measured".
"""

from __future__ import annotations

from typing import Optional, Sequence, Tuple

import numpy as np


def percentile(values: Sequence[float], q: float) -> Optional[float]:
    """Linear-interpolation percentile. q in [0, 100]. None for empty input."""
    if not values:
        return None
    if not 0.0 <= q <= 100.0:
        raise ValueError(f"q must be in [0, 100], got {q}")
    arr = np.asarray(values, dtype=float)
    return float(np.percentile(arr, q, method="linear"))


def decode_tps(output_tokens: Optional[int], decode_s: Optional[float]) -> Optional[float]:
    """D22: decode_tps = (output_tokens - 1) / decode_s; None if output_tokens < 2."""
    if output_tokens is None or output_tokens < 2:
        return None
    if decode_s is None or decode_s <= 0:
        return None
    return (output_tokens - 1) / decode_s


def bootstrap_mean_ci(
    values: Sequence[float],
    n_resamples: int = 2000,
    seed: int = 0,
    alpha: float = 0.05,
) -> Optional[Tuple[float, float]]:
    """Seeded bootstrap CI for the mean. Deterministic for a given seed."""
    arr = np.asarray(list(values), dtype=float)
    if arr.size == 0:
        return None
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, arr.size, size=(n_resamples, arr.size))
    means = arr[idx].mean(axis=1)
    lo = float(np.quantile(means, alpha / 2))
    hi = float(np.quantile(means, 1.0 - alpha / 2))
    return lo, hi


def bootstrap_delta_ci(
    a: Sequence[float],
    b: Sequence[float],
    n_resamples: int = 2000,
    seed: int = 0,
    alpha: float = 0.05,
) -> Optional[Tuple[float, float]]:
    """Seeded bootstrap CI on mean(a) - mean(b) (arm delta, D24). Independent resampling."""
    arr_a = np.asarray(list(a), dtype=float)
    arr_b = np.asarray(list(b), dtype=float)
    if arr_a.size == 0 or arr_b.size == 0:
        return None
    rng = np.random.default_rng(seed)
    ia = rng.integers(0, arr_a.size, size=(n_resamples, arr_a.size))
    ib = rng.integers(0, arr_b.size, size=(n_resamples, arr_b.size))
    deltas = arr_a[ia].mean(axis=1) - arr_b[ib].mean(axis=1)
    lo = float(np.quantile(deltas, alpha / 2))
    hi = float(np.quantile(deltas, 1.0 - alpha / 2))
    return lo, hi


def ci_excludes_zero(ci: Optional[Tuple[float, float]]) -> bool:
    """Effect can be called only if the CI on the delta excludes 0 (D24)."""
    if ci is None:
        return False
    lo, hi = ci
    return (lo > 0.0) or (hi < 0.0)
```

### `src/serveverdict/metrics/aggregate.py`

```python
"""aggregate.py -- RequestRecord list -> Summary (D19-D23).

Ok-only percentiles; errors/timeouts/sheds counted separately; goodput from
the workload's SLO row (resolved via slo_key by the caller); TPS SLO applies
only when output_tokens >= 8; confidence_label is required, never defaulted.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

from serveverdict.metrics.records import MetricStatus, RequestRecord, Summary
from serveverdict.metrics.stats import percentile


def _slo_pass(record: RequestRecord, slo_row: dict) -> bool:
    ttft_max = slo_row.get("ttft_max_s")
    if ttft_max is not None and record.ttft_s is not None and record.ttft_s > ttft_max:
        return False
    total_max = slo_row.get("total_max_s")
    if total_max is not None and record.service_total_s > total_max:
        return False
    tps_min = slo_row.get("decode_tps_min")
    if (tps_min is not None and record.output_tokens is not None
            and record.output_tokens >= 8 and record.decode_tps is not None
            and record.decode_tps < tps_min):
        return False
    return True


def output_len_compliance(records: Sequence[RequestRecord]) -> Optional[float]:
    """D17: share of ok measured requests with a target that hit the target."""
    recs = [r for r in records
            if r.phase == "measured" and r.status == MetricStatus.OK
            and r.output_tokens_target is not None]
    if not recs:
        return None
    return sum(1 for r in recs if r.output_len_hit) / len(recs)


def tps_comparison_caveat(compliance: Optional[float], threshold: float = 0.8) -> Optional[str]:
    """D17: below 0.8 compliance, TPS comparisons need a caveat."""
    if compliance is not None and compliance < threshold:
        return (f"output_len_compliance {compliance:.2f} below {threshold}; "
                "TPS comparison caveat required (D17)")
    return None


def summarize(
    run_id: str,
    experiment_id: str,
    backend: str,
    workload: str,
    records: Sequence[RequestRecord],
    confidence_label: str,
    slo_row: Optional[dict] = None,
    error_rate_max: Optional[float] = None,
    offered: Optional[int] = None,
    offered_rps: Optional[float] = None,
    accepted_rps: Optional[float] = None,
    cache_hit_rate: Optional[float] = None,
    engine_metrics_delta: Optional[Dict[str, float]] = None,
    gauge_peak: Optional[Dict[str, float]] = None,
    gauge_mean: Optional[Dict[str, float]] = None,
    quality_pass_rate: Optional[float] = None,
    extra_caveats: Optional[List[str]] = None,
) -> Summary:
    """Aggregate measured-phase records into a Summary. Refuses empty ok set."""
    measured = [r for r in records if r.phase == "measured"]
    ok = [r for r in measured if r.status == MetricStatus.OK]
    if not ok:
        raise ValueError("no ok measured records; refusing to build Summary")

    n = len(measured)
    offered_n = offered if offered is not None else n

    def _vals(field: str) -> List[float]:
        return [v for v in (getattr(r, field) for r in ok) if v is not None]

    ttft = _vals("ttft_s")
    service = _vals("service_total_s")
    user = _vals("user_total_s")
    tps = _vals("decode_tps")

    window = max(r.t_end for r in ok) - min(r.t_send for r in ok)
    out_total = sum(r.output_tokens for r in ok)
    in_total = sum(r.input_tokens for r in ok)
    aggregate_tps = (out_total / window) if window > 0 else 0.0
    rps = (len(ok) / window) if window > 0 else 0.0

    def _rate(status: MetricStatus) -> float:
        return sum(1 for r in measured if r.status == status) / n

    error_rate = _rate(MetricStatus.ERROR)
    timeout_rate = _rate(MetricStatus.TIMEOUT)
    shed_rate = _rate(MetricStatus.CLIENT_SHED)

    caveats: List[str] = list(extra_caveats or [])
    if slo_row is not None:
        passed = sum(1 for r in ok if _slo_pass(r, slo_row))
        goodput = passed / offered_n if offered_n else 0.0
    else:
        goodput = 0.0
        caveats.append("goodput not evaluated: no SLO row provided")
    if error_rate_max is not None and error_rate > error_rate_max:
        caveats.append(f"error_rate {error_rate:.3f} above SLO max {error_rate_max}")

    return Summary(
        run_id=run_id,
        experiment_id=experiment_id,
        backend=backend,
        workload=workload,
        n_requests=n,
        n_ok=len(ok),
        input_tokens_total=in_total,
        output_tokens_total=out_total,
        ttft_p50=percentile(ttft, 50),
        ttft_p95=percentile(ttft, 95),
        ttft_max=max(ttft) if ttft else None,
        service_total_p50=percentile(service, 50),
        service_total_p95=percentile(service, 95),
        service_total_max=max(service),
        user_total_p50=percentile(user, 50),
        user_total_p95=percentile(user, 95),
        user_total_max=max(user),
        decode_tps_p50=percentile(tps, 50),
        decode_tps_p95=percentile(tps, 95),
        aggregate_tps=aggregate_tps,
        rps=rps,
        offered_rps=offered_rps,
        accepted_rps=accepted_rps,
        goodput=goodput,
        error_rate=error_rate,
        timeout_rate=timeout_rate,
        shed_rate=shed_rate,
        cache_hit_rate=cache_hit_rate,
        engine_metrics_delta=engine_metrics_delta or {},
        gauge_peak=gauge_peak or {},
        gauge_mean=gauge_mean or {},
        quality_pass_rate=quality_pass_rate,
        confidence_label=confidence_label,
        caveats=caveats,
    )
```

### `src/serveverdict/metrics/engine_metrics.py`

```python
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
```

### `src/serveverdict/quality/__init__.py`

```python
"""Deterministic quality checks (D7). No LLM judge."""

from serveverdict.quality.checks import (
    check_output,
    evaluate_and_attach,
    quality_pass_rate,
)

__all__ = ["check_output", "evaluate_and_attach", "quality_pass_rate"]
```

### `src/serveverdict/quality/checks.py`

```python
"""checks.py -- Deterministic output quality checks (D7, Part 2 contract v0).

Contract: quality is evaluated only for status == "ok" requests;
quality_pass_rate = passed_ok / n_ok (non-ok statuses tracked elsewhere).
Candidate text = full concatenated output, leading/trailing whitespace
stripped. All checks receive quality_type and quality_params verbatim from
the item banks.
"""

from __future__ import annotations

import json
import re
import string
from typing import Optional, Sequence

from jsonschema import ValidationError
from jsonschema import validate as _jsonschema_validate

from serveverdict.metrics.records import (
    MetricStatus,
    QualityResult,
    RequestRecord,
)

_PUNCT_TABLE = str.maketrans("", "", string.punctuation)
_FENCE_RE = re.compile(r"```[a-zA-Z0-9_-]*\s*(.*?)```", re.DOTALL)


def _normalize_lower_strip_punct(s: str) -> str:
    return " ".join(s.lower().translate(_PUNCT_TABLE).split())


def check_exact_match(text: str, expected: str, normalize: str = "none") -> QualityResult:
    candidate = text.strip()
    if normalize == "lower_strip_punct":
        cand = _normalize_lower_strip_punct(candidate)
        exp = _normalize_lower_strip_punct(expected)
    else:
        cand, exp = candidate, expected
    passed = cand == exp
    return QualityResult(
        passed=passed,
        quality_type="exact_match",
        score=1.0 if passed else 0.0,
        details={"normalized_candidate": cand, "expected": exp},
    )


def check_required_terms(
    text: str,
    terms: Sequence[str],
    mode: str = "all",
    case_sensitive: bool = False,
) -> QualityResult:
    cand = text if case_sensitive else text.lower()
    matched = {}
    for term in terms:
        t = term if case_sensitive else term.lower()
        matched[term] = t in cand
    passed = any(matched.values()) if mode == "any" else all(matched.values())
    if not text.strip():
        passed = False
    return QualityResult(
        passed=passed,
        quality_type="required_terms",
        score=1.0 if passed else 0.0,
        details={"matched": matched},
    )


def _try_parse_json(text: str):
    try:
        return json.loads(text), False
    except json.JSONDecodeError:
        pass
    for block in _FENCE_RE.findall(text):
        try:
            return json.loads(block), True
        except json.JSONDecodeError:
            continue
    return None, False


def check_json_schema(text: str, schema: dict) -> QualityResult:
    parsed, via_fence = _try_parse_json(text.strip())
    if parsed is None:
        return QualityResult(
            passed=False,
            quality_type="json_schema",
            score=0.0,
            details={"error": "output is not valid JSON", "via_fence": via_fence},
        )
    try:
        _jsonschema_validate(instance=parsed, schema=schema)
    except ValidationError as exc:
        return QualityResult(
            passed=False,
            quality_type="json_schema",
            score=0.0,
            details={"error": f"schema violation: {exc.message}"},
        )
    return QualityResult(
        passed=True,
        quality_type="json_schema",
        score=1.0,
        details={"via_fence": via_fence},
    )


def check_regex_fields(text: str, fields: dict) -> QualityResult:
    results = {name: re.search(pattern, text) is not None
               for name, pattern in fields.items()}
    passed = all(results.values())
    return QualityResult(
        passed=passed,
        quality_type="regex_fields",
        score=1.0 if passed else 0.0,
        details={"fields": results},
    )


def check_output(text: str, item: dict) -> QualityResult:
    """Dispatch on the item's quality_type. item = one JSONL bank entry."""
    qt = item["quality_type"]
    params = item.get("quality_params") or {}
    if qt == "exact_match":
        return check_exact_match(
            text, item.get("expected", ""), params.get("normalize", "none"))
    if qt == "required_terms":
        return check_required_terms(
            text,
            params.get("terms", []),
            params.get("mode", "all"),
            params.get("case_sensitive", False),
        )
    if qt == "json_schema":
        return check_json_schema(text, params.get("schema", {}))
    if qt == "regex_fields":
        return check_regex_fields(text, params.get("fields", {}))
    raise ValueError(f"unknown quality_type: {qt}")


def evaluate_and_attach(
    records: Sequence[RequestRecord],
    items_by_id: dict,
) -> list:
    """Return new records with quality attached for ok requests with a known item."""
    out = []
    for r in records:
        item = items_by_id.get(r.item_id) if r.item_id else None
        if item is not None and r.status == MetricStatus.OK:
            qr = check_output(r.output_text or "", item)
            out.append(r.model_copy(update={"quality": qr}))
        else:
            out.append(r)
    return out


def quality_pass_rate(records: Sequence[RequestRecord]) -> Optional[float]:
    """passed_ok / n_ok over records that carry a quality result; None if none."""
    evaluated = [r for r in records
                 if r.status == MetricStatus.OK and r.quality is not None]
    if not evaluated:
        return None
    return sum(1 for r in evaluated if r.quality.passed) / len(evaluated)
```

Reply CONTINUE for the rest of this part.
