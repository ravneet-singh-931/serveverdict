"""closed_loop.py -- Closed-loop runner and the standard measured cell.

Closed loop: a fixed number of requests in flight; a new one starts when
one finishes. Worker model: t_enqueue is stamped when the worker picks the
request; prompt rendering happens before t_send, so client_queue_delay_s
captures client-side prep and event-loop lag (D31 contention signal).
Drivers take an explicit confidence_label; mock dry runs MUST pass
"simulated" (no measured claims).
"""
from __future__ import annotations

import asyncio
import itertools
import time
from typing import Callable, Dict, List, Optional, Tuple

from serveverdict.client.base import BaseInferenceClient
from serveverdict.metrics.records import MetricStatus, RequestRecord
from serveverdict.metrics.stats import percentile
from serveverdict.runner.budget import BudgetExceeded, SessionClock
from serveverdict.runner.core import (
    EngineMetricsHooks,
    RunIdentity,
    RunResult,
    execute_request,
    finalize_run,
)
from serveverdict.runner.plan import PromptRenderer, WorkloadPlanner
from serveverdict.runner.warmup import run_warmup


async def run_closed_loop(
    client: BaseInferenceClient,
    planner: WorkloadPlanner,
    renderer: PromptRenderer,
    identity: RunIdentity,
    *,
    n_requests: int,
    concurrency: int,
    timeout_s: float,
    phase: str = "measured",
    session_clock: Optional[SessionClock] = None,
    on_record: Optional[Callable[[RequestRecord], None]] = None,
) -> Tuple[List[RequestRecord], Optional[str]]:
    """Returns (records, aborted_reason). Every offered request gets a
    record. Item selection is a pure function of the request index."""
    if concurrency < 1:
        raise ValueError("concurrency must be >= 1")
    if n_requests < 1:
        raise ValueError("n_requests must be >= 1")
    records: List[RequestRecord] = []
    counter = itertools.count()
    state: Dict[str, Optional[str]] = {"stop": None}

    async def _worker() -> None:
        while state["stop"] is None:
            i = next(counter)  # event-loop-atomic: no await between read/use
            if i >= n_requests:
                return
            if session_clock is not None:
                try:
                    session_clock.check()
                except BudgetExceeded as exc:
                    state["stop"] = f"session budget: {exc}"
                    return
            prepared = planner.prepare(i)
            t_enqueue = time.monotonic()
            prompt = renderer(prepared)
            request_id = f"{identity.run_id}-r{i:04d}"
            record = await execute_request(
                client, prepared, prompt, identity, request_id,
                phase, timeout_s, t_enqueue)
            records.append(record)
            if on_record is not None:
                on_record(record)

    n_workers = min(concurrency, n_requests)
    await asyncio.gather(*(_worker() for _ in range(n_workers)))
    return records, state["stop"]


def client_contention_check(
    records: List[RequestRecord], threshold: float = 0.05
) -> Optional[str]:
    """D31: mock-client dry-run check. Flags when client_queue_delay_s
    exceeds `threshold` of service_total_s (median; worst also reported)."""
    ok = [r for r in records
          if r.phase == "measured" and r.status == MetricStatus.OK
          and r.service_total_s > 0]
    if not ok:
        return None
    ratios = [r.client_queue_delay_s / r.service_total_s for r in ok]
    median = percentile(ratios, 50)
    if median is not None and median > threshold:
        worst = max(ratios)
        return (f"client contention (D31): median client_queue_delay/"
                f"service_total {median:.3f} > {threshold} (worst {worst:.3f}); "
                "cap the experiment at a lower concurrency and log it in "
                "the decision log")
    return None


async def run_closed_cell(
    client: BaseInferenceClient,
    planner: WorkloadPlanner,
    renderer: PromptRenderer,
    identity: RunIdentity,
    *,
    n_requests: int,
    concurrency: int,
    n_warmup: int,
    timeout_s: float,
    confidence_label: str,
    slo_row_resolver: Optional[Callable[[Optional[str]], Optional[dict]]] = None,
    error_rate_max: Optional[float] = None,
    hooks: Optional[EngineMetricsHooks] = None,
    session_clock: Optional[SessionClock] = None,
    extra_caveats: Optional[List[str]] = None,
    on_record: Optional[Callable[[RequestRecord], None]] = None,
) -> RunResult:
    """Standard measured cell: warmup -> metrics pre -> gauges on ->
    measured closed loop -> gauges off -> metrics post -> finalize."""
    warmup_records: List[RequestRecord] = []
    if n_warmup > 0:
        warmup_records = await run_warmup(
            client, planner, renderer, identity,
            n_warmup=n_warmup, timeout_s=timeout_s)
    if hooks is not None:
        await hooks.snapshot_pre()
        await hooks.start_gauges()
    try:
        records, aborted = await run_closed_loop(
            client, planner, renderer, identity,
            n_requests=n_requests, concurrency=concurrency,
            timeout_s=timeout_s, session_clock=session_clock,
            on_record=on_record)
    finally:
        if hooks is not None:
            await hooks.stop_gauges()
    engine_delta: Dict[str, float] = {}
    gauge_peak: Dict[str, float] = {}
    gauge_mean: Dict[str, float] = {}
    hook_caveats: List[str] = []
    if hooks is not None:
        await hooks.snapshot_post()
        engine_delta, gauge_peak, gauge_mean, hook_caveats = hooks.results()

    cell_caveats = list(hook_caveats)
    if aborted is not None:
        cell_caveats.append(f"cell aborted: {aborted}")
    cell_caveats.extend(extra_caveats or [])

    attached, summaries, caveats = finalize_run(
        identity, records, planner.items_by_id, confidence_label,
        slo_key_by_workload=planner.slo_key_by_workload,
        slo_row_resolver=slo_row_resolver,
        error_rate_max=error_rate_max,
        engine_metrics_delta=engine_delta,
        gauge_peak=gauge_peak,
        gauge_mean=gauge_mean,
        extra_caveats=cell_caveats)
    return RunResult(
        run_id=identity.run_id,
        experiment_id=identity.experiment_id,
        workload=identity.workload,
        schedule=identity.schedule,
        warmup_records=warmup_records,
        records=attached,
        raw_records=[r for r in attached if r.phase == "measured"],
        summaries=summaries,
        caveats=caveats,
        engine_metrics_delta=engine_delta,
        gauge_peak=gauge_peak,
        gauge_mean=gauge_mean,
        offered=n_requests,
        aborted_reason=aborted)
