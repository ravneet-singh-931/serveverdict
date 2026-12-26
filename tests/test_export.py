import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from serveverdict.export_results import (
    export_run_artifacts,
    update_sync_index,
    verify_sync_index,
)
from serveverdict.metrics.aggregate import summarize
from serveverdict.metrics.records import MetricStatus, RunManifest
from serveverdict.runner.core import RunResult
from tests.helpers import make_identity, make_record, make_summary


def _manifest(identity, n_requests=1):
    return RunManifest(
        run_id=identity.run_id,
        experiment_id=identity.experiment_id,
        git_commit="abc123",
        hardware_class=identity.hardware_class,
        gpu_name=identity.gpu_name,
        vram_total_mb=0,
        driver="unknown",
        cuda="unknown",
        software_versions={},
        pip_freeze_hash="test",
        backend=identity.backend,
        model_id=identity.model_id,
        model_revision=identity.model_revision,
        engine_config={},
        workload_config={},
        slo_version=1,
        slo_snapshot={},
        n_requests=n_requests,
        warmup=0,
        seed=identity.seed,
    )


def _result(identity, records):
    summary = make_summary(run_id=identity.run_id, workload=identity.workload)
    return RunResult(
        run_id=identity.run_id,
        experiment_id=identity.experiment_id,
        workload=identity.workload,
        schedule=identity.schedule,
        records=records,
        raw_records=records,
        summaries={identity.workload: summary},
        offered=len(records),
    )


def _export(tmp_path: Path, identity, records=None):
    records = records if records is not None else [make_record()]
    result = _result(identity, records)
    return export_run_artifacts(
        tmp_path / "results", _manifest(identity, len(records)), result
    )


def test_installed_export_import_path_is_available():
    import serveverdict.export_results as installed_module

    assert callable(installed_module.export_run_artifacts)
    assert callable(installed_module.verify_sync_index)


def test_export_writes_raw_records_summaries_manifest_and_index(tmp_path):
    identity = make_identity()
    records = [make_record(), make_record(request_id="req-2")]
    written = _export(tmp_path, identity, records)
    run_dir = tmp_path / "results" / identity.run_id
    raw_lines = (run_dir / "records.raw.jsonl").read_text().splitlines()
    assert len(raw_lines) == 2
    assert {json.loads(line)["request_id"] for line in raw_lines} == {"req-test", "req-2"}
    assert (run_dir / "manifest.json").exists()
    assert (run_dir / "summaries.json").exists()
    assert len(written) == 3
    valid, errors = verify_sync_index(tmp_path / "results")
    assert valid, errors
    index = json.loads((tmp_path / "results" / "SYNC_INDEX.json").read_text())
    assert f"{identity.run_id}/records.raw.jsonl" in index


def test_export_refuses_non_append_only_existing_run(tmp_path):
    identity = make_identity()
    _export(tmp_path, identity)
    manifest_path = tmp_path / "results" / identity.run_id / "manifest.json"
    before = manifest_path.read_bytes()
    with pytest.raises(FileExistsError):
        _export(tmp_path, identity)
    assert manifest_path.read_bytes() == before


def test_export_fails_closed_on_corrupt_sync_index(tmp_path):
    identity = make_identity()
    index = tmp_path / "results" / "SYNC_INDEX.json"
    index.parent.mkdir(parents=True)
    index.write_text("not-json")
    with pytest.raises(ValueError, match="verification failed"):
        _export(tmp_path, identity)
    assert index.read_text() == "not-json"


def test_export_fails_closed_on_tampered_raw_record(tmp_path):
    identity = make_identity()
    _export(tmp_path, identity)
    raw = tmp_path / "results" / identity.run_id / "records.raw.jsonl"
    raw.write_text(raw.read_text() + "\n")
    other = make_identity(run_id="run-other")
    with pytest.raises(ValueError, match="Hash mismatch"):
        _export(tmp_path, other)


def test_update_index_rejects_malformed_hash(tmp_path):
    results = tmp_path / "results"
    results.mkdir()
    (results / "SYNC_INDEX.json").write_text(json.dumps({"x": "0"}))
    with pytest.raises(ValueError):
        update_sync_index(results, [])


def test_summary_rejects_wrong_confidence_label():
    with pytest.raises(ValidationError):
        make_summary(confidence_label="high")


def test_summarize_counts_all_statuses_and_raw_cells():
    good = make_record()
    bad = make_record(
        request_id="bad", status=MetricStatus.ERROR, error="x",
        t_first_token=None, ttft_s=None, decode_s=None, decode_tps=None,
    )
    summary = summarize(
        "run-test", "b1", "mock", "classifier", [good, bad],
        confidence_label="simulated",
    )
    assert summary.n_requests == 2
    assert summary.n_ok == 1
    assert summary.error_rate == 0.5
    assert summary.ttft_p50 == good.ttft_s
