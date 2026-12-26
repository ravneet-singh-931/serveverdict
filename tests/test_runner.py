import pytest

from serveverdict.metrics.records import MetricStatus
from serveverdict.runner.closed_loop import (
    client_contention_check,
    run_closed_cell,
    run_closed_loop,
)
from serveverdict.runner.core import finalize_run
from tests.fakes import FakeClient, FakePlanner, item
from tests.helpers import make_identity, make_record


@pytest.mark.asyncio
async def test_closed_loop_completion_and_warmup_separation():
    planner = FakePlanner({"a": item("a"), "b": item("b")})
    identity = make_identity(schedule="closed_loop")
    records, aborted = await run_closed_loop(
        FakeClient(), planner, lambda p: p.item["input"], identity,
        n_requests=4, concurrency=2, timeout_s=1.0,
    )
    assert aborted is None
    assert len(records) == 4
    assert {r.item_id for r in records} == {"a", "b"}
    assert len({r.request_id for r in records}) == 4

    result = await run_closed_cell(
        FakeClient(), planner, lambda p: p.item["input"], identity,
        n_requests=3, concurrency=2, n_warmup=2, timeout_s=1.0,
        confidence_label="simulated",
    )
    assert len(result.warmup_records) == 2
    assert all(r.phase == "warmup" for r in result.warmup_records)
    assert len(result.records) == 3
    assert len(result.raw_records) == 3
    assert all(r.phase == "measured" for r in result.raw_records)


@pytest.mark.asyncio
async def test_closed_loop_records_errors_instead_of_raising():
    records, _ = await run_closed_loop(
        FakeClient(error=True), FakePlanner(), lambda p: p.item["input"],
        make_identity(), n_requests=2, concurrency=1, timeout_s=1.0,
    )
    assert len(records) == 2
    assert all(r.status == MetricStatus.ERROR for r in records)
    assert all("injected client failure" in (r.error or "") for r in records)


def test_client_contention_check_uses_queue_ratio():
    busy = make_record(client_queue_delay_s=0.2, service_total_s=1.0)
    calm = make_record(client_queue_delay_s=0.01, service_total_s=1.0)
    assert "client contention" in client_contention_check([busy])
    assert client_contention_check([calm]) is None


def test_finalize_run_quality_denominator_is_not_shrunk():
    records = [
        make_record(item_id="known", output_text="billing"),
        make_record(request_id="missing", item_id="unknown", output_text="billing"),
    ]
    attached, summaries, caveats = finalize_run(
        make_identity(), records, {"known": item("known")}, "simulated",
        slo_key_by_workload={"classifier": "classifier"},
        slo_row_resolver=lambda _key: None,
    )
    assert attached[0].quality.passed
    assert summaries["classifier"].quality_pass_rate is None
    assert any("denominator" in c for c in caveats)


def test_finalize_run_computes_quality_per_workload():
    records = [
        make_record(item_id="known", output_text="billing"),
        make_record(request_id="rag", workload="rag", item_id="rag-item", output_text="wrong"),
    ]
    items = {"known": item("known"), "rag-item": item("rag-item")}
    _attached, summaries, _caveats = finalize_run(
        make_identity(workload="mixed"), records, items, "simulated",
        slo_key_by_workload={"classifier": "classifier", "rag": "rag"},
        slo_row_resolver=lambda _key: None,
    )
    assert summaries["classifier"].quality_pass_rate == 1.0
    assert summaries["rag"].quality_pass_rate == 0.0
    assert summaries["mixed"].quality_pass_rate == 0.5
