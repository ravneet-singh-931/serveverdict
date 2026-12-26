"""Aggregate request records into labeled, ok-only summaries (D19–D23)."""

from __future__ import annotations

from typing import Dict, List, Optional, Sequence

from serveverdict.metrics.records import MetricStatus, RequestRecord, Summary
from serveverdict.metrics.stats import percentile


def _slo_pass(record: RequestRecord, slo_row: dict) -> bool:
    """Return whether one ok record meets every applicable SLO gate.

    A missing TTFT/TPS value cannot prove an applicable SLO was met.  The
    decode-TPS gate is deliberately skipped for short outputs (<8 tokens).
    """
    ttft_max = slo_row.get("ttft_max_s")
    if ttft_max is not None and (
        record.ttft_s is None or record.ttft_s > ttft_max
    ):
        return False
    total_max = slo_row.get("total_max_s")
    if total_max is not None and record.service_total_s > total_max:
        return False
    tps_min = slo_row.get("decode_tps_min")
    if (
        tps_min is not None
        and record.output_tokens is not None
        and record.output_tokens >= 8
        and (record.decode_tps is None or record.decode_tps < tps_min)
    ):
        return False
    return True


def output_len_compliance(records: Sequence[RequestRecord]) -> Optional[float]:
    """Share of ok measured requests with a target that hit the target."""
    recs = [
        r
        for r in records
        if r.phase == "measured"
        and r.status == MetricStatus.OK
        and r.output_tokens_target is not None
    ]
    if not recs:
        return None
    return sum(1 for r in recs if r.output_len_hit) / len(recs)


def tps_comparison_caveat(
    compliance: Optional[float], threshold: float = 0.8
) -> Optional[str]:
    """Return the D17 caveat when output-length compliance is too low."""
    if compliance is not None and compliance < threshold:
        return (
            f"output_len_compliance {compliance:.2f} below {threshold}; "
            "TPS comparison caveat required (D17)"
        )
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
    output_len_compliance_rate: Optional[float] = None,
    extra_caveats: Optional[List[str]] = None,
) -> Summary:
    """Build a Summary from measured-phase records.

    Percentiles and token aggregates use ok records only.  Error, timeout,
    and shed rates use all measured records.  Goodput always uses the offered
    denominator supplied by the caller (or the measured count by default).
    """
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
    decode = _vals("decode_s")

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
        decode_p50_s=percentile(decode, 50),
        decode_p95_s=percentile(decode, 95),
        decode_max_s=max(decode) if decode else None,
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
        output_len_compliance=output_len_compliance_rate,
        confidence_label=confidence_label,
        caveats=caveats,
    )
