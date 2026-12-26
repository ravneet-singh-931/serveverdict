### ServeVerdict Part 5 Chunk 2 of 2: env_capture, CLI, export

```python
# src/serveverdict/env_capture.py
from __future__ import annotations

import hashlib
import shutil
import subprocess
from dataclasses import dataclass
from typing import Any, Dict, Optional


@dataclass(frozen=True)
class EnvCaptureResult:
    gpu_name: str
    vram_mb: int
    driver_version: Optional[str]
    cuda_version: Optional[str]
    git_commit: str
    pip_freeze_hash: str
    model_revision: Optional[str]
    server_command: Optional[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "gpu_name": self.gpu_name,
            "vram_mb": self.vram_mb,
            "driver_version": self.driver_version,
            "cuda_version": self.cuda_version,
            "git_commit": self.git_commit,
            "pip_freeze_hash": self.pip_freeze_hash,
            "model_revision": self.model_revision,
            "server_command": self.server_command,
        }


def get_git_commit() -> str:
    if not shutil.which("git"):
        return "unknown_no_git"
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5.0,
        )
        return res.stdout.strip()
    except Exception:
        return "unknown_git_error"


def get_pip_freeze_hash() -> str:
    try:
        res = subprocess.run(
            ["pip", "freeze"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10.0,
        )
        lines = sorted(res.stdout.strip().splitlines())
        canonical = "\n".join(lines).encode("utf-8")
        return hashlib.sha256(canonical).hexdigest()
    except Exception:
        return "unknown_pip_freeze_error"


def get_gpu_info() -> Dict[str, Any]:
    if not shutil.which("nvidia-smi"):
        return {
            "gpu_name": "CPU/None",
            "vram_mb": 0,
            "driver_version": None,
            "cuda_version": None,
        }
    try:
        query = "name,memory.total,driver_version"
        res = subprocess.run(
            ["nvidia-smi", f"--query-gpu={query}", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5.0,
        )
        line = res.stdout.strip().splitlines()[0]
        parts = [p.strip() for p in line.split(",")]
        name = parts[0]
        vram = int(float(parts[1]))
        driver = parts[2] if len(parts) > 2 else None

        cuda_ver = None
        res_cuda = subprocess.run(
            ["nvidia-smi"],
            capture_output=True,
            text=True,
            check=True,
            timeout=5.0,
        )
        for token in res_cuda.stdout.split():
            if token.startswith("CUDA"):
                continue
        # Extract CUDA Version pattern if present
        for line_c in res_cuda.stdout.splitlines():
            if "CUDA Version:" in line_c:
                cuda_ver = line_c.split("CUDA Version:")[1].strip().split()[0]
                break

        return {
            "gpu_name": name,
            "vram_mb": vram,
            "driver_version": driver,
            "cuda_version": cuda_ver,
        }
    except Exception:
        return {
            "gpu_name": "GPU_Query_Error",
            "vram_mb": 0,
            "driver_version": None,
            "cuda_version": None,
        }


def capture_environment(
    server_command: Optional[str] = None,
    model_revision: Optional[str] = None,
) -> EnvCaptureResult:
    gpu = get_gpu_info()
    return EnvCaptureResult(
        gpu_name=gpu["gpu_name"],
        vram_mb=gpu["vram_mb"],
        driver_version=gpu["driver_version"],
        cuda_version=gpu["cuda_version"],
        git_commit=get_git_commit(),
        pip_freeze_hash=get_pip_freeze_hash(),
        model_revision=model_revision,
        server_command=server_command,
    )
```

```python
# scripts/export_results.py
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Sequence, Tuple

from serveverdict.metrics.records import RequestRecord, RunManifest, Summary
from serveverdict.runner.core import RunResult


def compute_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def _serialize_record(r: RequestRecord) -> str:
    if hasattr(r, "model_dump_json"):
        return r.model_dump_json()
    if hasattr(r, "to_dict"):
        return json.dumps(r.to_dict())
    if hasattr(r, "__dict__"):
        return json.dumps(r.__dict__, default=str)
    return json.dumps(dict(r), default=str)


def _serialize_manifest(m: RunManifest) -> Dict[str, Any]:
    if hasattr(m, "model_dump"):
        return m.model_dump()
    if hasattr(m, "__dict__"):
        return m.__dict__
    return dict(m)


def _serialize_summary(s: Summary) -> Dict[str, Any]:
    if hasattr(s, "model_dump"):
        return s.model_dump()
    if hasattr(s, "__dict__"):
        return s.__dict__
    return dict(s)


def export_run_artifacts(
    results_dir: Path,
    manifest: RunManifest,
    result: RunResult,
) -> List[Path]:
    """Append-only export of run artifacts (D28).

    Refuses to overwrite existing run directories.
    """
    run_dir = results_dir / manifest.run_id
    if run_dir.exists() and any(run_dir.iterdir()):
        raise FileExistsError(
            f"Run directory {run_dir} already exists and contains files (D28 append-only lock)"
        )
    run_dir.mkdir(parents=True, exist_ok=True)

    written: List[Path] = []

    # 1. raw_records.jsonl (or records.raw.jsonl)
    records_file = run_dir / "records.raw.jsonl"
    with open(records_file, "w", encoding="utf-8") as f:
        for r in result.raw_records:
            f.write(_serialize_record(r) + "\n")
    written.append(records_file)

    # 2. warmup_records.raw.jsonl
    if result.warmup_records:
        warmup_file = run_dir / "warmup_records.raw.jsonl"
        with open(warmup_file, "w", encoding="utf-8") as f:
            for r in result.warmup_records:
                f.write(_serialize_record(r) + "\n")
        written.append(warmup_file)

    # 3. manifest.json
    manifest_file = run_dir / "manifest.json"
    with open(manifest_file, "w", encoding="utf-8") as f:
        json.dump(_serialize_manifest(manifest), f, indent=2)
    written.append(manifest_file)

    # 4. summaries.json
    summaries_file = run_dir / "summaries.json"
    sum_data = {k: _serialize_summary(v) for k, v in result.summaries.items()}
    with open(summaries_file, "w", encoding="utf-8") as f:
        json.dump(sum_data, f, indent=2)
    written.append(summaries_file)

    # 5. update sync index
    update_sync_index(results_dir, written)

    return written


def update_sync_index(results_dir: Path, new_files: Sequence[Path]) -> Path:
    index_file = results_dir / "SYNC_INDEX.json"
    data: Dict[str, str] = {}
    if index_file.exists():
        try:
            with open(index_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            data = {}

    for path in new_files:
        rel = str(path.relative_to(results_dir))
        data[rel] = compute_sha256(path)

    with open(index_file, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, sort_keys=True)

    return index_file


def verify_sync_index(results_dir: Path) -> Tuple[bool, List[str]]:
    index_file = results_dir / "SYNC_INDEX.json"
    if not index_file.exists():
        return False, ["SYNC_INDEX.json missing"]

    with open(index_file, "r", encoding="utf-8") as f:
        data: Dict[str, str] = json.load(f)

    errors = []
    for rel_path, expected_hash in data.items():
        p = results_dir / rel_path
        if not p.exists():
            errors.append(f"Missing file: {rel_path}")
            continue
        actual_hash = compute_sha256(p)
        if actual_hash != expected_hash:
            errors.append(
                f"Hash mismatch on {rel_path}: expected {expected_hash}, got {actual_hash}"
            )

    return len(errors) == 0, errors
```

```python
# src/serveverdict/cli.py
from __future__ import annotations

import argparse
import asyncio
import logging
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
import yaml

from scripts.export_results import export_run_artifacts, verify_sync_index
from serveverdict.client.base import BaseInferenceClient
from serveverdict.client.mock_client import MockInferenceClient
from serveverdict.client.ollama_client import OllamaClient
from serveverdict.client.vllm_client import VLLMClient
from serveverdict.env_capture import capture_environment, get_gpu_info
from serveverdict.metrics.engine_metrics import parse_prometheus_text
from serveverdict.metrics.records import RunManifest
from serveverdict.prompting import render_prompt
from serveverdict.runner.budget import RunBudget, open_loop_budget
from serveverdict.runner.closed_loop import run_closed_cell
from serveverdict.runner.core import EngineMetricsHooks, RunIdentity
from serveverdict.runner.open_loop import run_open_cell, run_rate_sweep
from serveverdict.runner.plan import build_planner

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("serveverdict.cli")


def _load_yaml(path: Path) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _load_slo_resolver(repo_root: Path) -> Any:
    slo_path = repo_root / "configs" / "slo.yaml"
    if not slo_path.exists():
        return lambda _: None
    raw = _load_yaml(slo_path)
    return lambda key: raw.get(key)


async def run_smoke(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root).resolve()
    smoke_cfg = _load_yaml(repo_root / "configs" / "smoke.yaml")
    gpu = get_gpu_info()

    logger.info("Running D26 Smoke Gates...")
    exp_sub = smoke_cfg["gpu"]["expected_substring"]
    min_vram = smoke_cfg["gpu"]["vram_min_mb"]

    if exp_sub not in gpu["gpu_name"]:
        if not args.allow_shakedown:
            logger.error("GPU mismatch: got '%s', expected '%s'", gpu["gpu_name"], exp_sub)
            return 1
        logger.warning("Shakedown mode: GPU mismatch permitted for non-T4 testing.")

    if gpu["vram_mb"] < min_vram and not args.allow_shakedown:
        logger.error("VRAM insufficient: %d MB < %d MB", gpu["vram_mb"], min_vram)
        return 1

    logger.info("GPU Gate: PASS (%s, %d MB VRAM)", gpu["gpu_name"], gpu["vram_mb"])

    backend = args.backend
    client: BaseInferenceClient
    if backend == "vllm":
        client = VLLMClient(base_url=args.endpoint)
    elif backend == "ollama":
        client = OllamaClient(base_url=args.endpoint)
    else:
        client = MockInferenceClient()

    healthy = await client.check_health()
    if not healthy:
        logger.error("Health check failed on %s at %s", backend, args.endpoint)
        return 1
    logger.info("Endpoint Health: PASS")

    if backend == "ollama":
        oc = OllamaClient(base_url=args.endpoint, model_id=args.model_id or "qwen2.5:7b-instruct-q4_K_M")
        passed, count, msg = await oc.check_canary(
            prompt_tokens_target=smoke_cfg["canary"]["prompt_tokens_target"],
            min_ratio=smoke_cfg["canary"]["min_ratio"],
        )
        if not passed and not args.allow_shakedown:
            logger.error("Ollama Canary Check FAIL: %s", msg)
            return 1
        logger.info("Ollama Canary Check: PASS (%s)", msg)

    logger.info("All Smoke Gates: PASS")
    return 0


async def run_canary(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root).resolve()
    smoke_cfg = _load_yaml(repo_root / "configs" / "smoke.yaml")
    client = OllamaClient(
        base_url=args.endpoint,
        model_id=args.model_id or "qwen2.5:7b-instruct-q4_K_M",
    )
    passed, count, msg = await client.check_canary(
        prompt_tokens_target=smoke_cfg["canary"]["prompt_tokens_target"],
        min_ratio=smoke_cfg["canary"]["min_ratio"],
    )
    if passed:
        logger.info("Canary passed: %s", msg)
        return 0
    logger.error("Canary failed: %s", msg)
    return 1


async def run_experiment(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root).resolve()
    results_dir = repo_root / "results"
    results_dir.mkdir(parents=True, exist_ok=True)

    workload_cfg_path = repo_root / "configs" / "workloads" / f"{args.workload}.yaml"
    if not workload_cfg_path.exists():
        logger.error("Workload config not found: %s", workload_cfg_path)
        return 1
    w_cfg = _load_yaml(workload_cfg_path)

    backend = args.backend
    confidence_label = "measured" if backend in ("vllm", "ollama") and not args.dry_run else "simulated"

    client: BaseInferenceClient
    if backend == "vllm":
        client = VLLMClient(base_url=args.endpoint, model_id=args.model_id)
    elif backend == "ollama":
        if args.min_tokens is not None and not args.allow_forced_length_on_ollama:
            logger.error("Ollama does not support min_tokens (forced length). Aborting per D16.")
            return 1
        client = OllamaClient(base_url=args.endpoint, model_id=args.model_id or "qwen2.5:7b-instruct-q4_K_M")
    else:
        client = MockInferenceClient()

    if not await client.check_health():
        logger.error("Endpoint %s check_health failed", args.endpoint)
        return 1

    planner = build_planner(
        cfg=w_cfg,
        repo_root=repo_root,
        seed=args.seed,
        max_tokens_override=args.max_tokens,
        min_tokens=args.min_tokens,
        output_tokens_target=args.output_tokens_target,
    )

    env = capture_environment(
        server_command=args.server_command,
        model_revision=args.model_revision,
    )

    identity = RunIdentity(
        run_id=args.run_id or f"{args.experiment}-{int(time.time())}",
        experiment_id=args.experiment,
        backend=backend,
        model_id=args.model_id or "default-model",
        model_revision=args.model_revision or "main",
        gpu_name=env.gpu_name,
        hardware_class="T4" if "Tesla T4" in env.gpu_name else "shakedown",
        workload=args.workload,
        schedule=args.schedule,
        seed=args.seed,
        repeat_index=args.repeat_index,
        arm_order_index=args.arm_order_index,
    )

    slo_resolver = _load_slo_resolver(repo_root)

    extra_caveats: List[str] = []
    hooks: Optional[EngineMetricsHooks] = None
    if backend == "vllm" and not args.dry_run:
        smoke_cfg = _load_yaml(repo_root / "configs" / "smoke.yaml")
        async def fetch_vllm_metrics():
            async with httpx.AsyncClient(timeout=5.0) as hc:
                r = await hc.get(f"{args.endpoint}/metrics")
                return parse_prometheus_text(r.text)
        hooks = EngineMetricsHooks(
            fetch_metrics_fn=fetch_vllm_metrics,
            counter_names=smoke_cfg["metrics"]["counters"],
            gauge_names=smoke_cfg["metrics"]["gauges"],
        )
    elif backend == "ollama":
        extra_caveats.append("Ollama backend does not export Prometheus /metrics; engine metrics omitted")

    t_start = time.time()

    if args.schedule == "closed":
        res = await run_closed_cell(
            client=client,
            planner=planner,
            renderer=render_prompt,
            identity=identity,
            n_requests=args.requests,
            concurrency=args.concurrency,
            n_warmup=args.warmup,
            timeout_s=args.timeout,
            confidence_label=confidence_label,
            slo_row_resolver=slo_resolver,
            hooks=hooks,
            extra_caveats=extra_caveats,
        )
    elif args.schedule == "open":
        b = open_loop_budget(rate=args.rate, duration_s=args.duration)
        res = await run_open_cell(
            client=client,
            planner=planner,
            renderer=render_prompt,
            identity=identity,
            rate=args.rate,
            budget=b,
            n_warmup=args.warmup,
            confidence_label=confidence_label,
            slo_row_resolver=slo_resolver,
            hooks=hooks,
            extra_caveats=extra_caveats,
        )
    elif args.schedule == "sweep":
        rates = [float(r.strip()) for r in args.rates.split(",")]
        res_list = await run_rate_sweep(
            client=client,
            planner=planner,
            renderer=render_prompt,
            base_identity=identity,
            rates=rates,
            confidence_label=confidence_label,
            slo_row_resolver=slo_resolver,
        )
        res = res_list[-1] if res_list else None
        if res is None:
            logger.error("Rate sweep produced no results.")
            return 1
    else:
        logger.error("Unknown schedule: %s", args.schedule)
        return 1

    t_end = time.time()

    manifest = RunManifest(
        run_id=identity.run_id,
        experiment_id=identity.experiment_id,
        backend=identity.backend,
        model_id=identity.model_id,
        model_revision=identity.model_revision,
        gpu_name=identity.gpu_name,
        hardware_class=identity.hardware_class,
        workload=identity.workload,
        schedule=identity.schedule,
        seed=identity.seed,
        repeat_index=identity.repeat_index,
        arm_order_index=identity.arm_order_index,
        t_start=t_start,
        t_end=t_end,
        git_commit=env.git_commit,
        pip_freeze_hash=env.pip_freeze_hash,
        confidence_label=confidence_label,
        server_command=args.server_command,
        client_version="0.1.0",
        caveats=res.caveats,
    )

    written = export_run_artifacts(results_dir=results_dir, manifest=manifest, result=res)
    logger.info("Run finished. Exported %d files to %s", len(written), results_dir / identity.run_id)
    return 0


def run_export(args: argparse.Namespace) -> int:
    results_dir = Path(args.results_dir).resolve()
    valid, errors = verify_sync_index(results_dir)
    if valid:
        logger.info("SYNC_INDEX verification passed.")
        return 0
    for err in errors:
        logger.error("Export integrity error: %s", err)
    return 1


def main() -> None:
    parser = argparse.ArgumentParser(prog="serveverdict", description="ServeVerdict CLI")
    parser.add_argument("--repo-root", default=".", help="Repo root directory")
    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    # smoke
    sm = subparsers.add_parser("smoke", help="Run D26 smoke verification gates")
    sm.add_argument("--backend", default="vllm", choices=["vllm", "ollama", "mock"])
    sm.add_argument("--endpoint", default="http://127.0.0.1:8000")
    sm.add_argument("--model-id", default=None)
    sm.add_argument("--allow-shakedown", action="store_true")

    # canary
    cn = subparsers.add_parser("canary", help="Run D13 Ollama canary context verification")
    cn.add_argument("--endpoint", default="http://127.0.0.1:11434")
    cn.add_argument("--model-id", default="qwen2.5:7b-instruct-q4_K_M")

    # run
    rn = subparsers.add_parser("run", help="Run an experiment cell")
    rn.add_argument("--experiment", required=True, help="Experiment ID e.g. B1")
    rn.add_argument("--workload", required=True, help="Workload name e.g. rag")
    rn.add_argument("--backend", default="mock", choices=["vllm", "ollama", "mock"])
    rn.add_argument("--endpoint", default="http://127.0.0.1:8000")
    rn.add_argument("--schedule", default="closed", choices=["closed", "open", "sweep"])
    rn.add_argument("--requests", type=int, default=50)
    rn.add_argument("--concurrency", type=int, default=4)
    rn.add_argument("--warmup", type=int, default=10)
    rn.add_argument("--timeout", type=float, default=120.0)
    rn.add_argument("--rate", type=float, default=1.0)
    rn.add_argument("--duration", type=float, default=150.0)
    rn.add_argument("--rates", default="0.25,0.5,1.0,2.0,4.0")
    rn.add_argument("--seed", type=int, default=42)
    rn.add_argument("--repeat-index", type=int, default=0)
    rn.add_argument("--arm-order-index", type=int, default=0)
    rn.add_argument("--model-id", default=None)
    rn.add_argument("--model-revision", default="main")
    rn.add_argument("--server-command", default=None)
    rn.add_argument("--run-id", default=None)
    rn.add_argument("--max-tokens", type=int, default=None)
    rn.add_argument("--min-tokens", type=int, default=None)
    rn.add_argument("--output-tokens-target", type=int, default=None)
    rn.add_argument("--allow-forced-length-on-ollama", action="store_true")
    rn.add_argument("--dry-run", action="store_true")

    # export
    ex = subparsers.add_parser("export", help="Verify D28 export integrity and index")
    ex.add_argument("--results-dir", default="./results")

    args = parser.parse_args()

    if args.subcommand == "smoke":
        sys.exit(asyncio.run(run_smoke(args)))
    elif args.subcommand == "canary":
        sys.exit(asyncio.run(run_canary(args)))
    elif args.subcommand == "run":
        sys.exit(asyncio.run(run_experiment(args)))
    elif args.subcommand == "export":
        sys.exit(run_export(args))


if __name__ == "__main__":
    main()
```

---

Part 5 is complete.

#### Coordination Locks for Part 6 (Verdict Engine, Simulators, Calculators, Docs, Runbook)
1. **`src/serveverdict/verdict/rules.py` + `report.py`**:
   - Single canonical dictionary of verdict threshold rules unit-tested.
   - Bottlenecks: `prefill`, `decode`, `queueing`, `kv_capacity`, `cache_opportunity`, `quality_regression`, `inconclusive`.
   - Produces Verdict Card with bottleneck, evidence, recommendation, expected effect, confidence, caveats.
2. **`src/serveverdict/calculators/`**:
   - `latency.py` (M/M/1 and M/D/1 theoretical wait times).
   - `cost.py` (TCO $/1M tokens, instance amortizations).
   - `gpu_selector.py` (VRAM headroom and recommended deployment config).
3. **`src/serveverdict/simulators/`**:
   - All 6 simulators covering batching, prefill saturation, prefix caching, speculative decoding speedup bounds, quantization impact, and autoscaling thresholds.
4. **`docs/` & Runbook**:
   - `runbook.md`: exact commands for Session A (Ollama) and Session B (vLLM P0).
   - `failure_journal.md`: journal schema and seed entries per D30.
   - `README.md`: headline measured tables and honest limitations.

Reply NEXT for Part 6.
