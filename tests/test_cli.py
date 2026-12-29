import json
from pathlib import Path

import pytest

from serveverdict.cli import _canonical_schedule, build_parser, main
from serveverdict.export_results import update_sync_index
from tests.helpers import make_summary


def test_parser_accepts_global_and_subcommand_repo_root():
    parser = build_parser()
    args = parser.parse_args(["--repo-root", "global", "export", "--repo-root", "sub"])
    assert args.repo_root == "sub"
    args = parser.parse_args(["--repo-root", "global", "export"])
    assert args.repo_root == "global"


def test_main_export_verifies_index(tmp_path):
    results = tmp_path / "results"
    raw = results / "run" / "records.raw.jsonl"
    raw.parent.mkdir(parents=True)
    raw.write_text("{}\n")
    update_sync_index(results, [raw])
    assert main(["export", "--results-dir", str(results)]) == 0
    index = json.loads((results / "SYNC_INDEX.json").read_text())
    assert "run/records.raw.jsonl" in index


def test_main_export_returns_nonzero_for_corrupt_index(tmp_path):
    results = tmp_path / "results"
    results.mkdir()
    (results / "SYNC_INDEX.json").write_text("not-json")
    assert main(["export", "--results-dir", str(results)]) == 1


def test_cli_requires_a_subcommand():
    with pytest.raises(SystemExit):
        build_parser().parse_args([])


def test_cli_schedule_names_match_record_schema():
    assert _canonical_schedule("closed") == "closed_loop"
    assert _canonical_schedule("open") == "open_loop"
    assert _canonical_schedule("sweep") == "open_loop"


def test_mock_dry_run_exports_a_valid_cell(tmp_path):
    # Copy only the committed inputs; the mock client performs no network or GPU work.
    import shutil

    shutil.copytree(Path(__file__).resolve().parents[1] / "configs", tmp_path / "configs")
    shutil.copytree(Path(__file__).resolve().parents[1] / "prompts", tmp_path / "prompts")
    result = main([
        "run", "--repo-root", str(tmp_path), "--experiment", "ci_dry_run",
        "--workload", "classifier", "--backend", "mock", "--dry-run",
        "--schedule", "closed", "--requests", "1", "--warmup", "0",
        "--concurrency", "1", "--max-tokens", "1", "--timeout", "2",
        "--run-id", "ci-dry-run",
    ])
    assert result == 0
    raw = tmp_path / "results" / "ci-dry-run" / "records.raw.jsonl"
    record = json.loads(raw.read_text().strip())
    assert record["schedule"] == "closed_loop"
    assert record["status"] == "ok"
    assert (tmp_path / "results" / "SYNC_INDEX.json").exists()


def test_cli_module_imports_without_starting_a_server():
    import serveverdict.cli as cli

    assert cli.__name__ == "serveverdict.cli"


def test_parser_accepts_prefix_file_override():
    args = build_parser().parse_args([
        "run", "--experiment", "b2_ttft_scaling",
        "--workload", "rag_long_input",
        "--prefix-file", "prompts/rag_prefix_512.txt",
    ])
    assert args.prefix_file == "prompts/rag_prefix_512.txt"


def test_mock_forced_length_manifest_records_effective_config(tmp_path):
    import shutil

    shutil.copytree(Path(__file__).resolve().parents[1] / "configs", tmp_path / "configs")
    shutil.copytree(Path(__file__).resolve().parents[1] / "prompts", tmp_path / "prompts")
    result = main([
        "run", "--repo-root", str(tmp_path), "--experiment", "b3_decode_cost",
        "--workload", "classifier", "--backend", "mock", "--dry-run",
        "--schedule", "closed", "--requests", "2", "--warmup", "0",
        "--concurrency", "1", "--seed", "42", "--force-length",
        "--min-tokens", "32", "--max-tokens", "32", "--timeout", "5",
        "--run-id", "ci-forced-length",
    ])
    assert result == 0
    manifest = json.loads(
        (tmp_path / "results" / "ci-forced-length" / "manifest.json").read_text()
    )
    assert manifest["workload_config"]["max_tokens"] == 32
    assert manifest["workload_config"]["min_tokens"] == 32
    assert manifest["workload_config"]["force_length"] is True
    assert manifest["workload_config"]["output_tokens_target"] == 32
    assert manifest["output_len_compliance"] == 1.0

def _write_summary(path, summary, key=None):
    payload = {key: summary.model_dump()} if key else summary.model_dump()
    path.write_text(json.dumps(payload))
    return path

def test_verdict_cli_generates_measured_card_with_baseline(tmp_path, capsys):
    summary = make_summary(
        run_id="lookup3",
        workload="rag_long_input",
        ttft_p50=0.94,
        ttft_p95=0.95,
        ttft_max=0.96,
        service_total_p50=1.0,
        service_total_p95=1.0,
        service_total_max=1.0,
        decode_p95_s=0.05,
        quality_pass_rate=0.24,
        output_len_compliance=None,
        cache_hit_rate=None,
    )
    baseline = make_summary(
        run_id="baseline",
        workload="rag_long_input",
        quality_pass_rate=0.24,
        output_len_compliance=None,
        cache_hit_rate=None,
    )
    summary_path = _write_summary(
        tmp_path / "summary.json", summary, key="rag_long_input"
    )
    baseline_path = _write_summary(
        tmp_path / "baseline.json", baseline, key="rag_long_input"
    )

    result = main([
        "verdict",
        "--summary", str(summary_path),
        "--baseline", str(baseline_path),
        "--title", "B18 n-gram lookup3 vs baseline",
    ])

    assert result == 0
    out = capsys.readouterr().out
    assert "# ServeVerdict Verdict Card: B18 n-gram lookup3 vs baseline" in out
    assert "- **Bottleneck:** `prefill`" in out
    assert "- **Confidence:** `measured`" in out
    assert "TTFT share of service time at p95 = 0.95" in out
    assert "- (none)" in out

def test_verdict_cli_json_format_and_multiple_summary_selector(tmp_path, capsys):
    path = tmp_path / "mixed.json"
    path.write_text(json.dumps({
        "classifier": make_summary(
            workload="classifier",
            ttft_p95=0.95,
            service_total_p95=1.0,
            decode_p95_s=0.05,
        ).model_dump(),
        "rag_long_input": make_summary(
            workload="rag_long_input",
            ttft_p95=0.95,
            service_total_p95=1.0,
            decode_p95_s=0.05,
        ).model_dump(),
    }))

    assert main(["verdict", "--summary", str(path)]) == 1
    capsys.readouterr()

    result = main([
        "verdict",
        "--summary", str(path),
        "--summary-key", "classifier",
        "--format", "json",
    ])

    assert result == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["bottleneck"] == "prefill"
    assert payload["confidence"] == "measured"

def test_verdict_cli_missing_summary_returns_nonzero(tmp_path):
    assert main(["verdict", "--summary", str(tmp_path / "missing.json")]) == 1
