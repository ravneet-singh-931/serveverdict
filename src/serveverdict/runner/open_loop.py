"""open_loop.py -- Open-loop runner: seeded Poisson arrivals (D8) and D25
caps (max_requests = ceil(1.2 x rate x 150), max_in_flight 64, timeout
120 s, trim 15/15 s), steady-window trimming, rolling timeout abort,
health-gated ascending rate sweep stopping when goodput < 50% of offered.

Every offered arrival gets a record (ok / timeout / error / truncated /
client_shed). Shed arrivals carry the planned item (audit) with zero
durations; nothing is silently dropped. Summaries are computed on the
steady window only (raw records are kept in full).
"""
from __future__ import annotations

import asyncio
import random
import time
from dataclasses import dataclass, replace
from typing import Callable, Dict, List, Optional, Tuple

from serveverdict.client.base import BaseInferenceClient
from serveverdict.metrics.records import MetricStatus, RequestRecord
from serveverdict.quality.checks import evaluate_and_attach
from serveverdict.runner.budget import (
    BudgetExceeded,
    RollingTimeoutWatch,
    RunBudget,
    SessionClock,
    open_loop_budget,
)
from serveverdict.runner.core import (
    EngineMetricsHooks,
    RunIdentity,
    RunResult,
    execute_request,
    finalize_run,
    make_shed_record,
)
from serveverdict.runner.plan import PreparedItem, PromptRenderer, WorkloadPlanner
from serveverdict.runner.warmup import run_warmup


class HealthCheckAbort(RuntimeError):
    """D25: abort the experiment when the health check fails."""


@dataclass
class OpenLoopStats:
    t0: float
    t_window_start: float
    t_window_end: float
    offered: int = 0
    accepted: int = 0
    aborted_reason: Optional[str] = None


def poisson_arrival_times(rate: float, duration_s: float, seed: "int | str") -> List[float]:
    """Seeded Poisson arrivals (D8): exponential inter-arrivals, cumulative,
    clipped at duration_s. Deterministic for a given seed."""
    if rate <= 0:
        raise ValueError("rate must be > 0")
    rng = random.Random(seed)
    times: List[float] = []
    rel = 0.0
    while True:
        rel += rng.expovariate(rate)
        if rel > duration_s:
            return times
        times.append(rel)


def steady_window_records(
    records: List[RequestRecord], stats: OpenLoopStats
) -> List[RequestRecord]:
    """Trim to the steady window by t_enqueue (D25: drop first/last 15 s)."""
    return [r for r in records
            if r.phase == "measured"
            and stats.t_window_start <= r.t_enqueue <= stats.t_window_end]


async def run_open_loop(
    client: BaseInferenceClient,
    planner: WorkloadPlanner,
    renderer: PromptRenderer,
    identity: RunIdentity,
    *,
    rate: float,
    budget: RunBudget,
    rolling_watch: Optional[RollingTimeoutWatch] = None,
    session_clock: Optional[SessionClock] = None,
    phase: str = "measured",
    on_record: Optional[Callable[[RequestRecord], None]] = None,
) -> Tuple[List[RequestRecord], OpenLoopStats]:
    """One rate. Rolling timeout abort stops offering new arrivals; in-flight
    requests drain and keep their real records. Arrivals after an abort are
    not offered (not counted in stats.offered)."""
    if rolling_watch is None:
        rolling_watch = RollingTimeoutWatch()
    arrivals = poisson_arrival_times(rate, budget.duration_s,
                                      f"{identity.seed}:{rate}")
    t0 = time.monotonic()
    stats = OpenLoopStats(
        t0=t0,
        t_window_start=t0 + budget.trim_start_s,
        t_window_end=t0 + budget.duration_s - budget.trim_end_s)
    records: List[RequestRecord] = []
    in_flight: "set[asyncio.Task]" = set()
    state: Dict[str, Optional[str]] = {"aborted": None}

    async def _handle(i: int, prepared: PreparedItem, t_enqueue: float) -> None:
        prompt = renderer(prepared)
        request_id = f"{identity.run_id}-r{i:04d}"
        record = await execute_request(
            client, prepared, prompt, identity, request_id,
            phase, budget.timeout_s, t_enqueue)
        records.append(record)
        if on_record is not None:
            on_record(record)
        rolling_watch.record(record.status, time.monotonic())
        reason = rolling_watch.abort_reason()
        if reason is not None and state["aborted"] is None:
            state["aborted"] = reason

    async def _dispatch() -> None:
        for i, rel in enumerate(arrivals):
            target = t0 + rel
            delay = target - time.monotonic()
            if delay > 0:
                await asyncio.sleep(delay)
            if state["aborted"] is not None:
                return
            if session_clock is not None:
                try:
                    session_clock.check()
                except BudgetExceeded as exc:
                    state["aborted"] = f"session budget: {exc}"
                    return
            prepared = planner.prepare(i)
            t_enqueue = time.monotonic()
            stats.offered += 1
            request_id = f"{identity.run_id}-r{i:04d}"
            if budget.max_requests is not None and i >= budget.max_requests:
                records.append(make_shed_record(
                    identity, prepared, request_id, phase, t_enqueue,
                    "client_shed: max_requests cap (D25)"))
                continue
            if len(in_flight) >= budget.max_in_flight:
                records.append(make_shed_record(
                    identity, prepared, request_id, phase, t_enqueue,
                    "client_shed: max_in_flight cap (D25)"))
                continue
            stats.accepted += 1
            task = asyncio.create_task(_handle(i, prepared, t_enqueue))
            in_flight.add(task)
            task.add_done_callback(in_flight.discard)

    await _dispatch()
    if in_flight:
        await asyncio.gather(*list(in_flight), return_exceptions=True)
    stats.aborted_reason = state["aborted"]
    return records, stats


async def run_open_cell(
    client: BaseInferenceClient,
    planner: WorkloadPlanner,
    renderer: PromptRenderer,
    identity: RunIdentity,
    *,
    rate: float,
    budget: Optional[RunBudget] = None,
    n_warmup: int = 0,
    confidence_label: str,
    slo_row_resolver: Optional[Callable[[Optional[str]], Optional[dict]]] = None,
    error_rate_max: Optional[float] = None,
    hooks: Optional[EngineMetricsHooks] = None,
    rolling_watch: Optional[RollingTimeoutWatch] = None,
    session_clock: Optional[SessionClock] = None,
    extra_caveats: Optional[List[str]] = None,
    on_record: Optional[Callable[[RequestRecord], None]] = None,
) -> RunResult:
    """One open-loop cell: warmup -> metrics pre -> gauges on -> measured
    Poisson phase -> gauges off -> metrics post -> steady-window finalize."""
    if budget is None:
        budget = open_loop_budget(rate)
    warmup_records: List[RequestRecord] = []
    if n_warmup > 0:
        warmup_records = await run_warmup(
            client, planner, renderer, identity,
            n_warmup=n_warmup, timeout_s=budget.timeout_s)
    if hooks is not None:
        await hooks.snapshot_pre()
        await hooks.start_gauges(budget.duration_s + budget.trim_end_s + 5.0)
    try:
        records, stats = await run_open_loop(
            client, planner, renderer, identity,
            rate=rate, budget=budget, rolling_watch=rolling_watch,
            session_clock=session_clock, on_record=on_record)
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

    trimmed = steady_window_records(records, stats)
    accepted_trimmed = sum(
        1 for r in trimmed if r.status != MetricStatus.CLIENT_SHED)
    window_s = max(budget.steady_window_s, 1e-9)
    offered_rps = len(trimmed) / window_s
    accepted_rps = accepted_trimmed / window_s

    cell_caveats = list(hook_caveats)
    cell_caveats.append(
        "summaries computed on the steady window only (D25 trim 15/15 s)")
    if stats.aborted_reason is not None:
        cell_caveats.append(f"rate aborted: {stats.aborted_reason}")
    cell_caveats.extend(extra_caveats or [])

    # Preserve every measured arrival for append-only export, while summaries
    # and ``records`` remain restricted to the steady window.
    all_attached = evaluate_and_attach(records, planner.items_by_id)
    attached, summaries, caveats = finalize_run(
        identity, trimmed, planner.items_by_id, confidence_label,
        slo_key_by_workload=planner.slo_key_by_workload,
        slo_row_resolver=slo_row_resolver,
        offered=len(trimmed),
        offered_rps=offered_rps,
        accepted_rps=accepted_rps,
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
        raw_records=[r for r in all_attached if r.phase == "measured"],
        summaries=summaries,
        caveats=caveats,
        engine_metrics_delta=engine_delta,
        gauge_peak=gauge_peak,
        gauge_mean=gauge_mean,
        offered=len(trimmed),
        accepted=accepted_trimmed,
        offered_rps=offered_rps,
        accepted_rps=accepted_rps,
        aborted_reason=stats.aborted_reason)


def _overall_goodput(result: RunResult) -> Optional[float]:
    """Sweep stop rule input: the run's single-workload goodput, or the
    offered-weighted goodput across group summaries for mixed runs."""
    if len(result.summaries) <= 1:
        for s in result.summaries.values():
            return s.goodput
        return None
    groups = [s for k, s in result.summaries.items() if k != result.workload]
    total_n = sum(s.n_requests for s in groups)
    if not groups or total_n == 0:
        return None
    return sum(s.goodput * s.n_requests for s in groups) / total_n


async def run_rate_sweep(
    client: BaseInferenceClient,
    planner: WorkloadPlanner,
    renderer: PromptRenderer,
    base_identity: RunIdentity,
    *,
    rates: List[float],
    confidence_label: str,
    make_budget: Callable[[float], RunBudget] = open_loop_budget,
    n_warmup: int = 0,
    slo_row_resolver: Optional[Callable[[Optional[str]], Optional[dict]]] = None,
    error_rate_max: Optional[float] = None,
    hooks_factory: Optional[Callable[[float], Optional[EngineMetricsHooks]]] = None,
    session_clock: Optional[SessionClock] = None,
    extra_caveats: Optional[List[str]] = None,
    stop_goodput: float = 0.5,
    on_result: Optional[Callable[[RunResult], None]] = None,
    export_callback: Optional[Callable[[RunResult], None]] = None,
) -> List[RunResult]:
    """Ascending D25 sweep. Health check before each rate (abort the
    experiment on failure); stop when goodput < stop_goodput of offered or
    a rate aborts. Warmup runs only before the first rate."""
    results: List[RunResult] = []
    for rate in rates:
        if not await client.check_health():
            raise HealthCheckAbort(
                f"health check failed before rate {rate} (D25)")
        identity = replace(base_identity, run_id=f"{base_identity.run_id}-rate{rate}")
        hooks = hooks_factory(rate) if hooks_factory is not None else None
        result = await run_open_cell(
            client, planner, renderer, identity,
            rate=rate, budget=make_budget(rate),
            n_warmup=(n_warmup if not results else 0),
            confidence_label=confidence_label,
            slo_row_resolver=slo_row_resolver,
            error_rate_max=error_rate_max,
            hooks=hooks, session_clock=session_clock,
            extra_caveats=extra_caveats)
        results.append(result)
        # Export each rate immediately; retaining only the final result would
        # silently lose earlier cells (assembly fix 8).
        if on_result is not None:
            on_result(result)
        if export_callback is not None:
            export_callback(result)
        if result.aborted_reason is not None:
            break
        goodput = _overall_goodput(result)
        if goodput is not None and goodput < stop_goodput:
            break
    return results
