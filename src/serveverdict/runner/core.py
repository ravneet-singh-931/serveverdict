"""core.py -- Shared runner internals: run identity, single-request
execution, shed records, engine-metric hooks (D20), and run finalization.

Internal runner module. Labels: nothing here claims "measured" by itself;
drivers pass an explicit confidence_label (mock dry runs MUST pass
"simulated"; real runs pass "measured", decided by the Part 5 CLI).

Client contract (Part 5 clients + chunk 3 tests): the final streamed
chunk's engine_metadata must carry input_tokens, output_tokens, and
token_source ("engine_api" | "mock"). Missing counts fall back to a
chunk-count approximation labeled token_source="tokenizer_fallback" with
a visible note in engine_native (D10: fallback must be clear).
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, List, Optional, Sequence, Tuple

from serveverdict.client.base import BaseInferenceClient, InferenceRequest
from serveverdict.metrics.aggregate import (
    output_len_compliance,
    summarize,
    tps_comparison_caveat,
)
from serveverdict.metrics.engine_metrics import GaugeSampler, counter_delta, filter_names
from serveverdict.metrics.records import MetricStatus, RequestRecord, Summary
from serveverdict.metrics.stats import decode_tps
from serveverdict.quality.checks import (
    evaluate_and_attach,
    quality_pass_rate as compute_quality_pass_rate,
)
from serveverdict.runner.plan import PreparedItem


@dataclass(frozen=True)
class RunIdentity:
    run_id: str
    experiment_id: str
    backend: str
    model_id: str
    model_revision: str
    gpu_name: str
    hardware_class: str
    workload: str
    schedule: str
    seed: int
    repeat_index: int = 0
    arm_order_index: int = 0


@dataclass
class RunResult:
    run_id: str
    experiment_id: str
    workload: str
    schedule: str
    warmup_records: List[RequestRecord] = field(default_factory=list)
    records: List[RequestRecord] = field(default_factory=list)
    # Append-only export source. Closed-loop cells use measured records here;
    # open-loop cells retain every measured arrival here while ``records`` is
    # the steady-window subset used for summaries.
    raw_records: List[RequestRecord] = field(default_factory=list)
    summaries: Dict[str, Summary] = field(default_factory=dict)
    caveats: List[str] = field(default_factory=list)
    engine_metrics_delta: Dict[str, float] = field(default_factory=dict)
    gauge_peak: Dict[str, float] = field(default_factory=dict)
    gauge_mean: Dict[str, float] = field(default_factory=dict)
    offered: Optional[int] = None
    accepted: Optional[int] = None
    offered_rps: Optional[float] = None
    accepted_rps: Optional[float] = None
    aborted_reason: Optional[str] = None


async def execute_request(
    client: BaseInferenceClient,
    prepared: PreparedItem,
    prompt: str,
    identity: RunIdentity,
    request_id: str,
    phase: str,
    timeout_s: float,
    t_enqueue: float,
    now: Callable[[], float] = time.monotonic,
) -> RequestRecord:
    """Run one streaming request -> RequestRecord (D18/D19 timing rules).

    t_enqueue is set by the caller (worker/dispatcher) BEFORE client-side
    prep; t_send is stamped here after the request object is built, so
    client_queue_delay_s captures prompt rendering and event-loop lag (D31).
    t_first_token is stamped on the first chunk with non-empty content
    (D18); empty role chunks do not count. Every offered request that
    reaches this function gets a record: ok, timeout, error, or truncated.
    """
    req = InferenceRequest(
        request_id=request_id,
        prompt=prompt,
        max_tokens=prepared.max_tokens,
        min_tokens=prepared.min_tokens,
        temperature=0.0,
        seed=identity.seed,
    )
    t_send = now()
    parts: List[str] = []
    state: Dict[str, Any] = {"t_first": None, "finish": None}
    meta: Dict[str, Any] = {}

    async def _collect() -> None:
        async for chunk in client.stream_generate(req):
            text = chunk.text or ""
            if text.strip() and state["t_first"] is None:
                state["t_first"] = now()
            parts.append(text)
            if chunk.finish_reason:
                state["finish"] = chunk.finish_reason
            if chunk.engine_metadata:
                meta.update(chunk.engine_metadata)

    status = MetricStatus.OK
    error: Optional[str] = None
    try:
        await asyncio.wait_for(_collect(), timeout=timeout_s)
    except asyncio.TimeoutError:
        status = MetricStatus.TIMEOUT
        error = f"timeout after {timeout_s:.1f}s"
    except asyncio.CancelledError:
        raise
    except Exception as exc:  # engine/client failure is data (D30)
        status = MetricStatus.ERROR
        error = f"{type(exc).__name__}: {exc}"
    t_end = now()

    finish_reason: Optional[str] = state["finish"]
    # truncated = finish_reason "length" when forced length was NOT the
    # intent (brief: truncated means length-cap hit unintentionally).
    intended_length = (prepared.min_tokens is not None
                       and prepared.min_tokens == prepared.max_tokens)
    if (status is MetricStatus.OK and finish_reason == "length"
            and not intended_length):
        status = MetricStatus.TRUNCATED

    input_tokens = meta.get("input_tokens")
    output_tokens = meta.get("output_tokens")
    token_source = meta.get("token_source")
    engine_native: Dict[str, Any] = dict(meta)
    missing_counts = False
    if output_tokens is None:
        output_tokens = sum(1 for p in parts if p.strip())
        missing_counts = True
        engine_native["token_counts_missing"] = True
    if input_tokens is None:
        input_tokens = max(1, len(prompt.split()))
        missing_counts = True
        engine_native["token_counts_missing"] = True
    if token_source is None or (missing_counts and token_source != "mock"):
        token_source = "tokenizer_fallback"
    engine_native["n_chunks"] = len(parts)

    t_first = state["t_first"]
    ttft = (t_first - t_send) if t_first is not None else None
    decode = (t_end - t_first) if t_first is not None else None
    target = prepared.output_tokens_target
    output_len_hit = (int(output_tokens) == target) if target is not None else None

    return RequestRecord(
        run_id=identity.run_id,
        request_id=request_id,
        experiment_id=identity.experiment_id,
        backend=identity.backend,
        model_id=identity.model_id,
        model_revision=identity.model_revision,
        gpu_name=identity.gpu_name,
        hardware_class=identity.hardware_class,
        workload=prepared.workload_id,
        item_id=prepared.item_id,
        phase=phase,
        schedule=identity.schedule,
        repeat_index=identity.repeat_index,
        arm_order_index=identity.arm_order_index,
        t_enqueue=t_enqueue,
        t_send=t_send,
        t_first_token=t_first,
        t_end=t_end,
        client_queue_delay_s=t_send - t_enqueue,
        ttft_s=ttft,
        decode_s=decode,
        service_total_s=t_end - t_send,
        user_total_s=t_end - t_enqueue,
        input_tokens=int(input_tokens),
        output_tokens=int(output_tokens),
        output_tokens_target=target,
        output_len_hit=output_len_hit,
        min_tokens=prepared.min_tokens,
        max_tokens=prepared.max_tokens,
        token_source=token_source,
        decode_tps=decode_tps(int(output_tokens), decode),
        finish_reason=finish_reason,
        status=status,
        error=error,
        output_text="".join(parts) if parts else None,
        engine_native=engine_native,
    )


def make_shed_record(
    identity: RunIdentity,
    prepared: PreparedItem,
    request_id: str,
    phase: str,
    t_enqueue: float,
    reason: str,
    token_source: str = "tokenizer_fallback",
) -> RequestRecord:
    """client_shed record: offered but never sent (D25 excess arrivals).
    Carries the planned item for audit; zero durations, never dropped."""
    return RequestRecord(
        run_id=identity.run_id,
        request_id=request_id,
        experiment_id=identity.experiment_id,
        backend=identity.backend,
        model_id=identity.model_id,
        model_revision=identity.model_revision,
        gpu_name=identity.gpu_name,
        hardware_class=identity.hardware_class,
        workload=prepared.workload_id,
        item_id=prepared.item_id,
        phase=phase,
        schedule=identity.schedule,
        repeat_index=identity.repeat_index,
        arm_order_index=identity.arm_order_index,
        t_enqueue=t_enqueue,
        t_send=t_enqueue,
        t_first_token=None,
        t_end=t_enqueue,
        client_queue_delay_s=0.0,
        ttft_s=None,
        decode_s=None,
        service_total_s=0.0,
        user_total_s=0.0,
        input_tokens=0,
        output_tokens=0,
        output_tokens_target=prepared.output_tokens_target,
        output_len_hit=None,
        min_tokens=prepared.min_tokens,
        max_tokens=prepared.max_tokens,
        token_source=token_source,
        decode_tps=None,
        finish_reason=None,
        status=MetricStatus.CLIENT_SHED,
        error=reason,
        output_text=None,
        engine_native={"shed": reason, "token_counts_missing": True},
    )


def collapse_by_base_name(metrics: Dict[str, float]) -> Dict[str, float]:
    """Sum labeled series under their base metric name (gauge label lock:
    parsed gauge keys may carry labels; sample/report by base name)."""
    out: Dict[str, float] = {}
    for key, value in metrics.items():
        base = key.split("{")[0]
        out[base] = out.get(base, 0.0) + value
    return out


class EngineMetricsHooks:
    """Run-level engine metric capture (D20).

    Counters: cumulative; snapshot_pre after warmup, snapshot_post at
    measured-phase end; per-label canonical-key deltas only. A negative
    delta adds a caveat (restart/reset) -- never hidden.
    Gauges: 1-second samples during the measured phase, collapsed to base
    names; report peak and mean. Metric names are TODO_VERIFY_DAY1 (D26)
    and live in configs/smoke.yaml.
    """

    def __init__(
        self,
        fetch_metrics_fn: Callable[[], Awaitable[Dict[str, float]]],
        counter_names: Sequence[str] = (),
        gauge_names: Sequence[str] = (),
        interval_s: float = 1.0,
    ):
        self._fetch = fetch_metrics_fn
        self._counter_names = tuple(counter_names)
        self._gauge_names = tuple(gauge_names)
        self._interval_s = interval_s
        self._pre: Optional[Dict[str, float]] = None
        self._delta: Dict[str, float] = {}
        self._sampler: Optional[GaugeSampler] = None
        self._gauge_task: Optional[asyncio.Task] = None
        self._caveats: List[str] = []

    async def snapshot_pre(self) -> None:
        self._pre = filter_names(await self._fetch(), self._counter_names)

    async def start_gauges(self, max_duration_s: float = 7200.0) -> None:
        if not self._gauge_names:
            return
        self._sampler = GaugeSampler(self._gauge_names)

        async def _fetch_collapsed() -> Dict[str, float]:
            return collapse_by_base_name(await self._fetch())

        self._gauge_task = asyncio.create_task(
            self._sampler.run(_fetch_collapsed, max_duration_s, self._interval_s))

    async def stop_gauges(self) -> None:
        if self._gauge_task is not None:
            self._gauge_task.cancel()
            await asyncio.gather(self._gauge_task, return_exceptions=True)
            self._gauge_task = None

    async def snapshot_post(self) -> None:
        post = filter_names(await self._fetch(), self._counter_names)
        self._delta = counter_delta(self._pre or {}, post)
        for key, value in self._delta.items():
            if value < 0:
                self._caveats.append(
                    f"engine counter {key} decreased by {value:.0f} "
                    "(engine restart or counter reset?); delta kept as-is")

    def results(
        self,
    ) -> Tuple[Dict[str, float], Dict[str, float], Dict[str, float], List[str]]:
        peak: Dict[str, float] = {}
        mean: Dict[str, float] = {}
        if self._sampler is not None:
            peak, mean = self._sampler.summarize()
        return self._delta, peak, mean, list(self._caveats)


def finalize_run(
    identity: RunIdentity,
    records: Sequence[RequestRecord],
    items_by_id: Dict[str, dict],
    confidence_label: str,
    *,
    slo_key_by_workload: Dict[str, Optional[str]],
    slo_row_resolver: Optional[Callable[[Optional[str]], Optional[dict]]] = None,
    offered: Optional[int] = None,
    offered_rps: Optional[float] = None,
    accepted_rps: Optional[float] = None,
    cache_hit_rate: Optional[float] = None,
    engine_metrics_delta: Optional[Dict[str, float]] = None,
    gauge_peak: Optional[Dict[str, float]] = None,
    gauge_mean: Optional[Dict[str, float]] = None,
    error_rate_max: Optional[float] = None,
    extra_caveats: Optional[List[str]] = None,
) -> Tuple[List[RequestRecord], Dict[str, Summary], List[str]]:
    """Attach quality (ok-only, chunk 1 checks), then build per-workload
    Summaries. Goodput uses slo_key; mixed resolves per item via the
    routing map (slo_key_by_workload) and gets one Summary per routed
    workload plus an overall Summary with goodput not evaluated (caveat).
    Denominators are never silently shrunk: quality coverage gaps and
    groups without ok records become caveats.
    """
    attached = list(evaluate_and_attach(records, items_by_id))
    caveats: List[str] = list(extra_caveats or [])

    measured = [r for r in attached if r.phase == "measured"]
    ok_measured = [r for r in measured if r.status == MetricStatus.OK]
    evaluated = [r for r in ok_measured if r.quality is not None]
    if len(evaluated) < len(ok_measured):
        caveats.append(
            f"quality evaluated on {len(evaluated)} of {len(ok_measured)} ok "
            "measured requests (missing item or quality); quality_pass_rate "
            f"denominator = {len(evaluated)}")
    qpr = compute_quality_pass_rate(measured)

    compliance = output_len_compliance(attached)
    tps_caveat = tps_comparison_caveat(compliance)
    if tps_caveat:
        caveats.append(tps_caveat)

    def _row(slo_key: Optional[str]) -> Optional[dict]:
        return slo_row_resolver(slo_key) if slo_row_resolver else None

    groups: Dict[str, List[RequestRecord]] = {}
    for r in measured:
        groups.setdefault(r.workload, []).append(r)

    summaries: Dict[str, Summary] = {}
    for workload_id in sorted(groups):
        recs = groups[workload_id]
        if not any(r.status == MetricStatus.OK for r in recs):
            caveats.append(
                f"workload {workload_id}: no ok measured records; Summary omitted")
            continue
        group_qpr = compute_quality_pass_rate(recs)
        group_compliance = output_len_compliance(recs)
        if group_qpr is None:
            caveats.append(
                f"workload {workload_id}: quality denominator is incomplete; "
                "quality_pass_rate=None"
            )
        summaries[workload_id] = summarize(
            run_id=identity.run_id,
            experiment_id=identity.experiment_id,
            backend=identity.backend,
            workload=workload_id,
            records=recs,
            confidence_label=confidence_label,
            slo_row=_row(slo_key_by_workload.get(workload_id)),
            error_rate_max=error_rate_max,
            offered=len(recs),
            offered_rps=offered_rps,
            accepted_rps=accepted_rps,
            cache_hit_rate=cache_hit_rate,
            engine_metrics_delta=engine_metrics_delta,
            gauge_peak=gauge_peak,
            gauge_mean=gauge_mean,
            quality_pass_rate=group_qpr,
            output_len_compliance_rate=group_compliance,
            extra_caveats=caveats,
        )
    if len(summaries) > 1:
        # mixed: overall summary; per-item SLOs live in the group summaries
        if any(r.status == MetricStatus.OK for r in measured):
            summaries[identity.workload] = summarize(
                run_id=identity.run_id,
                experiment_id=identity.experiment_id,
                backend=identity.backend,
                workload=identity.workload,
                records=measured,
                confidence_label=confidence_label,
                slo_row=None,
                error_rate_max=error_rate_max,
                offered=offered if offered is not None else len(measured),
                offered_rps=offered_rps,
                accepted_rps=accepted_rps,
                cache_hit_rate=cache_hit_rate,
                engine_metrics_delta=engine_metrics_delta,
                gauge_peak=gauge_peak,
                gauge_mean=gauge_mean,
                quality_pass_rate=qpr,
                output_len_compliance_rate=compliance,
                extra_caveats=caveats,
            )
        else:
            caveats.append("no ok measured records overall; overall Summary omitted")
    return attached, summaries, caveats
