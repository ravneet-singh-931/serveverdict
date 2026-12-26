"""records.py -- Pydantic data schemas for ServeVerdict audit runs.

Implements immutable data contracts for:
- RequestRecord: Per-request latency, token counts, timestamps, and quality results.
- RunManifest: Run-level hardware, software, config, and environment capture.
- Summary: Statistical aggregates, percentiles, goodput, and confidence labels.
- VerdictCard: Automated diagnostic verdicts, evidence, and recommendations.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class MetricStatus(str, Enum):
    """Execution status for an inference request record."""
    OK = "ok"
    TIMEOUT = "timeout"
    ERROR = "error"
    TRUNCATED = "truncated"
    CLIENT_SHED = "client_shed"


class QualityResult(BaseModel):
    """Result of deterministic quality evaluation on a request output."""
    model_config = ConfigDict(frozen=True)

    passed: bool
    quality_type: str
    score: Optional[float] = None
    details: Dict[str, Any] = Field(default_factory=dict)


class RequestRecord(BaseModel):
    """Full lifecycle record for a single inference request."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    record_version: int = 0
    run_id: str
    request_id: str
    experiment_id: str
    backend: str
    model_id: str
    model_revision: str
    gpu_name: str
    hardware_class: str
    workload: str
    item_id: Optional[str] = None
    phase: Literal["warmup", "measured", "shakedown"]
    schedule: Literal["closed_loop", "open_loop"]
    repeat_index: int = 0
    arm_order_index: int = 0

    # Monotonic timestamps and wall-clock times
    t_enqueue: float
    t_send: float
    t_first_token: Optional[float] = None
    t_end: float

    # Calculated durations (seconds)
    client_queue_delay_s: float
    ttft_s: Optional[float] = None
    decode_s: Optional[float] = None
    service_total_s: float
    user_total_s: float

    # Token counters
    input_tokens: int
    output_tokens: int
    output_tokens_target: Optional[int] = None
    output_len_hit: Optional[bool] = None
    min_tokens: Optional[int] = None
    max_tokens: int
    token_source: Literal["engine_api", "tokenizer_fallback", "mock"]

    # Throughput and completion
    decode_tps: Optional[float] = None
    finish_reason: Optional[str] = None
    status: MetricStatus
    error: Optional[str] = None
    output_text: Optional[str] = None

    # Deterministic checks and engine raw fields
    quality: Optional[QualityResult] = None
    engine_native: Dict[str, Any] = Field(default_factory=dict)

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: MetricStatus) -> MetricStatus:
        if v not in MetricStatus:
            raise ValueError(f"Invalid status: {v}")
        return v

    @model_validator(mode="after")
    def validate_durations(self) -> RequestRecord:
        if self.status == MetricStatus.OK:
            if self.t_first_token is not None:
                if self.t_first_token < self.t_send:
                    raise ValueError("t_first_token cannot be earlier than t_send")
                if self.t_end < self.t_first_token:
                    raise ValueError("t_end cannot be earlier than t_first_token")
            if self.service_total_s < 0 or self.user_total_s < 0:
                raise ValueError("Durations cannot be negative")
        return self


class RunManifest(BaseModel):
    """Manifest describing run-level environment, configs, and software pins."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    run_id: str
    experiment_id: str
    timestamp_utc: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    git_commit: str
    hardware_class: str
    gpu_name: str
    vram_total_mb: int
    driver: str
    cuda: str
    software_versions: Dict[str, str]
    pip_freeze_hash: str
    smoke_ref: Optional[str] = None

    backend: str
    model_id: str
    model_revision: Optional[str] = None
    tokenizer_revision: Optional[str] = None
    dataset_hash: Optional[str] = None
    server_command: Optional[str] = None

    engine_config: Dict[str, Any]
    workload_config: Dict[str, Any]
    slo_version: int
    slo_snapshot: Dict[str, Any]

    n_requests: int
    warmup: int
    seed: int
    repeat_index: int = 0
    arm_order_index: int = 0

    cold_start: Dict[str, Optional[float]] = Field(default_factory=dict)
    metrics_pre_ref: Optional[str] = None
    metrics_post_ref: Optional[str] = None
    output_len_compliance: Optional[float] = None
    kernel_path_note: str = "T4 AWQ slower dequant path; no Marlin"
    notes: Optional[str] = None


class Summary(BaseModel):
    """Statistical summary aggregating all requests in an experiment run."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    run_id: str
    experiment_id: str
    backend: str
    workload: str

    n_requests: int
    n_ok: int
    input_tokens_total: int
    output_tokens_total: int

    ttft_p50: Optional[float] = None
    ttft_p95: Optional[float] = None
    ttft_max: Optional[float] = None

    service_total_p50: float
    service_total_p95: float
    service_total_max: float

    user_total_p50: float
    user_total_p95: float
    user_total_max: float

    decode_tps_p50: Optional[float] = None
    decode_tps_p95: Optional[float] = None
    decode_p50_s: Optional[float] = None
    decode_p95_s: Optional[float] = None
    decode_max_s: Optional[float] = None
    aggregate_tps: float

    rps: float
    offered_rps: Optional[float] = None
    accepted_rps: Optional[float] = None

    goodput: float
    error_rate: float
    timeout_rate: float
    shed_rate: float
    cache_hit_rate: Optional[float] = None

    engine_metrics_delta: Dict[str, float] = Field(default_factory=dict)
    gauge_peak: Dict[str, float] = Field(default_factory=dict)
    gauge_mean: Dict[str, float] = Field(default_factory=dict)

    quality_pass_rate: Optional[float] = None
    output_len_compliance: Optional[float] = None
    # Assembly-v1 confidence vocabulary. Do not add legacy pack labels here.
    confidence_label: Literal["measured", "simulated", "theoretical", "shakedown"]
    caveats: List[str] = Field(default_factory=list)


class VerdictCard(BaseModel):
    """Diagnostic verdict and bottleneck recommendation card."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    case: str
    bottleneck: Literal["prefill", "decode", "queueing", "kv_capacity", "cache_opportunity", "quality_regression", "inconclusive"]
    evidence: str
    recommendation: str
    expected_effect: str
    confidence: Literal["measured", "simulated", "theoretical", "shakedown"]
    caveats: List[str] = Field(default_factory=list)
    source_runs: List[str] = Field(default_factory=list)
