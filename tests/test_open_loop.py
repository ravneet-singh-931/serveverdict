import pytest

from serveverdict.export_results import export_run_artifacts, verify_sync_index
from serveverdict.runner.budget import RunBudget
from serveverdict.runner.core import RunResult
from serveverdict.runner.open_loop import (
    HealthCheckAbort,
    OpenLoopStats,
    poisson_arrival_times,
    run_open_cell,
    run_rate_sweep,
    steady_window_records,
)
from tests.fakes import FakeClient, FakePlanner
from tests.helpers import make_identity, make_manifest, make_record, make_summary


def test_poisson_arrivals_are_seeded_and_capped():
    a = poisson_arrival_times(5.0, 2.0, seed="same")
    b = poisson_arrival_times(5.0, 2.0, seed="same")
    assert a == b
    assert all(0 < t <= 2.0 for t in a)
    with pytest.raises(ValueError):
        poisson_arrival_times(0, 2.0, seed=1)


def test_steady_window_filters_by_enqueue_and_phase():
    stats = OpenLoopStats(t0=0.0, t_window_start=15.0, t_window_end=135.0)
    records = [
        make_record(request_id="early", t_enqueue=14.0),
        make_record(request_id="inside", t_enqueue=15.0),
        make_record(request_id="late", t_enqueue=136.0),
        make_record(request_id="warm", phase="warmup", t_enqueue=20.0),
    ]
    assert [r.request_id for r in steady_window_records(records, stats)] == ["inside"]


@pytest.mark.asyncio
async def test_open_loop_sheds_and_retains_raw_records():
    budget = RunBudget(
        duration_s=0.04, trim_start_s=0.01, trim_end_s=0.01,
        max_in_flight=0, max_requests=100, timeout_s=0.1,
    )
    result = await run_open_cell(
        FakeClient(), FakePlanner(), lambda p: p.item["input"],
        make_identity(schedule="open_loop"), rate=1000.0, budget=budget,
        confidence_label="simulated",
    )
    assert result.raw_records
    assert all(r.status == result.raw_records[0].status for r in result.raw_records)
    assert all(r.status.value == "client_shed" for r in result.raw_records)
    assert len(result.raw_records) >= len(result.records)


@pytest.mark.asyncio
async def test_open_cell_raw_records_include_out_of_window_arrivals(monkeypatch):
    early = make_record(request_id="early", item_id="x", t_enqueue=1.0)
    inside = make_record(request_id="inside", item_id="x", t_enqueue=20.0)
    late = make_record(request_id="late", item_id="x", t_enqueue=140.0)
    stats = OpenLoopStats(
        t0=0.0, t_window_start=15.0, t_window_end=135.0,
        offered=3, accepted=3,
    )

    async def fake_loop(*args, **kwargs):
        return [early, inside, late], stats

    monkeypatch.setattr("serveverdict.runner.open_loop.run_open_loop", fake_loop)
    result = await run_open_cell(
        FakeClient(), FakePlanner(), lambda p: p.item["input"],
        make_identity(schedule="open_loop"), rate=1.0,
        budget=RunBudget(duration_s=150.0, trim_start_s=15.0, trim_end_s=15.0),
        confidence_label="simulated",
    )
    assert [r.request_id for r in result.raw_records] == ["early", "inside", "late"]
    assert [r.request_id for r in result.records] == ["inside"]
    assert result.summaries["classifier"].n_requests == 1


@pytest.mark.asyncio
async def test_rate_sweep_invokes_export_callback_for_every_cell(monkeypatch):
    seen = []

    async def fake_cell(*args, **kwargs):
        identity = args[3]
        return RunResult(
            run_id=identity.run_id, experiment_id=identity.experiment_id,
            workload=identity.workload, schedule=identity.schedule,
            summaries={}, offered=1,
        )

    monkeypatch.setattr("serveverdict.runner.open_loop.run_open_cell", fake_cell)
    client = FakeClient()
    on_result = []
    results = await run_rate_sweep(
        client, FakePlanner(), lambda p: p.item["input"], make_identity(schedule="open_loop"),
        rates=[0.25, 0.5], confidence_label="simulated",
        on_result=on_result.append, export_callback=seen.append,
    )
    assert len(results) == 2
    assert [r.run_id for r in seen] == [r.run_id for r in results]
    assert [r.run_id for r in on_result] == [r.run_id for r in results]


@pytest.mark.asyncio
async def test_rate_sweep_exports_every_cell_with_real_artifacts(monkeypatch, tmp_path):
    identities = {}

    async def fake_cell(*args, **kwargs):
        identity = args[3]
        identities[identity.run_id] = identity
        record = make_record(run_id=identity.run_id, request_id=identity.run_id, item_id="x")
        summary = make_summary(run_id=identity.run_id, workload=identity.workload)
        return RunResult(
            run_id=identity.run_id,
            experiment_id=identity.experiment_id,
            workload=identity.workload,
            schedule=identity.schedule,
            records=[record], raw_records=[record],
            summaries={identity.workload: summary}, offered=1,
        )

    monkeypatch.setattr("serveverdict.runner.open_loop.run_open_cell", fake_cell)

    def export_cell(result):
        export_run_artifacts(
            tmp_path / "results", make_manifest(identities[result.run_id]), result
        )

    results = await run_rate_sweep(
        FakeClient(), FakePlanner(), lambda p: p.item["input"],
        make_identity(schedule="open_loop"), rates=[0.25, 0.5],
        confidence_label="simulated", export_callback=export_cell,
    )
    assert len(results) == 2
    for result in results:
        assert (tmp_path / "results" / result.run_id / "records.raw.jsonl").exists()
    valid, errors = verify_sync_index(tmp_path / "results")
    assert valid, errors


@pytest.mark.asyncio
async def test_rate_sweep_health_failure_aborts():
    with pytest.raises(HealthCheckAbort):
        await run_rate_sweep(
            FakeClient(healthy=False), FakePlanner(), lambda p: p.item["input"],
            make_identity(schedule="open_loop"), rates=[1.0], confidence_label="simulated",
        )
