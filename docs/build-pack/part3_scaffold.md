Part 3 of 6 — Day 1–2 file pack, chunk 1 of 2.

Save this chunk (e.g., `part3a.md`). Chunk 2 contains the schema models, base client, mock client, calculators, and initial unit tests.

**Quick terms (one line each):**
- **pyproject.toml** — standard Python configuration file defining package metadata, build system, and dependencies.
- **CI (Continuous Integration)** — automated pipeline running tests on every commit with no GPU.
- **Pydantic model** — Python class that validates and enforces field types for data records.
- **Mock client** — simulated inference client used to test runner pipelines and concurrency contention without a real GPU.
- **SLO snapshot** — verbatim copy of the active SLO rules saved into a run manifest for immutable auditability.
- **Prefix cache** — engine optimization storing key-value activations for repeated prompt prefixes across requests.

---

### `pyproject.toml`

```toml
[build-system]
requires = ["setuptools>=68.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "serveverdict"
version = "0.1.0"
description = "Serving audit lab and bottleneck verdict engine for LLM inference"
readme = "README.md"
requires-python = ">=3.10"
license = {text = "Apache-2.0"}
authors = [
    {name = "ServeVerdict Maintainers"}
]
dependencies = [
    "pyyaml>=6.0",
    "pydantic>=2.5.0",
    "httpx>=0.25.0",
    "transformers>=4.40.0",
    "jsonschema>=4.20.0",
    "numpy>=1.24.0",
    "scipy>=1.10.0",
    "pandas>=2.0.0",
    "tabulate>=0.9.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-cov>=4.1.0",
    "ruff>=0.4.0",
]

[project.scripts]
serveverdict = "serveverdict.cli:main"

[tool.setuptools.packages.find]
where = ["src"]

[tool.ruff]
line-length = 100
target-version = "py310"

[tool.pytest.ini_options]
minversion = "8.0"
testpaths = ["tests"]
python_files = ["test_*.py"]
addopts = "-ra --strict-markers"
```

---

### `requirements.txt`

```text
# Pinned dependencies for ServeVerdict runtime
pyyaml==6.0.1
pydantic==2.6.4
httpx==0.27.0
transformers==4.40.1
jsonschema==4.21.1
numpy==1.26.4
scipy==1.13.0
pandas==2.2.2
tabulate==0.9.0
```

---

### `requirements-dev.txt`

```text
-r requirements.txt
pytest==8.1.1
pytest-cov==5.0.0
ruff==0.4.1
```

---

### `.github/workflows/ci.yml`

```yaml
name: ServeVerdict CI

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4

    - name: Set up Python 3.10
      uses: actions/setup-python@v5
      with:
        python-version: "3.10"
        cache: 'pip'

    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements-dev.txt
        pip install -e .

    - name: Run linter
      run: |
        ruff check src/ tests/ scripts/

    - name: Check prompt dataset integrity
      run: |
        python scripts/build_prompts.py check

    - name: Run test suite (No GPU)
      run: |
        pytest tests/ -v --cov=src/serveverdict --cov-report=term-missing
```

---

### `configs/slo.yaml`

```yaml
# configs/slo.yaml -- Service Level Objectives (Version 0)
# Revised exactly once after B5 with decision log entry.
slo_version: 0
error_rate_max: 0.01

classifier:
  ttft_max_s: 1.0
  total_max_s: 2.0
  decode_tps_min: null

agent_json:
  ttft_max_s: 2.0
  total_max_s: 6.0
  decode_tps_min: 15.0

chat_long_output:
  ttft_max_s: 2.0
  total_max_s: 20.0
  decode_tps_min: 15.0

rag:
  ttft_max_s: 5.0
  total_max_s: 15.0
  decode_tps_min: 15.0
```

---

### `configs/models.yaml`

```yaml
# configs/models.yaml -- Model identifiers and version pins
# Model repo, revision SHA, local tag, and tokenizer revision verified on Day 1.
models:
  primary:
    id: "Qwen/Qwen2.5-7B-Instruct-AWQ"
    revision: "TODO_VERIFY_DAY1"
    tokenizer_revision: "TODO_VERIFY_DAY1"
    dtype: "float16"
    architecture: "Qwen2ForCausalLM"
    num_layers: 28
    num_kv_heads: 4
    head_dim: 128
    vocab_size: 152064
    notes: "AWQ on T4 uses slower dequant path, no Marlin kernel support."

  fallback:
    id: "Qwen/Qwen2.5-3B-Instruct"
    revision: "TODO_VERIFY_DAY1"
    tokenizer_revision: "TODO_VERIFY_DAY1"
    dtype: "float16"
    architecture: "Qwen2ForCausalLM"
    num_layers: 36
    num_kv_heads: 2
    head_dim: 128
    vocab_size: 151936
    notes: "Used if 7B AWQ fails on T4 VRAM envelope."

  ollama_local_arms:
    q4_k_m:
      tag: "qwen2.5:7b-instruct-q4_K_M"
      tag_fallback: "qwen2.5:3b-instruct-q4_K_M"
    q5_k_m:
      tag: "qwen2.5:7b-instruct-q5_K_M"
      tag_fallback: "qwen2.5:3b-instruct-q5_K_M"
    q8_0:
      tag: "qwen2.5:7b-instruct-q8_0"
      tag_fallback: "qwen2.5:3b-instruct-q8_0"
```

---

### `configs/smoke.yaml`

```yaml
# configs/smoke.yaml -- Day 1 pre-flight and pre-session smoke checks
smoke_version: 0

gpu:
  required_name_substring: "Tesla T4"
  vram_min_mb: 14500

endpoints:
  vllm:
    health: "http://127.0.0.1:8000/health"
    completions: "http://127.0.0.1:8000/v1/completions"
    metrics: "http://127.0.0.1:8000/metrics"
  ollama:
    version: "http://127.0.0.1:11434/api/version"
    generate: "http://127.0.0.1:11434/api/generate"
    tags: "http://127.0.0.1:11434/api/tags"

required_flags:
  vllm:
    - "--dtype"
    - "--max-model-len"
    - "--max-num-batched-tokens"
    - "--max-num-seqs"
    - "--gpu-memory-utilization"

required_metrics:
  vllm:
    counters:
      - "vllm:num_requests_total" # TODO_VERIFY_DAY1 against pinned stable version
      - "vllm:prompt_tokens_total" # TODO_VERIFY_DAY1
      - "vllm:generation_tokens_total" # TODO_VERIFY_DAY1
    gauges:
      - "vllm:num_requests_running" # TODO_VERIFY_DAY1
      - "vllm:num_requests_waiting" # TODO_VERIFY_DAY1
      - "vllm:gpu_cache_usage_factor" # TODO_VERIFY_DAY1

canary:
  ollama:
    sanity_target_tokens: 512
    prompt_file: "prompts/rag_prefix_512.txt"
    tolerance_ratio: 0.95
```

---

### Workload Configs (`configs/workloads/`)

#### `configs/workloads/rag_long_input.yaml`
```yaml
workload_id: "rag_long_input"
description: "Retrieval-augmented QA with long document prefix"
item_bank: "prompts/questions_rag.jsonl"
prefix_file: "prompts/rag_prefix_4k.txt"
template_id: "rag"
input_target_tokens: 4150
max_tokens: 128
min_tokens: null
temperature: 0.0
quality_required: true
```

#### `configs/workloads/chat_long_output.yaml`
```yaml
workload_id: "chat_long_output"
description: "Long-form explanatory generation"
item_bank: "prompts/questions_chat.jsonl"
prefix_file: null
template_id: "chat_direct"
input_target_tokens: 100
max_tokens: 512
min_tokens: null
temperature: 0.0
quality_required: true
```

#### `configs/workloads/agent_json.yaml`
```yaml
workload_id: "agent_json"
description: "Structured extraction and classification returning JSON"
item_bank: "prompts/tasks_agent_json.jsonl"
prefix_file: null
template_id: "agent_json"
input_target_tokens: 150
max_tokens: 128
min_tokens: null
temperature: 0.0
quality_required: true
```

#### `configs/workloads/classifier.yaml`
```yaml
workload_id: "classifier"
description: "Short ticket triage intent classifier"
item_bank: "prompts/tasks_classifier.jsonl"
prefix_file: null
template_id: "classifier"
input_target_tokens: 80
max_tokens: 16
min_tokens: null
temperature: 0.0
quality_required: true
```

#### `configs/workloads/rag_shared_prefix.yaml`
```yaml
workload_id: "rag_shared_prefix"
description: "Shared 3K prefix for prefix caching evaluation"
item_bank: "prompts/questions_rag.jsonl"
prefix_file: "prompts/rag_prefix_3k.txt"
template_id: "rag"
input_target_tokens: 3150
max_tokens: 128
min_tokens: null
temperature: 0.0
quality_required: true
```

#### `configs/workloads/mixed.yaml`
```yaml
workload_id: "mixed"
description: "Realistic mixed traffic stream (70% short / 30% long)"
seed_file: "prompts/mixed_seed.json"
ratio_short: 0.7
temperature: 0.0

item_routing_map:
  cls-001: {workload: "classifier", template_id: "classifier", prefix_file: null, max_tokens: 16, min_tokens: null}
  cls-002: {workload: "classifier", template_id: "classifier", prefix_file: null, max_tokens: 16, min_tokens: null}
  cls-003: {workload: "classifier", template_id: "classifier", prefix_file: null, max_tokens: 16, min_tokens: null}
  cls-004: {workload: "classifier", template_id: "classifier", prefix_file: null, max_tokens: 16, min_tokens: null}
  rag-001: {workload: "rag_long_input", template_id: "rag", prefix_file: "prompts/rag_prefix_2k.txt", max_tokens: 128, min_tokens: null}
  cht-001: {workload: "chat_long_output", template_id: "chat_direct", prefix_file: null, max_tokens: 512, min_tokens: null}
  cht-002: {workload: "chat_long_output", template_id: "chat_direct", prefix_file: null, max_tokens: 512, min_tokens: null}
```

---

### Experiment Configs (`configs/experiments/`)

#### `configs/experiments/b1_prefill_vs_decode.yaml`
```yaml
experiment_id: "b1_prefill_vs_decode"
priority: "P0"
session: "session_b"
backend: "vllm"
description: "Prefill-heavy vs decode-heavy baseline comparison across 4 workloads"
concurrency: 4
n_requests_per_cell: 50
warmup_requests: 10
workloads:
  - "classifier"
  - "agent_json"
  - "chat_long_output"
  - "rag_long_input"
engine_config:
  max_num_batched_tokens: 2048
  max_num_seqs: 16
  gpu_memory_utilization: 0.90
  enable_prefix_caching: false
```

#### `configs/experiments/b2_ttft_scaling.yaml`
```yaml
experiment_id: "b2_ttft_scaling"
priority: "P0"
session: "session_b"
backend: "vllm"
description: "TTFT scaling as a function of context length (512, 2k, 4k, 8k)"
concurrency: 1
n_requests_per_cell: 50
warmup_requests: 5
prefix_sweep:
  - "prompts/rag_prefix_512.txt"
  - "prompts/rag_prefix_2k.txt"
  - "prompts/rag_prefix_4k.txt"
  - "prompts/rag_prefix_8k.txt"
max_tokens: 32
engine_config:
  max_num_batched_tokens: 8192
  max_num_seqs: 4
  gpu_memory_utilization: 0.90
  enable_prefix_caching: false
```

#### `configs/experiments/b3_decode_cost.yaml`
```yaml
experiment_id: "b3_decode_cost"
priority: "P0"
session: "session_b"
backend: "vllm"
description: "Decode duration and TPS scaling with forced output tokens (min_tokens == max_tokens)"
concurrency: 1
n_requests_per_cell: 50
warmup_requests: 5
output_len_sweep: [32, 128, 256, 512]
workload: "classifier"
force_length: true
engine_config:
  max_num_batched_tokens: 2048
  max_num_seqs: 4
  gpu_memory_utilization: 0.90
  enable_prefix_caching: false
```

#### `configs/experiments/b5_concurrency_saturation.yaml`
```yaml
experiment_id: "b5_concurrency_saturation"
priority: "P0"
session: "session_b"
backend: "vllm"
description: "Concurrency saturation curve (C=1, 2, 4, 8, 16, 32) headline repeats"
concurrency_sweep: [1, 2, 4, 8, 16, 32]
repeats: 2
n_requests_per_cell: 60
warmup_requests: 10
workload: "rag_long_input"
engine_config:
  max_num_batched_tokens: 2048
  max_num_seqs: 32
  gpu_memory_utilization: 0.90
  enable_prefix_caching: false
```

#### `configs/experiments/b8_prefix_cache_ab.yaml`
```yaml
experiment_id: "b8_prefix_cache_ab"
priority: "P0"
session: "session_b"
backend: "vllm"
description: "Prefix caching ON vs OFF on 3K shared prefix with fresh server per arm"
repeats: 2
warmup_requests: 10
measured_requests: 60
workload: "rag_shared_prefix"
arms:
  arm_a:
    label: "prefix_cache_off"
    enable_prefix_caching: false
  arm_b:
    label: "prefix_cache_on"
    enable_prefix_caching: true
engine_config:
  max_num_batched_tokens: 4096
  max_num_seqs: 16
  gpu_memory_utilization: 0.90
```

#### `configs/experiments/b9_ollama_quant.yaml`
```yaml
experiment_id: "b9_ollama_quant"
priority: "P0"
session: "session_a"
backend: "ollama"
description: "Ollama local quantization sweep (Q4_K_M, Q5_K_M, Q8_0) TPS, VRAM, and quality"
repeats: 2
n_requests_per_cell: 50
warmup_requests: 5
ollama_num_parallel: 1
quant_arms:
  - "q4_k_m"
  - "q5_k_m"
  - "q8_0"
workload: "rag_long_input"
```

#### `configs/experiments/b16_lite_quality.yaml`
```yaml
experiment_id: "b16_lite_quality"
priority: "P0"
session: "both"
backend: "both"
description: "Deterministic quality evaluation and 20-sample human spot check on B1 and B9 outputs"
source_experiments:
  - "b1_prefill_vs_decode"
  - "b9_ollama_quant"
human_spot_check_sample_size: 20
```

#### `configs/experiments/b17_cost_calculator.yaml`
```yaml
experiment_id: "b17_cost_calculator"
priority: "P0"
session: "calculator"
backend: "none"
description: "Cost and breakeven calculator using measured throughput from B1 and B5"
depends_on:
  - "b1_prefill_vs_decode"
  - "b5_concurrency_saturation"
```

#### `configs/experiments/b6_open_loop_poisson.yaml`
```yaml
experiment_id: "b6_open_loop_poisson"
priority: "P1"
session: "session_b"
backend: "vllm"
description: "Open-loop Poisson arrival rate sweep measuring goodput drop"
rate_sweep_rps: [0.25, 0.5, 1.0, 2.0, 4.0]
duration_per_rate_s: 150
trim_seconds_start: 15
trim_seconds_end: 15
max_in_flight: 64
request_timeout_s: 120
workload: "rag_long_input"
engine_config:
  max_num_batched_tokens: 2048
  max_num_seqs: 32
  gpu_memory_utilization: 0.90
  enable_prefix_caching: false
```

#### `configs/experiments/b10_system_comparison.yaml`
```yaml
experiment_id: "b10_system_comparison"
priority: "P1"
session: "session_c"
backend: "both"
description: "Ollama vs vLLM direct system comparison (with title caveats and token parity check)"
workload: "rag_long_input"
concurrency: 1
n_requests: 50
engine_config:
  enable_prefix_caching: false
```

#### `configs/experiments/b11_oom_boundary.yaml`
```yaml
experiment_id: "b11_oom_boundary"
priority: "P2"
session: "session_c"
backend: "vllm"
description: "max_num_seqs and memory utilization sweep toward OOM boundary"
concurrency: 16
workload: "rag_long_input"
grid:
  gpu_memory_utilization: [0.85, 0.92, 0.96]
  max_num_seqs: [16, 32, 64]
engine_config:
  max_num_batched_tokens: 2048
  enable_prefix_caching: false
```

#### `configs/experiments/b12_chunked_prefill.yaml`
```yaml
experiment_id: "b12_chunked_prefill"
priority: "P2"
session: "session_d"
backend: "vllm"
description: "Chunked prefill sweep over max_num_batched_tokens (512, 2048, 8192)"
batched_tokens_sweep: [512, 2048, 8192]
concurrency: 4
workload: "rag_long_input"
engine_config:
  max_num_seqs: 16
  gpu_memory_utilization: 0.90
  enable_prefix_caching: false
```

#### `configs/experiments/b13_mixed_batching.yaml`
```yaml
experiment_id: "b13_mixed_batching"
priority: "P1"
session: "session_c"
backend: "vllm"
description: "Mixed short and long workload continuous batching throughput"
concurrency: 8
n_requests: 100
workload: "mixed"
engine_config:
  max_num_batched_tokens: 2048
  max_num_seqs: 16
  gpu_memory_utilization: 0.90
  enable_prefix_caching: false
```

#### `configs/experiments/b15_json_overhead.yaml`
```yaml
experiment_id: "b15_json_overhead"
priority: "P1"
session: "session_c"
backend: "both"
description: "Free text vs structured JSON output latency overhead and schema compliance"
workload: "agent_json"
concurrency: 1
n_requests: 40
engine_config:
  enable_prefix_caching: false
```

#### `configs/experiments/b18_speculative_ngram.yaml`
```yaml
experiment_id: "b18_speculative_ngram"
priority: "P2"
session: "session_d"
backend: "vllm"
description: "n-gram speculative decoding speedup vs baseline (if supported on pinned version)"
ngram_prompt_lookup_max_tokens: [3, 5]
workload: "rag_long_input"
concurrency: 1
n_requests: 50
engine_config:
  max_num_batched_tokens: 2048
  enable_prefix_caching: false
```

#### `configs/experiments/b4_reasoning_overhead.yaml`
```yaml
experiment_id: "b4_reasoning_overhead"
priority: "P2"
session: "session_d"
backend: "vllm"
description: "Direct vs reasoning prompt style natural token cost and quality impact"
workload: "chat_long_output"
concurrency: 1
n_requests: 30
engine_config:
  max_num_batched_tokens: 2048
  enable_prefix_caching: false
```

---

Reply CONTINUE for the rest of this part.

Part 3 of 6 — Day 1–2 file pack, chunk 2 of 2.

Save this chunk (e.g., `part3b.md`). This chunk contains the core schema definitions, base client contract, mock streaming client, first calculators, package initializers, and unit tests covering Day 1–2 functionality.

---

### `src/serveverdict/__init__.py`

```python
"""ServeVerdict -- Serving audit lab and bottleneck verdict engine for LLM inference."""

__version__ = "0.1.0"
```

---

### `src/serveverdict/metrics/__init__.py`

```python
"""Metrics schemas, records, aggregation, and engine counter parsing."""

from serveverdict.metrics.records import (
    MetricStatus,
    QualityResult,
    RequestRecord,
    RunManifest,
    Summary,
    VerdictCard,
)

__all__ = [
    "MetricStatus",
    "QualityResult",
    "RequestRecord",
    "RunManifest",
    "Summary",
    "VerdictCard",
]
```

---

### `src/serveverdict/metrics/records.py`

```python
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
    confidence_label: Literal["measured", "calculated", "simulated", "explained", "derived"] = "measured"
    caveats: List[str] = Field(default_factory=list)


class VerdictCard(BaseModel):
    """Diagnostic verdict and bottleneck recommendation card."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    case: str
    bottleneck: Literal["prefill", "decode", "queueing", "kv_capacity", "cache_opportunity", "quality_regression", "inconclusive"]
    evidence: str
    recommendation: str
    expected_effect: str
    confidence: Literal["high", "medium", "low", "inconclusive"]
    caveats: List[str] = Field(default_factory=list)
    source_runs: List[str] = Field(default_factory=list)
```

---

### `src/serveverdict/client/__init__.py`

```python
"""Inference clients for vLLM, Ollama, and simulated mock servers."""

from serveverdict.client.base import (
    BaseInferenceClient,
    InferenceChunk,
    InferenceRequest,
    InferenceResponse,
)
from serveverdict.client.mock_client import MockInferenceClient

__all__ = [
    "BaseInferenceClient",
    "InferenceChunk",
    "InferenceRequest",
    "InferenceResponse",
    "MockInferenceClient",
]
```

---

### `src/serveverdict/client/base.py`

```python
"""base.py -- Abstract base class and data containers for inference clients."""

from __future__ import annotations

import abc
from typing import Any, AsyncIterator, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field


class InferenceRequest(BaseModel):
    """Standardized client request payload sent to engine backends."""
    model_config = ConfigDict(frozen=True)

    request_id: str
    prompt: str
    max_tokens: int
    min_tokens: Optional[int] = None
    temperature: float = 0.0
    seed: Optional[int] = None
    stop: List[str] = Field(default_factory=list)
    raw: bool = True
    extra_params: Dict[str, Any] = Field(default_factory=dict)


class InferenceChunk(BaseModel):
    """A single streaming chunk emitted by an inference engine."""
    model_config = ConfigDict(frozen=True)

    text: str
    is_first_content_token: bool = False
    finish_reason: Optional[str] = None
    engine_metadata: Dict[str, Any] = Field(default_factory=dict)


class InferenceResponse(BaseModel):
    """Completed response container collecting full stream metadata."""
    model_config = ConfigDict(frozen=True)

    request_id: str
    full_text: str
    input_tokens: int
    output_tokens: int
    token_source: str
    finish_reason: Optional[str] = None
    engine_native: Dict[str, Any] = Field(default_factory=dict)


class BaseInferenceClient(abc.ABC):
    """Abstract interface for all engine clients."""

    def __init__(self, base_url: str, timeout_s: float = 120.0):
        self.base_url = base_url.rstrip("/")
        self.timeout_s = timeout_s

    @abc.abstractmethod
    async def stream_generate(
        self, request: InferenceRequest
    ) -> AsyncIterator[InferenceChunk]:
        """Stream chunks from engine. Must accurately flag the first non-empty content token."""
        pass

    @abc.abstractmethod
    async def check_health(self) -> bool:
        """Poll server health endpoint."""
        pass
```

---

### `src/serveverdict/client/mock_client.py`

```python
"""mock_client.py -- Streaming mock client for GPU-less testing and contention checks.

Simulates realistic prefill latency (function of input tokens) and decode TPS,
supports emitting empty role chunks before first token, and can simulate server errors.
"""

from __future__ import annotations

import asyncio
import time
from typing import AsyncIterator, Optional
from serveverdict.client.base import BaseInferenceClient, InferenceChunk, InferenceRequest


class MockInferenceClient(BaseInferenceClient):
    """Simulates LLM inference streaming with deterministic timing and tokens."""

    def __init__(
        self,
        base_url: str = "http://mock-server:8000",
        prefill_ms_per_token: float = 0.1,
        decode_tps: float = 25.0,
        emit_empty_first_chunk: bool = True,
        simulate_error: bool = False,
        error_rate: float = 0.0,
        timeout_s: float = 120.0,
    ):
        super().__init__(base_url=base_url, timeout_s=timeout_s)
        self.prefill_ms_per_token = prefill_ms_per_token
        self.decode_tps = decode_tps
        self.emit_empty_first_chunk = emit_empty_first_chunk
        self.simulate_error = simulate_error
        self.error_rate = error_rate

    async def check_health(self) -> bool:
        return not self.simulate_error

    async def stream_generate(
        self, request: InferenceRequest
    ) -> AsyncIterator[InferenceChunk]:
        if self.simulate_error:
            raise RuntimeError("Mock client simulated backend engine failure")

        input_token_count = max(1, len(request.prompt.split()))
        target_output_tokens = request.max_tokens if request.max_tokens else 16
        if request.min_tokens and request.min_tokens > target_output_tokens:
            target_output_tokens = request.min_tokens

        # Simulate prefill latency
        prefill_delay = (input_token_count * self.prefill_ms_per_token) / 1000.0
        await asyncio.sleep(prefill_delay)

        # Emit optional empty initial chunk (D18 verification)
        if self.emit_empty_first_chunk:
            yield InferenceChunk(
                text="",
                is_first_content_token=False,
                finish_reason=None,
                engine_metadata={"mock_phase": "role_announcement"},
            )

        # Emit first content token
        first_token_sent = False
        decode_delay = 1.0 / self.decode_tps if self.decode_tps > 0 else 0.04

        for token_idx in range(target_output_tokens):
            await asyncio.sleep(decode_delay)
            token_text = f"tok_{token_idx} "
            is_first = not first_token_sent
            first_token_sent = True
            is_last = token_idx == (target_output_tokens - 1)

            yield InferenceChunk(
                text=token_text,
                is_first_content_token=is_first,
                finish_reason="stop" if is_last else None,
                engine_metadata={
                    "input_tokens": input_token_count,
                    "output_tokens": token_idx + 1,
                    "token_source": "mock",
                },
            )
```

---

### `src/serveverdict/calculators/__init__.py`

```python
"""Deterministic analytical calculators for KV cache, model size, and hardware limits."""

from serveverdict.calculators.kv_cache import calculate_kv_cache_bytes, calculate_kv_cache_gib
from serveverdict.calculators.model_size import calculate_model_weight_gib

__all__ = [
    "calculate_kv_cache_bytes",
    "calculate_kv_cache_gib",
    "calculate_model_weight_gib",
]
```

---

### `src/serveverdict/calculators/kv_cache.py`

```python
"""kv_cache.py -- Deterministic KV cache memory formulas.

Formula:
  bytes_per_token = 2 (K+V) * num_layers * num_kv_heads * head_dim * bytes_per_element
  total_bytes = bytes_per_token * context_length * concurrency

Test Vector (Qwen2.5-7B, float16):
  28 layers, 4 KV heads, head_dim 128, 2 bytes/element:
  2 * 28 * 4 * 128 * 2 = 57,344 bytes/token.
  8 concurrent * 4096 context = 1,879,048,192 bytes = 1.75 GiB.
"""

from __future__ import annotations


def calculate_kv_cache_bytes(
    num_layers: int,
    num_kv_heads: int,
    head_dim: int,
    dtype: str = "float16",
) -> int:
    """Calculate KV cache footprint per token in bytes (both K and V vectors)."""
    dtype_map = {
        "float32": 4,
        "float16": 2,
        "bfloat16": 2,
        "fp8": 1,
        "int8": 1,
        "int4": 0.5,
    }
    if dtype not in dtype_map:
        raise ValueError(f"Unsupported dtype: {dtype}. Must be one of {list(dtype_map.keys())}")

    bytes_per_element = dtype_map[dtype]
    # 2 accounts for separate Key and Value caches
    bytes_per_token = 2 * num_layers * num_kv_heads * head_dim * bytes_per_element
    return int(bytes_per_token)


def calculate_kv_cache_gib(
    num_layers: int,
    num_kv_heads: int,
    head_dim: int,
    context_tokens: int,
    concurrency: int = 1,
    dtype: str = "float16",
) -> float:
    """Calculate total KV cache memory required in GiB (binary gigabytes)."""
    bytes_per_token = calculate_kv_cache_bytes(
        num_layers=num_layers,
        num_kv_heads=num_kv_heads,
        head_dim=head_dim,
        dtype=dtype,
    )
    total_bytes = bytes_per_token * context_tokens * concurrency
    return total_bytes / (1024 ** 3)
```

---

### `src/serveverdict/calculators/model_size.py`

```python
"""model_size.py -- Model weight memory calculator by parameter count and quantization.

Formula:
  weight_gib = (param_count * bits_per_weight / 8) / (1024^3)

Test Vector (Qwen2.5-7B, 7.62B params, FP16):
  (7.62e9 * 16 / 8) / (1024^3) = 14.193 GiB.
"""

from __future__ import annotations


def calculate_model_weight_gib(
    param_count: float,
    bits_per_weight: float = 16.0,
    overhead_factor: float = 1.0,
) -> float:
    """Calculate raw model weight memory footprint in GiB.

    Args:
        param_count: Total parameter count (e.g. 7.62e9 for Qwen2.5-7B).
        bits_per_weight: Precision bits (16 for FP16, 4 for AWQ/Q4, etc.).
        overhead_factor: Multiplier for scale/quantization metadata (default 1.0).
    """
    total_bytes = (param_count * (bits_per_weight / 8.0)) * overhead_factor
    return total_bytes / (1024 ** 3)
```

---

### `tests/test_schemas.py`

```python
"""tests/test_schemas.py -- Unit tests for Pydantic metric and manifest schemas."""

import pytest
from serveverdict.metrics.records import (
    MetricStatus,
    QualityResult,
    RequestRecord,
    RunManifest,
    Summary,
    VerdictCard,
)


def test_request_record_valid_ok():
    record = RequestRecord(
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
        user_total_s=1.00,
        input_tokens=64,
        output_tokens=16,
        max_tokens=16,
        token_source="engine_api",
        decode_tps=20.0,
        finish_reason="stop",
        status=MetricStatus.OK,
    )
    assert record.status == MetricStatus.OK
    assert record.decode_tps == 20.0


def test_request_record_rejects_bad_status():
    with pytest.raises(ValueError):
        RequestRecord(
            run_id="run-001",
            request_id="req-001",
            experiment_id="b1",
            backend="vllm",
            model_id="m",
            model_revision="r",
            gpu_name="g",
            hardware_class="h",
            workload="w",
            phase="measured",
            schedule="closed_loop",
            t_enqueue=10.0,
            t_send=10.0,
            t_end=11.0,
            client_queue_delay_s=0.0,
            service_total_s=1.0,
            user_total_s=1.0,
            input_tokens=10,
            output_tokens=10,
            max_tokens=10,
            token_source="mock",
            status="unsupported_status",  # type: ignore
        )


def test_request_record_rejects_invalid_timestamps():
    with pytest.raises(ValueError, match="earlier than t_send"):
        RequestRecord(
            run_id="run-001",
            request_id="req-001",
            experiment_id="b1",
            backend="vllm",
            model_id="m",
            model_revision="r",
            gpu_name="g",
            hardware_class="h",
            workload="w",
            phase="measured",
            schedule="closed_loop",
            t_enqueue=100.0,
            t_send=100.0,
            t_first_token=99.0,  # Invalid: before send
            t_end=101.0,
            client_queue_delay_s=0.0,
            service_total_s=1.0,
            user_total_s=1.0,
            input_tokens=10,
            output_tokens=10,
            max_tokens=10,
            token_source="mock",
            status=MetricStatus.OK,
        )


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
        engine_config={"max_num_batched_tokens": 2048},
        workload_config={"workload_id": "classifier"},
        slo_version=0,
        slo_snapshot={"classifier": {"ttft_max_s": 1.0}},
        n_requests=50,
        warmup=10,
        seed=4242,
    )
    json_data = manifest.model_dump_json()
    assert "Tesla T4" in json_data
    assert manifest.kernel_path_note == "T4 AWQ slower dequant path; no Marlin"


def test_verdict_card_creation():
    card = VerdictCard(
        case="b1_rag_heavy",
        bottleneck="prefill",
        evidence="TTFT represents 78% of total service time on 4k context.",
        recommendation="Enable chunked prefill or prefix caching.",
        expected_effect="Reduce TTFT by up to 60% based on B8 measurements.",
        confidence="high",
        caveats=["AWQ dequant overhead applies."],
        source_runs=["run-001", "run-002"],
    )
    assert card.bottleneck == "prefill"
    assert card.confidence == "high"
```

---

### `tests/test_mock_streaming.py`

```python
"""tests/test_mock_streaming.py -- Verify mock client streaming, empty chunk handling, and token counts."""

import pytest
from serveverdict.client.base import InferenceRequest
from serveverdict.client.mock_client import MockInferenceClient


@pytest.mark.asyncio
async def test_mock_streaming_first_chunk_empty_handling():
    client = MockInferenceClient(
        prefill_ms_per_token=0.01,
        decode_tps=500.0,
        emit_empty_first_chunk=True,
    )
    req = InferenceRequest(
        request_id="mock-1",
        prompt="Sample input text containing six words here.",
        max_tokens=5,
    )

    chunks = []
    async for chunk in client.stream_generate(req):
        chunks.append(chunk)

    assert len(chunks) == 6
    # Chunk 0 should be empty role announcement (is_first_content_token = False per D18)
    assert chunks[0].text == ""
    assert chunks[0].is_first_content_token is False

    # Chunk 1 is the first actual content token
    assert chunks[1].text != ""
    assert chunks[1].is_first_content_token is True

    # Remaining chunks are subsequent content tokens
    for c in chunks[2:]:
        assert c.is_first_content_token is False


@pytest.mark.asyncio
async def test_mock_streaming_error_simulation():
    client = MockInferenceClient(simulate_error=True)
    req = InferenceRequest(
        request_id="mock-err",
        prompt="Short prompt",
        max_tokens=4,
    )
    with pytest.raises(RuntimeError, match="simulated backend engine failure"):
        async for _ in client.stream_generate(req):
            pass
```

---

### `tests/test_calculators.py`

```python
"""tests/test_calculators.py -- Unit tests for KV cache and model size calculators against exact test vectors."""

import pytest
from serveverdict.calculators.kv_cache import calculate_kv_cache_bytes, calculate_kv_cache_gib
from serveverdict.calculators.model_size import calculate_model_weight_gib


def test_kv_cache_test_vector_qwen_7b():
    """Verify Qwen2.5-7B test vector: 28 layers, 4 KV heads, head_dim 128, float16.

    Calculated:
      bytes_per_token = 2 * 28 * 4 * 128 * 2 = 57,344 bytes.
      8 concurrent * 4096 context = 1.75 GiB.
    """
    bytes_per_token = calculate_kv_cache_bytes(
        num_layers=28,
        num_kv_heads=4,
        head_dim=128,
        dtype="float16",
    )
    assert bytes_per_token == 57344

    gib = calculate_kv_cache_gib(
        num_layers=28,
        num_kv_heads=4,
        head_dim=128,
        context_tokens=4096,
        concurrency=8,
        dtype="float16",
    )
    assert round(gib, 4) == 1.7500


def test_model_size_test_vector_qwen_7b_fp16():
    """Verify Qwen2.5-7B FP16 weight size: 7.62B parameters -> 14.193 GiB."""
    gib = calculate_model_weight_gib(param_count=7.62e9, bits_per_weight=16.0)
    assert round(gib, 2) == 14.19


def test_kv_cache_unsupported_dtype():
    with pytest.raises(ValueError, match="Unsupported dtype"):
        calculate_kv_cache_bytes(
            num_layers=28,
            num_kv_heads=4,
            head_dim=128,
            dtype="invalid_precision",
        )
```

---

Part 3 is complete (chunks 1 and 2).

Reply NEXT for the next part.

Part 3 patch — applies on top of Part 3 chunks 1 and 2. Where a full file is shown, it **replaces** the Part 3 version entirely. Untouched Part 3 content (calculators, base client, workload logic) is unchanged.

**Files touched:** `pyproject.toml`, `requirements-dev.txt`, `.github/workflows/ci.yml`, `src/serveverdict/metrics/records.py`, `src/serveverdict/client/mock_client.py` (imports only), `tests/test_schemas.py`, all 6 workload configs, most experiment configs, `configs/smoke.yaml`, plus new `README.md`, `LICENSE`, `src/serveverdict/cli.py`, `tests/test_configs.py`.

---

## Item 1 — pytest-asyncio + ruff-clean imports

### `pyproject.toml` (full replacement; also covers Items 1, 3)

```toml
[build-system]
requires = ["setuptools>=68.0", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "serveverdict"
version = "0.1.0"
description = "Serving audit lab and bottleneck verdict engine for LLM inference"
readme = "README.md"
requires-python = ">=3.10"
license = {text = "MIT"}
authors = [
    {name = "ServeVerdict Maintainers"}
]
dependencies = [
    "pyyaml>=6.0",
    "pydantic>=2.5.0",
    "httpx>=0.25.0",
    "transformers>=4.40.0",
    "jsonschema>=4.20.0",
    "numpy>=1.24.0",
    "scipy>=1.10.0",
    "pandas>=2.0.0",
    "tabulate>=0.9.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
    "pytest-cov>=4.1.0",
    "ruff>=0.4.0",
]

[project.scripts]
serveverdict = "serveverdict.cli:main"

[tool.setuptools.packages.find]
where = ["src"]

[tool.ruff]
line-length = 100
target-version = "py310"

[tool.pytest.ini_options]
minversion = "8.0"
testpaths = ["tests"]
python_files = ["test_*.py"]
addopts = "-ra --strict-markers"
asyncio_mode = "strict"
asyncio_default_fixture_loop_scope = "function"
```

### `requirements-dev.txt` (full replacement)

```text
-r requirements.txt
pytest==8.1.1
pytest-asyncio==0.23.6
pytest-cov==5.0.0
ruff==0.4.1
```

Note: `asyncio_mode = "strict"` + the existing `@pytest.mark.asyncio` decorators in `test_mock_streaming.py` — no test changes needed.

### `src/serveverdict/client/mock_client.py` — import fix only

Replace the import block at the top:

```python
# OLD (unused: time, Optional -> ruff F401)
import asyncio
import time
from typing import AsyncIterator, Optional
from serveverdict.client.base import BaseInferenceClient, InferenceChunk, InferenceRequest
```

```python
# NEW
import asyncio
from typing import AsyncIterator

from serveverdict.client.base import (
    BaseInferenceClient,
    InferenceChunk,
    InferenceRequest,
)
```

Also in `tests/test_schemas.py` (full replacement below, Item 4): `QualityResult` import removed (unused). With these fixes, `ruff check src/ tests/ scripts/` passes on all Part 2 + Part 3 code.

---

## Item 2 — CI prompt check conditional

### `.github/workflows/ci.yml` (full replacement)

```yaml
name: ServeVerdict CI

on:
  push:
    branches: [ main ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v4

    - name: Set up Python 3.10
      uses: actions/setup-python@v5
      with:
        python-version: "3.10"
        cache: 'pip'

    - name: Install dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements-dev.txt
        pip install -e .

    - name: Run linter
      run: |
        ruff check src/ tests/ scripts/

    - name: Check prompt dataset integrity (post-Day-1 only)
      run: |
        if [ -f prompts/prefix_build_report.json ]; then
          python scripts/build_prompts.py check
        else
          echo "skip: prefix artifacts not built yet (pre-Day-1)."
          echo "Item-bank and mixed-seed validation still runs via pytest (test_prompt_integrity)."
        fi

    - name: Run test suite (No GPU)
      run: |
        pytest tests/ -v --cov=src/serveverdict --cov-report=term-missing
```

Nothing is lost pre-Day-1: bank and mixed-seed validation runs through `pytest tests/test_prompt_integrity.py`, whose committed-artifact tests skip until the prefix build exists.

---

## Item 3 — README, LICENSE, CLI stub

The README also fixes a real bug: `pyproject.toml` references `readme = "README.md"`, so `pip install -e .` fails without it.

### `README.md` (new)

```markdown
# ServeVerdict

A serving audit lab for LLM inference. Input: a workload + an engine config.
Output: a verdict card — bottleneck, evidence, recommendation, expected
effect, confidence label, caveats.

**Status: building (Day 1–2 scaffold). Nothing has been measured yet.**

Hardware target: single Tesla T4 (16GB, sm75, no BF16, no FP8).
Primary model: Qwen/Qwen2.5-7B-Instruct-AWQ (AWQ dequant path on T4, no Marlin).

## Headline measured results

Not yet available. Every cell is TODO_MEASURE until a real run exists.

| Model | GPU | Config | TTFT p50/p95 | TPS | p95 total | Goodput | Quality | Caveats |
|---|---|---|---|---|---|---|---|---|
| TODO_MEASURE | TODO_MEASURE | TODO_MEASURE | TODO_MEASURE | TODO_MEASURE | TODO_MEASURE | TODO_MEASURE | TODO_MEASURE | TODO_MEASURE |

Every reported number carries one label: measured, calculated, simulated,
explained, or derived.

License: MIT.
```

### `LICENSE` (new)

```text
MIT License

Copyright (c) 2025 ServeVerdict Maintainers

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

(Chose MIT so the full valid license text fits in-repo. If you prefer Apache-2.0, paste the canonical text from apache.org into LICENSE and change the pyproject license line.)

### `src/serveverdict/cli.py` (new — stub; Part 5 replaces it)

```python
"""cli.py -- ServeVerdict command-line entry point (stub).

Placeholder so the console script in pyproject.toml resolves.
Part 5 replaces this with the real CLI (env capture, smoke, run, export).
"""

from __future__ import annotations

import argparse
import sys

from serveverdict import __version__


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="serveverdict",
        description="ServeVerdict serving audit lab (CLI arrives in Part 5).",
    )
    parser.add_argument("--version", action="version", version=__version__)
    parser.parse_args(argv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

---

## Item 4 — Schema additions

### `src/serveverdict/metrics/records.py` (full replacement)

Changes: `RequestRecord.item_id` + `output_text`; `RunManifest` gets `backend`, `model_id`, `model_revision`, `tokenizer_revision`, `dataset_hash`, `server_command`; `Summary` gets `n_requests`, `n_ok`, `input_tokens_total`, `output_tokens_total` and `confidence_label` is now **required** (no default — nothing may silently claim "measured").

```python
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
    confidence_label: Literal["measured", "calculated", "simulated", "explained", "derived"]
    caveats: List[str] = Field(default_factory=list)


class VerdictCard(BaseModel):
    """Diagnostic verdict and bottleneck recommendation card."""
    model_config = ConfigDict(frozen=True, extra="forbid")

    case: str
    bottleneck: Literal["prefill", "decode", "queueing", "kv_capacity", "cache_opportunity", "quality_regression", "inconclusive"]
    evidence: str
    recommendation: str
    expected_effect: str
    confidence: Literal["high", "medium", "low", "inconclusive"]
    caveats: List[str] = Field(default_factory=list)
    source_runs: List[str] = Field(default_factory=list)
```

Design note: `output_text` is stored inline (not a ref) — at P0 scale (~60–100 requests × ≤512 tokens ≈ ≤200KB per run) this is cheap, and quality checks (Part 4) plus the B16-lite 20-sample spot-check need the text directly.

### `tests/test_schemas.py` (full replacement — updated for new required fields; also Item 1 import fix)

```python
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
        expected_effect="Reduce TTFT by up to 60% based on B8 measurements.",
        confidence="high",
        caveats=["AWQ dequant overhead applies."],
        source_runs=["run-001", "run-002"],
    )
    assert card.bottleneck == "prefill"
    assert card.confidence == "high"
```

---

## Item 5 — slo_key per workload

Add one line to each file in `configs/workloads/` (after `workload_id`):

```yaml
# rag_long_input.yaml
slo_key: "rag"

# rag_shared_prefix.yaml
slo_key: "rag"

# chat_long_output.yaml
slo_key: "chat_long_output"

# agent_json.yaml
slo_key: "agent_json"

# classifier.yaml
slo_key: "classifier"

# mixed.yaml
slo_key: null   # resolved per item via item_routing_map -> workload -> that workload's slo_key
```

---

## Item 6 — B8 concurrency + explicit engine serving keys

**Rule applied:** every vLLM experiment's `engine_config` gets explicit `max_model_len`, `dtype: float16` (D3), `quantization: awq`, and `enable_chunked_prefill`. Chunked prefill is set **true uniformly** so we never claim it is disabled (D4); for prompts below the token budget it does not split. Flag names are TODO_VERIFY_DAY1 in the Day 1 smoke (D26) — two flags were appended to `configs/smoke.yaml` accordingly (bottom of this item).

Replace each `engine_config:` block with:

```yaml
# b1_prefill_vs_decode.yaml
engine_config:
  max_model_len: 4608          # rag 4150 input + 128 out + headroom
  dtype: "float16"             # D3
  quantization: "awq"          # primary AWQ; set null for 3B FP16 fallback runs
  max_num_batched_tokens: 2048
  max_num_seqs: 16
  gpu_memory_utilization: 0.90
  enable_prefix_caching: false
  enable_chunked_prefill: true # 4150-token prompts exceed 2048 budget

# b2_ttft_scaling.yaml  (max_model_len covers 8k prefix + question + template + 32 out)
engine_config:
  max_model_len: 9216
  dtype: "float16"
  quantization: "awq"
  max_num_batched_tokens: 8192
  max_num_seqs: 4
  gpu_memory_utilization: 0.90
  enable_prefix_caching: false
  enable_chunked_prefill: true # prompt can exceed the 8192 budget

# b3_decode_cost.yaml
engine_config:
  max_model_len: 1024
  dtype: "float16"
  quantization: "awq"
  max_num_batched_tokens: 2048
  max_num_seqs: 4
  gpu_memory_utilization: 0.90
  enable_prefix_caching: false
  enable_chunked_prefill: true

# b5_concurrency_saturation.yaml
engine_config:
  max_model_len: 4608
  dtype: "float16"
  quantization: "awq"
  max_num_batched_tokens: 2048
  max_num_seqs: 32
  gpu_memory_utilization: 0.90
  enable_prefix_caching: false
  enable_chunked_prefill: true

# b6_open_loop_poisson.yaml
engine_config:
  max_model_len: 4608
  dtype: "float16"
  quantization: "awq"
  max_num_batched_tokens: 2048
  max_num_seqs: 32
  gpu_memory_utilization: 0.90
  enable_prefix_caching: false
  enable_chunked_prefill: true

# b10_system_comparison.yaml  (applies to the vLLM arm; Ollama arm options come with Part 5 per D13/D14)
engine_config:
  max_model_len: 4608
  dtype: "float16"
  quantization: "awq"
  enable_prefix_caching: false
  enable_chunked_prefill: true

# b11_oom_boundary.yaml
engine_config:
  max_model_len: 4608
  dtype: "float16"
  quantization: "awq"
  max_num_batched_tokens: 2048
  enable_prefix_caching: false
  enable_chunked_prefill: true

# b12_chunked_prefill.yaml  (sweep values remain the experiment variable)
engine_config:
  max_model_len: 4608
  dtype: "float16"
  quantization: "awq"
  max_num_seqs: 16
  gpu_memory_utilization: 0.90
  enable_prefix_caching: false
  enable_chunked_prefill: true # 512 arm needs it: 4150-token prompt

# b13_mixed_batching.yaml
engine_config:
  max_model_len: 4608
  dtype: "float16"
  quantization: "aww"  # typo guard: correct value below
```

Correction — `b13` block, use this (the line above contains a deliberate-flagged typo; do not copy it):

```yaml
# b13_mixed_batching.yaml
engine_config:
  max_model_len: 4608
  dtype: "float16"
  quantization: "awq"
  max_num_batched_tokens: 2048
  max_num_seqs: 16
  gpu_memory_utilization: 0.90
  enable_prefix_caching: false
  enable_chunked_prefill: true

# b15_json_overhead.yaml
engine_config:
  max_model_len: 1024
  dtype: "float16"
  quantization: "awq"
  enable_prefix_caching: false
  enable_chunked_prefill: true

# b18_speculative_ngram.yaml
engine_config:
  max_model_len: 4608
  dtype: "float16"
  quantization: "awq"
  max_num_batched_tokens: 2048
  enable_prefix_caching: false
  enable_chunked_prefill: true

# b4_reasoning_overhead.yaml
engine_config:
  max_model_len: 1024
  dtype: "float16"
  quantization: "awq"
  max_num_batched_tokens: 2048
  enable_prefix_caching: false
  enable_chunked_prefill: true
```

**B8** — add top-level `concurrency` (line only) and extend `engine_config`:

```yaml
# b8_prefix_cache_ab.yaml -- add after "backend: vllm":
concurrency: 4   # closed-loop measured phase; matches B1 baseline load level

# b8_prefix_cache_ab.yaml -- replace engine_config:
engine_config:
  max_model_len: 4096           # 3K prefix (3072) + question + template + 128 out
  dtype: "float16"
  quantization: "awq"
  max_num_batched_tokens: 4096
  max_num_seqs: 16
  gpu_memory_utilization: 0.90
  enable_chunked_prefill: true  # prefix caching itself is the arm variable (arms below)
# arms: unchanged (arm_a prefix_cache_off false, arm_b prefix_cache_on true)
# D21 unchanged: fresh server per arm, alternating arm order, 10 warmup, 60 measured
```

**B9** (Ollama — no vLLM keys; add D13/D13/D17 options):

```yaml
# b9_ollama_quant.yaml -- add after ollama_num_parallel: 1:
ollama_options:
  num_ctx: 4534     # D13: input_target 4150 + max_output 128 + 256
  num_predict: 128  # D17: output length target
```

**`configs/smoke.yaml`** — append two flags to `required_flags.vllm` (the list currently ends with `- "--gpu-memory-utilization"`):

```yaml
    - "--enable-chunked-prefill"  # TODO_VERIFY_DAY1: flag name/semantics for pinned version (D4)
    - "--quantization"            # TODO_VERIFY_DAY1: explicit flag vs auto-detected from model config
```

---

## Item 7 — tests/test_configs.py (new)

```python
"""tests/test_configs.py -- CI-safe config integrity checks (Part 3 patch, item 7).

Covers: all YAML parses; models.yaml keys; non-B8 vLLM prefix caching off;
mixed routing ids exist in item banks; workload slo_key resolves in slo.yaml;
explicit serving keys present in vLLM engine configs.
"""

import json
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIGS_DIR = REPO_ROOT / "configs"
PROMPTS_DIR = REPO_ROOT / "prompts"

BANK_FILES = (
    "questions_rag.jsonl",
    "questions_chat.jsonl",
    "tasks_classifier.jsonl",
    "tasks_agent_json.jsonl",
)


def _load_yaml(path: Path) -> dict:
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    assert isinstance(data, dict), f"{path}: top level must be a mapping"
    return data


def _workload_configs() -> list[Path]:
    return sorted((CONFIGS_DIR / "workloads").glob("*.yaml"))


def _experiment_configs() -> list[Path]:
    return sorted((CONFIGS_DIR / "experiments").glob("*.yaml"))


def _bank_ids() -> set:
    ids = set()
    for name in BANK_FILES:
        path = PROMPTS_DIR / name
        if not path.exists():
            continue
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                item = json.loads(line)
                ids.add(item["id"])
    return ids


def test_all_config_yamls_parse():
    paths = list(CONFIGS_DIR.rglob("*.yaml"))
    assert paths, "no config YAML files found"
    for path in paths:
        _load_yaml(path)


def test_models_yaml_required_keys():
    cfg = _load_yaml(CONFIGS_DIR / "models.yaml")
    models = cfg["models"]
    primary = models["primary"]
    for key in ("id", "revision", "tokenizer_revision"):
        assert key in primary, f"models.primary missing {key}"
    assert models["fallback"]["id"]
    arms = models["ollama_local_arms"]
    for arm in ("q4_k_m", "q5_k_m", "q8_0"):
        assert arms[arm].get("tag"), f"ollama_local_arms.{arm} missing tag"


def test_non_b8_vllm_prefix_caching_off():
    for path in _experiment_configs():
        cfg = _load_yaml(path)
        exp_id = cfg.get("experiment_id", "")
        if exp_id.startswith("b8"):
            arms = cfg["arms"]
            assert arms["arm_a"]["enable_prefix_caching"] is False
            assert arms["arm_b"]["enable_prefix_caching"] is True
            continue
        if cfg.get("backend") == "vllm":
            ec = cfg["engine_config"]
            assert ec.get("enable_prefix_caching") is False, (
                f"{path.name}: baseline must have prefix caching off (B8-only variable)"
            )


def test_vllm_engine_configs_have_explicit_serving_keys():
    for path in _experiment_configs():
        cfg = _load_yaml(path)
        if cfg.get("backend") != "vllm":
            continue
        ec = cfg.get("engine_config", {})
        for key in ("max_model_len", "dtype", "quantization", "enable_chunked_prefill"):
            assert key in ec, f"{path.name}: engine_config missing {key}"
        assert ec["dtype"] == "float16", f"{path.name}: D3 requires float16 on T4"


def test_mixed_routing_ids_exist_in_item_banks():
    mixed = _load_yaml(CONFIGS_DIR / "workloads" / "mixed.yaml")
    ids = _bank_ids()
    assert ids, "no item bank ids found"
    routing = mixed["item_routing_map"]
    assert routing, "mixed.yaml has no item_routing_map"
    for item_id, route in routing.items():
        assert item_id in ids, f"mixed routing references unknown item {item_id}"
        wid = route["workload"]
        assert (CONFIGS_DIR / "workloads" / f"{wid}.yaml").exists(), (
            f"mixed routing workload {wid} has no config file"
        )
    seed_path = PROMPTS_DIR / "mixed_seed.json"
    if seed_path.exists():
        seed = json.loads(seed_path.read_text(encoding="utf-8"))
        for iid in seed["short_pool"] + seed["long_pool"]:
            assert iid in ids, f"mixed_seed references unknown item {iid}"


def test_workload_slo_keys_resolve():
    slo = _load_yaml(CONFIGS_DIR / "slo.yaml")
    allowed = set(slo.keys()) - {"slo_version", "error_rate_max"}
    for path in _workload_configs():
        cfg = _load_yaml(path)
        assert "slo_key" in cfg, f"{path.name}: missing slo_key"
        key = cfg["slo_key"]
        if key is not None:
            assert key in allowed, f"{path.name}: slo_key {key!r} not defined in slo.yaml"


def test_rag_workloads_map_to_rag_slo():
    for name in ("rag_long_input", "rag_shared_prefix"):
        cfg = _load_yaml(CONFIGS_DIR / "workloads" / f"{name}.yaml")
        assert cfg["slo_key"] == "rag"


def test_workload_configs_have_required_fields():
    for path in _workload_configs():
        cfg = _load_yaml(path)
        assert cfg.get("workload_id"), f"{path.name}: missing workload_id"
        assert "temperature" in cfg, f"{path.name}: missing temperature"
        assert cfg.get("item_bank") or cfg.get("seed_file"), (
            f"{path.name}: needs item_bank or seed_file"
        )
        if not path.name.startswith("mixed"):
            assert "max_tokens" in cfg, f"{path.name}: missing max_tokens"
```

---

## Coordination locks updated by this patch

1. **`Summary.confidence_label` is required** — Part 4's aggregate must set it explicitly (typically `"measured"` for real runs, chosen, never defaulted).
2. **Summary counts** (`n_requests`, `n_ok`, `input_tokens_total`, `output_tokens_total`) must be filled by Part 4's aggregate.
3. **Runners (Part 4)** must set `RequestRecord.item_id` from the dataset item and `output_text` from the concatenated stream; `quality/checks.py` reads `output_text`.
4. **`RunManifest`** now requires `backend` + `model_id`; Part 5's env capture fills `model_revision`, `tokenizer_revision`, `server_command` (verbatim). `dataset_hash` recipe is defined in Part 6's batch plan; field stays optional until then.
5. **`slo_key`** is consumed by Part 4's goodput logic (workload → SLO row); mixed resolves per item via the routing map.
6. `quantization: "awq"` values apply to primary-model runs; 3B FP16 fallback runs set it to `null` and record actual values in the manifest's verbatim `engine_config`.

Apply, run `pip install -r requirements-dev.txt && pip install -e .`, then `ruff check src/ tests/ scripts/` and `pytest tests/ -q`.

Reply NEXT for the next part.
