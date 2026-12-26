"""Small deterministic factories shared by the test suite."""

from __future__ import annotations

from typing import Any

from serveverdict.metrics.records import MetricStatus, RequestRecord, RunManifest, Summary
from serveverdict.runner.core import RunIdentity


def make_record(**overrides: Any) -> RequestRecord:
    values = {
        "run_id": "run-test",
        "request_id": "req-test",
        "experiment_id": "b1",
        "backend": "mock",
        "model_id": "mock-model",
        "model_revision": "rev",
        "gpu_name": "CPU/None",
        "hardware_class": "shakedown",
        "workload": "classifier",
        "item_id": "cls-001",
        "phase": "measured",
        "schedule": "closed_loop",
        "t_enqueue": 0.0,
        "t_send": 1.0,
        "t_first_token": 1.2,
        "t_end": 2.0,
        "client_queue_delay_s": 0.0,
        "ttft_s": 0.2,
        "decode_s": 0.8,
        "service_total_s": 1.0,
        "user_total_s": 2.0,
        "input_tokens": 10,
        "output_tokens": 16,
        "output_tokens_target": None,
        "output_len_hit": None,
        "min_tokens": None,
        "max_tokens": 16,
        "token_source": "mock",
        "decode_tps": 18.75,
        "finish_reason": "stop",
        "status": MetricStatus.OK,
        "output_text": "billing",
    }
    values.update(overrides)
    return RequestRecord(**values)


def make_summary(**overrides: Any) -> Summary:
    values = {
        "run_id": "run-test",
        "experiment_id": "b1",
        "backend": "mock",
        "workload": "classifier",
        "n_requests": 30,
        "n_ok": 30,
        "input_tokens_total": 300,
        "output_tokens_total": 480,
        "ttft_p50": 0.2,
        "ttft_p95": 0.3,
        "ttft_max": 0.4,
        "service_total_p50": 1.0,
        "service_total_p95": 1.2,
        "service_total_max": 1.5,
        "user_total_p50": 1.1,
        "user_total_p95": 1.3,
        "user_total_max": 1.6,
        "decode_tps_p50": 20.0,
        "decode_tps_p95": 18.0,
        "aggregate_tps": 20.0,
        "rps": 2.0,
        "goodput": 1.0,
        "error_rate": 0.0,
        "timeout_rate": 0.0,
        "shed_rate": 0.0,
        "quality_pass_rate": 1.0,
        "output_len_compliance": 1.0,
        "confidence_label": "measured",
    }
    values.update(overrides)
    return Summary(**values)


def make_manifest(identity: RunIdentity, n_requests: int = 1) -> RunManifest:
    return RunManifest(
        run_id=identity.run_id,
        experiment_id=identity.experiment_id,
        git_commit="test-commit",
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


def make_identity(**overrides: Any) -> RunIdentity:
    values = {
        "run_id": "run-test",
        "experiment_id": "b1",
        "backend": "mock",
        "model_id": "mock-model",
        "model_revision": "rev",
        "gpu_name": "CPU/None",
        "hardware_class": "shakedown",
        "workload": "classifier",
        "schedule": "closed_loop",
        "seed": 7,
    }
    values.update(overrides)
    return RunIdentity(**values)
