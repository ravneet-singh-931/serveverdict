"""tests/test_schemas.py -- Schema round-trip and validation tests (Part 3 + patch)."""

import pytest
from pydantic import ValidationError

from serveverdict.metrics.records import (
    MetricStatus,
    RequestRecord,
    RunManifest,
    Summary,
    VerdictCard,
)


def _record_kwargs(**overrides):
    base = dict(
        run_id="run-001",
        request_id="req-001",
        experiment_id="b1_prefill_vs_decode",
        backend="vllm",
        model_id="Qwen/Qwen2.5-7B-Instruct-AWQ",
        model_revision="test_rev",
        gpu_name="Tesla T4",
        hardware_class="t4_16gb",
        workload="classifier",
        phase="measured",
        schedule="closed_loop",
        t_enqueue=100.0,
        t_send=100.01,
        t_first_token=100.25,
        t_end=101.0,
        client_queue_delay_s=0.01,
        ttft_s=0.24,
        decode_s=0.75,
        service_total_s=0.99,
        user_total_s=1.0,
        input_tokens=64,
        output_tokens=16,
        max_tokens=16,
        token_source="engine_api",
        decode_tps=20.0,
        finish_reason="stop",
        status=MetricStatus.OK,
    )
    base.update(overrides)
    return base


def test_request_record_valid_ok():
    record = RequestRecord(**_record_kwargs(item_id="cls-001", output_text="billing"))
    assert record.status == MetricStatus.OK
    assert record.item_id == "cls-001"
    assert record.output_text == "billing"


def test_request_record_new_fields_default_to_none():
    record = RequestRecord(**_record_kwargs())
    assert record.item_id is None
    assert record.output_text is None


def test_request_record_rejects_bad_status():
    with pytest.raises(ValidationError):
        RequestRecord(**_record_kwargs(status="unsupported_status"))  # type: ignore[arg-type]


def test_request_record_rejects_invalid_timestamps():
    with pytest.raises(ValidationError, match="earlier than t_send"):
        RequestRecord(**_record_kwargs(t_first_token=99.0))


def test_run_manifest_serialization():
    manifest = RunManifest(
        run_id="run-001",
        experiment_id="b1_prefill_vs_decode",
        git_commit="abcdef012345",
        hardware_class="t4_16gb",
        gpu_name="Tesla T4",
        vram_total_mb=15109,
        driver="535.129.03",
        cuda="12.2",
        software_versions={"vllm": "0.4.2", "torch": "2.2.1"},
        pip_freeze_hash="hash_12345",
        backend="vllm",
        model_id="Qwen/Qwen2.5-7B-Instruct-AWQ",
        model_revision="rev123",
        tokenizer_revision="tok123",
        dataset_hash="deadbeef",
        server_command="python -m vllm.entrypoints.openai.api_server --model Qwen/Qwen2.5-7B-Instruct-AWQ",
        engine_config={"max_num_batched_tokens": 2048},
        workload_config={"workload_id": "classifier"},
        slo_version=0,
        slo_snapshot={"classifier": {"ttft_max_s": 1.0}},
        n_requests=50,
        warmup=10,
        seed=4242,
    )
    data = manifest.model_dump()
    assert data["backend"] == "vllm"
    assert data["dataset_hash"] == "deadbeef"
    assert manifest.kernel_path_note == "T4 AWQ slower dequant path; no Marlin"
    # round-trip
    assert RunManifest.model_validate(manifest.model_dump()) == manifest


def _summary_kwargs(**overrides):
    base = dict(
        run_id="run-001",
        experiment_id="b1_prefill_vs_decode",
        backend="vllm",
        workload="classifier",
        n_requests=50,
        n_ok=49,
        input_tokens_total=3200,
        output_tokens_total=784,
        service_total_p50=0.8,
        service_total_p95=1.4,
        service_total_max=1.9,
        user_total_p50=0.81,
        user_total_p95=1.41,
        user_total_max=1.91,
        aggregate_tps=25.0,
        rps=2.0,
        goodput=0.96,
        error_rate=0.0,
        timeout_rate=0.02,
        shed_rate=0.0,
        confidence_label="measured",
    )
    base.update(overrides)
    return base


def test_summary_requires_confidence_label():
    """No silent 'measured' default: omitting it must fail."""
    kwargs = _summary_kwargs()
    del kwargs["confidence_label"]
    with pytest.raises(ValidationError):
        Summary(**kwargs)


def test_summary_counts_round_trip():
    s = Summary(**_summary_kwargs())
    assert s.n_requests == 50
    assert s.n_ok == 49
    assert s.input_tokens_total == 3200
    assert s.output_tokens_total == 784
    assert s.confidence_label == "measured"


def test_verdict_card_creation():
    card = VerdictCard(
        case="b1_rag_heavy",
        bottleneck="prefill",
        evidence="TTFT represents 78% of total service time on 4k context.",
        recommendation="Enable chunked prefill or prefix caching.",
        expected_effect="[theoretical] Reduce TTFT; confirm by a same-session B8 A/B rerun.",
        confidence="theoretical",
        caveats=["AWQ dequant overhead applies."],
        source_runs=["run-001", "run-002"],
    )
    assert card.bottleneck == "prefill"
    assert card.confidence == "theoretical"
