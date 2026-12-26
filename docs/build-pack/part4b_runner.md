**Note (not a blocker):** no chunk 1 rewrite needed. Runner tree grows two internal modules — `runner/plan.py` (seeded traffic planning) and `runner/core.py` (shared executor, hooks, finalize) — so `closed_loop`/`open_loop`/`warmup`/`budget` exist exactly as the Part 1 tree plans them. No locked name, config, schema, number, or decision changed.

### `src/serveverdict/runner/plan.py`
```python
"""plan.py -- Deterministic traffic planning for runner phases.

Internal runner module (tree grows plan.py + core.py; no locked decision
changed). Labels: nothing here is measured. Item selection is a pure,
seeded, index-deterministic function that cycles when requests exceed the
bank size. Engine-reported tokens remain the measured truth (D10).

Prompt rendering: a renderer maps PreparedItem -> raw prompt string.
simple_prompt_renderer is for pipeline debugging and mock dry runs only
(simulated). Real runs must inject Part 5 src/serveverdict/prompting.py
(D12: single shared template path, chat template applied client-side).
"""
from __future__ import annotations

import json
import random
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Protocol

import yaml

PromptRenderer = Callable[["PreparedItem"], str]


@dataclass(frozen=True)
class PreparedItem:
    request_index: int
    item_id: Optional[str]
    item: Optional[dict]
    workload_id: str
    template_id: str
    slo_key: Optional[str]
    max_tokens: int
    min_tokens: Optional[int] = None
    output_tokens_target: Optional[int] = None
    prefix_text: Optional[str] = None


class WorkloadPlanner(Protocol):
    def prepare(self, i: int) -> PreparedItem: ...

    @property
    def items_by_id(self) -> Dict[str, dict]: ...

    @property
    def slo_key_by_workload(self) -> Dict[str, Optional[str]]: ...


def load_yaml(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at top level")
    return data


def load_bank(path: Path) -> Dict[str, dict]:
    """Load one JSONL item bank as an ordered id -> item mapping."""
    items: Dict[str, dict] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        item = json.loads(line)
        items[item["id"]] = item
    return items


def simple_prompt_renderer(prepared: PreparedItem) -> str:
    """Pipeline-debug / mock-dry-run renderer ONLY (simulated, not D12)."""
    parts: List[str] = []
    if prepared.prefix_text:
        parts.append(prepared.prefix_text)
    if prepared.item and prepared.item.get("input"):
        parts.append(prepared.item["input"])
    return "\n\n".join(parts)


class SingleWorkloadPlanner:
    """Seeded, index-deterministic selection over one item bank (cycles)."""

    def __init__(
        self,
        workload_cfg: dict,
        repo_root: Path,
        seed: int,
        max_tokens_override: Optional[int] = None,
        force_length: bool = False,
        output_tokens_target: Optional[int] = None,
    ):
        self.workload_id = workload_cfg["workload_id"]
        self.slo_key: Optional[str] = workload_cfg.get("slo_key")
        self.template_id: str = workload_cfg.get("template_id") or ""
        self._bank = load_bank(Path(repo_root) / workload_cfg["item_bank"])
        if not self._bank:
            raise ValueError(f"empty item bank: {workload_cfg['item_bank']}")
        order = list(self._bank)
        random.Random(seed).shuffle(order)
        self._order = order
        self.max_tokens: int = (
            max_tokens_override if max_tokens_override is not None
            else workload_cfg["max_tokens"])
        self.min_tokens: Optional[int] = (
            self.max_tokens if force_length
            else workload_cfg.get("min_tokens"))
        self.output_tokens_target: Optional[int] = (
            output_tokens_target if output_tokens_target is not None
            else (self.max_tokens if force_length else None))
        prefix_file = workload_cfg.get("prefix_file")
        self.prefix_text: Optional[str] = (
            (Path(repo_root) / prefix_file).read_text(encoding="utf-8")
            if prefix_file else None)

    @property
    def items_by_id(self) -> Dict[str, dict]:
        return dict(self._bank)

    @property
    def slo_key_by_workload(self) -> Dict[str, Optional[str]]:
        return {self.workload_id: self.slo_key}

    def prepare(self, i: int) -> PreparedItem:
        item_id = self._order[i % len(self._order)]
        return PreparedItem(
            request_index=i,
            item_id=item_id,
            item=self._bank[item_id],
            workload_id=self.workload_id,
            template_id=self.template_id,
            slo_key=self.slo_key,
            max_tokens=self.max_tokens,
            min_tokens=self.min_tokens,
            output_tokens_target=self.output_tokens_target,
            prefix_text=self.prefix_text,
        )


class MixedPlanner:
    """Mixed traffic (B13): per-index seeded short/long draw at ratio_short,
    item cycling, per-item routing map, SLO resolved per routed workload's
    slo_key. prepare(i) is a pure function of i (call order irrelevant)."""

    def __init__(self, mixed_cfg: dict, repo_root: Path, seed: int):
        self.workload_id = mixed_cfg["workload_id"]
        self._repo_root = Path(repo_root)
        self._seed = seed
        seed_data = json.loads(
            (self._repo_root / mixed_cfg["seed_file"]).read_text(encoding="utf-8"))
        self.short_pool: List[str] = list(seed_data["short_pool"])
        self.long_pool: List[str] = list(seed_data["long_pool"])
        self.ratio_short: float = mixed_cfg.get(
            "ratio_short", seed_data.get("ratio_short", 0.7))
        self.routing: Dict[str, dict] = mixed_cfg["item_routing_map"]
        self._workload_cfgs: Dict[str, dict] = {}
        self._banks: Dict[str, dict] = {}
        for route in self.routing.values():
            wl = route["workload"]
            if wl not in self._workload_cfgs:
                cfg = load_yaml(
                    self._repo_root / "configs" / "workloads" / f"{wl}.yaml")
                self._workload_cfgs[wl] = cfg
                bank = cfg.get("item_bank")
                if bank:
                    self._banks.update(load_bank(self._repo_root / bank))
        missing = (set(self.short_pool) | set(self.long_pool)) - set(self._banks)
        if missing:
            raise ValueError(
                f"mixed pools reference unknown item ids: {sorted(missing)}")
        self._prefix_cache: Dict[str, str] = {}

    @property
    def items_by_id(self) -> Dict[str, dict]:
        return dict(self._banks)

    @property
    def slo_key_by_workload(self) -> Dict[str, Optional[str]]:
        return {wl: cfg.get("slo_key")
                for wl, cfg in self._workload_cfgs.items()}

    def _prefix_text(self, prefix_file: Optional[str]) -> Optional[str]:
        if not prefix_file:
            return None
        if prefix_file not in self._prefix_cache:
            self._prefix_cache[prefix_file] = (
                self._repo_root / prefix_file).read_text(encoding="utf-8")
        return self._prefix_cache[prefix_file]

    def prepare(self, i: int) -> PreparedItem:
        rng = random.Random(f"{self._seed}:{i}")
        pool = self.short_pool if rng.random() < self.ratio_short else self.long_pool
        item_id = pool[i % len(pool)]
        route = self.routing[item_id]
        wl = route["workload"]
        cfg = self._workload_cfgs[wl]
        prefix_file = route.get("prefix_file") or cfg.get("prefix_file")
        return PreparedItem(
            request_index=i,
            item_id=item_id,
            item=self._banks[item_id],
            workload_id=wl,
            template_id=route.get("template_id") or cfg.get("template_id") or "",
            slo_key=cfg.get("slo_key"),
            max_tokens=route.get("max_tokens", cfg.get("max_tokens", 16)),
            min_tokens=route.get("min_tokens", cfg.get("min_tokens")),
            output_tokens_target=None,
            prefix_text=self._prefix_text(prefix_file),
        )


def build_planner(
    workload_cfg: dict,
    repo_root: Path,
    seed: int,
    *,
    max_tokens_override: Optional[int] = None,
    force_length: bool = False,
    output_tokens_target: Optional[int] = None,
) -> WorkloadPlanner:
    """Dispatch single-workload vs mixed (presence of item_routing_map)."""
    if "item_routing_map" in workload_cfg:
        return MixedPlanner(workload_cfg, repo_root, seed)
    return SingleWorkloadPlanner(
        workload_cfg, repo_root, seed,
        max_tokens_override=max_tokens_override,
        force_length=force_length,
        output_tokens_target=output_tokens_target)
```

### `src/serveverdict/runner/core.py`
```python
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
from serveverdict.quality.checks import evaluate_and_attach, quality_pass_rate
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
    if output_tokens is None:
        output_tokens = sum(1 for p in parts if p.strip())
        engine_native["token_counts_missing"] = True
    if input_tokens is None:
        input_tokens = 0
        engine_native["token_counts_missing"] = True
    if token_source is None:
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
    qpr = quality_pass_rate(measured)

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
            quality_pass_rate=qpr,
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
                extra_caveats=caveats,
            )
        else:
            caveats.append("no ok measured records overall; overall Summary omitted")
    return attached, summaries, caveats
```

### `src/serveverdict/runner/budget.py`
```python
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
```

### `src/serveverdict/runner/warmup.py`
```python
"""warmup.py -- Warmup phase.

Records carry phase="warmup" and are excluded from measured aggregates by
summarize; warmup uses the workload's own items/prefix (D21 shared-prefix
warmup comes from the workload config). Failures are recorded, not raised
(warmup problems surface in the records; measured phase decides aborts).
"""
from __future__ import annotations

import time
from typing import List

from serveverdict.client.base import BaseInferenceClient
from serveverdict.metrics.records import RequestRecord
from serveverdict.runner.core import RunIdentity, execute_request
from serveverdict.runner.plan import PreparedItem, PromptRenderer, WorkloadPlanner


async def run_warmup(
    client: BaseInferenceClient,
    planner: WorkloadPlanner,
    renderer: PromptRenderer,
    identity: RunIdentity,
    *,
    n_warmup: int,
    timeout_s: float,
) -> List[RequestRecord]:
    """Sequential warmup requests (phase='warmup')."""
    records: List[RequestRecord] = []
    for i in range(n_warmup):
        prepared: PreparedItem = planner.prepare(i)
        t_enqueue = time.monotonic()
        prompt = renderer(prepared)
        request_id = f"{identity.run_id}-w{i:04d}"
        records.append(await execute_request(
            client, prepared, prompt, identity, request_id,
            "warmup", timeout_s, t_enqueue))
    return records
```

### `src/serveverdict/runner/closed_loop.py`
```python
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
        summaries=summaries,
        caveats=caveats,
        engine_metrics_delta=engine_delta,
        gauge_peak=gauge_peak,
        gauge_mean=gauge_mean,
        offered=n_requests,
        aborted_reason=aborted)
```

### `src/serveverdict/runner/open_loop.py`
```python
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
from dataclasses import dataclass, field, replace
from typing import Callable, Dict, List, Optional, Tuple

from serveverdict.client.base import BaseInferenceClient
from serveverdict.metrics.records import MetricStatus, RequestRecord, Summary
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
        if result.aborted_reason is not None:
            break
        goodput = _overall_goodput(result)
        if goodput is not None and goodput < stop_goodput:
            break
    return results
```

### `src/serveverdict/runner/__init__.py`
```python
"""Runners: closed-loop, open-loop (seeded Poisson), warmup, budgets, hooks."""
from serveverdict.runner.budget import (
    BudgetExceeded,
    RollingTimeoutWatch,
    RunBudget,
    SessionClock,
    open_loop_budget,
)
from serveverdict.runner.closed_loop import (
    client_contention_check,
    run_closed_cell,
    run_closed_loop,
)
from serveverdict.runner.core import (
    EngineMetricsHooks,
    RunIdentity,
    RunResult,
    collapse_by_base_name,
    execute_request,
    finalize_run,
    make_shed_record,
)
from serveverdict.runner.open_loop import (
    HealthCheckAbort,
    OpenLoopStats,
    poisson_arrival_times,
    run_open_cell,
    run_open_loop,
    run_rate_sweep,
    steady_window_records,
)
from serveverdict.runner.plan import (
    MixedPlanner,
    PreparedItem,
    PromptRenderer,
    SingleWorkloadPlanner,
    WorkloadPlanner,
    build_planner,
    load_bank,
    load_yaml,
    simple_prompt_renderer,
)
from serveverdict.runner.warmup import run_warmup

__all__ = [
    "BudgetExceeded", "RollingTimeoutWatch", "RunBudget", "SessionClock",
    "open_loop_budget",
    "client_contention_check", "run_closed_cell", "run_closed_loop",
    "EngineMetricsHooks", "RunIdentity", "RunResult", "collapse_by_base_name",
    "execute_request", "finalize_run", "make_shed_record",
    "HealthCheckAbort", "OpenLoopStats", "poisson_arrival_times",
    "run_open_cell", "run_open_loop", "run_rate_sweep",
    "steady_window_records",
    "MixedPlanner", "PreparedItem", "PromptRenderer", "SingleWorkloadPlanner",
    "WorkloadPlanner", "build_planner", "load_bank", "load_yaml",
    "simple_prompt_renderer",
    "run_warmup",
]
```

**Locks honored:** prefix-cache OFF stays config-level (runner never touches it); `item_id` + `output_text` set on every record; goodput via `slo_key` with mixed per-item routing; Summary counts + explicit `confidence_label` (required param, mock dry runs pass `"simulated"`); every offered request recorded (ok/timeout/error/truncated/client_shed); warmup separate; both loops; D18 first-non-empty-token TTFT; quality attached post-run with coverage caveats (no silent denominator shrink); counter pre/post deltas with negative-delta caveats; gauges by base name at 1 s; mixed seed/ratio/routing with deterministic index-pure selection and cycling.

Reply CONTINUE for chunk 3.
