"""ServeVerdict command-line interface: smoke, canary, run, export, and verdict."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import sys
import time
from dataclasses import replace
from pathlib import Path
from typing import Any, Dict, Optional

import httpx
import yaml

from serveverdict import __version__
from serveverdict.client.base import BaseInferenceClient
from serveverdict.client.mock_client import MockInferenceClient
from serveverdict.client.ollama_client import OllamaClient
from serveverdict.client.vllm_client import VLLMClient
from serveverdict.env_capture import capture_environment, get_gpu_info
from serveverdict.export_results import export_run_artifacts, verify_sync_index
from serveverdict.metrics.engine_metrics import parse_prometheus_text
from serveverdict.metrics.records import RunManifest, Summary
from serveverdict.prompting import render_prompt
from serveverdict.runner.budget import open_loop_budget
from serveverdict.runner.closed_loop import run_closed_cell
from serveverdict.runner.core import EngineMetricsHooks, RunIdentity, RunResult
from serveverdict.runner.open_loop import run_open_cell, run_rate_sweep
from serveverdict.runner.plan import build_planner
from serveverdict.verdict.report import render_verdict_markdown, verdict_to_dict
from serveverdict.verdict.rules import evaluate_verdict

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("serveverdict.cli")

_WORKLOAD_ALIASES = {
    "rag": "rag_long_input",
    "chat": "chat_long_output",
    "agent": "agent_json",
}


def _load_yaml(path: Path) -> Dict[str, Any]:
    with Path(path).open("r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    if not isinstance(data, dict):
        raise ValueError(f"{path}: expected a mapping at top level")
    return data


def _repo_root(args: argparse.Namespace) -> Path:
    return Path(getattr(args, "repo_root", ".")).resolve()


def _load_slo(repo_root: Path) -> Dict[str, Any]:
    path = repo_root / "configs" / "slo.yaml"
    return _load_yaml(path) if path.exists() else {}


def _slo_resolver(slo: Dict[str, Any]):
    return lambda key: slo.get(key) if key is not None else None


def _static_smoke_config_errors(
    repo_root: Path, smoke_cfg: Dict[str, Any], backend: str
) -> list[str]:
    """Check local, CI-safe smoke invariants; engine observations stay TODO."""
    from urllib.parse import urlparse

    errors: list[str] = []
    for group in (smoke_cfg.get("endpoints") or {}).values():
        for url in (group or {}).values():
            if urlparse(str(url)).hostname not in {"127.0.0.1", "localhost", "::1"}:
                errors.append(f"non-localhost smoke endpoint: {url}")
    if backend != "vllm":
        return errors

    base_path = repo_root / "configs" / "engines" / "vllm_base.yaml"
    b8_path = repo_root / "configs" / "experiments" / "b8_prefix_cache_ab.yaml"
    if not base_path.exists() or not b8_path.exists():
        return errors + ["missing vLLM base or B8 prefix-cache config"]
    base = _load_yaml(base_path)
    b8 = _load_yaml(b8_path)
    prefix = smoke_cfg.get("prefix_caching") or {}
    if base.get("prefix_caching") is not False:
        errors.append("base vLLM prefix_caching must be false")
    if prefix.get("base_enabled") is not False:
        errors.append("smoke prefix_caching.base_enabled must be false")
    arms = (b8.get("arms") or {})
    if arms.get("arm_a", {}).get("enable_prefix_caching") is not False:
        errors.append("B8 arm_a must disable prefix caching")
    if arms.get("arm_b", {}).get("enable_prefix_caching") is not True:
        errors.append("B8 arm_b must enable prefix caching")
    required = (smoke_cfg.get("required_flags") or {}).get("vllm") or []
    if not required:
        errors.append("smoke required_flags.vllm must be non-empty")
    return errors


def _default_endpoint(backend: str) -> str:
    return "http://127.0.0.1:11434" if backend == "ollama" else "http://127.0.0.1:8000"


def _canonical_schedule(schedule: str) -> str:
    """Map CLI schedule names to the RequestRecord schema vocabulary."""
    return {
        "closed": "closed_loop",
        "open": "open_loop",
        "sweep": "open_loop",
    }.get(schedule, schedule)


def _model_config(repo_root: Path) -> Dict[str, Any]:
    path = repo_root / "configs" / "models.yaml"
    return _load_yaml(path).get("models", {}) if path.exists() else {}


def _default_model(repo_root: Path, backend: str) -> str:
    models = _model_config(repo_root)
    if backend == "ollama":
        arms = models.get("ollama_local_arms", {})
        return arms.get("q4_k_m", {}).get("tag", "qwen2.5:7b-instruct-q4_K_M")
    if backend == "vllm":
        return models.get("primary", {}).get("id", "Qwen/Qwen2.5-7B-Instruct-AWQ")
    return "mock-model"


def _default_revision(repo_root: Path, backend: str) -> str:
    if backend == "vllm":
        return _model_config(repo_root).get("primary", {}).get(
            "revision", "TODO_VERIFY_DAY1"
        )
    return "TODO_VERIFY_DAY1"


def _cell_model(repo_root: Path, cell: Optional[str], default: str) -> str:
    if not cell:
        return default
    arms = _model_config(repo_root).get("ollama_local_arms", {})
    return arms.get(cell, {}).get("tag", default)


def _num_ctx(args: argparse.Namespace, workload: Dict[str, Any]) -> Optional[int]:
    if getattr(args, "num_ctx", None) is not None:
        return args.num_ctx
    options = workload.get("ollama_options") or {}
    if options.get("num_ctx") is not None:
        return int(options["num_ctx"])
    input_target = workload.get("input_target_tokens")
    if input_target is not None:
        max_tokens = args.max_tokens or workload.get("max_tokens") or 128
        return int(input_target) + int(max_tokens) + 256
    return None


def _make_client(
    args: argparse.Namespace,
    repo_root: Path,
    workload: Dict[str, Any],
    backend: str,
) -> BaseInferenceClient:
    endpoint = args.endpoint or _default_endpoint(backend)
    if backend == "vllm":
        return VLLMClient(
            base_url=endpoint,
            model_id=args.model_id or _default_model(repo_root, backend),
            timeout_s=args.timeout,
        )
    if backend == "ollama":
        model = _cell_model(
            repo_root, getattr(args, "cell", None), args.model_id or _default_model(repo_root, backend)
        )
        return OllamaClient(
            base_url=endpoint,
            model_id=model,
            timeout_s=args.timeout,
            num_ctx=_num_ctx(args, workload),
        )
    return MockInferenceClient(timeout_s=args.timeout)


def _manifest(
    args: argparse.Namespace,
    identity: RunIdentity,
    env: Any,
    workload: Dict[str, Any],
    slo: Dict[str, Any],
    result: RunResult,
) -> RunManifest:
    effective_workload = dict(workload)
    max_tokens_override = getattr(args, "max_tokens", None)
    if max_tokens_override is not None:
        effective_workload["max_tokens"] = max_tokens_override
    force_length = bool(getattr(args, "force_length", False)) or (
        getattr(args, "min_tokens", None) is not None
        and max_tokens_override is not None
        and args.min_tokens == max_tokens_override
    )
    if force_length:
        effective_workload["min_tokens"] = effective_workload["max_tokens"]
    elif getattr(args, "min_tokens", None) is not None:
        effective_workload["min_tokens"] = args.min_tokens
    effective_workload["force_length"] = force_length
    output_tokens_target = getattr(args, "output_tokens_target", None)
    if output_tokens_target is not None:
        effective_workload["output_tokens_target"] = output_tokens_target
    elif force_length:
        effective_workload["output_tokens_target"] = effective_workload["max_tokens"]
    summaries = list(result.summaries.values())
    compliance = summaries[0].output_len_compliance if len(summaries) == 1 else None
    return RunManifest(
        run_id=identity.run_id,
        experiment_id=identity.experiment_id,
        git_commit=env.git_commit,
        hardware_class=identity.hardware_class,
        gpu_name=identity.gpu_name,
        vram_total_mb=env.vram_mb,
        driver=env.driver_version or "unknown",
        cuda=env.cuda_version or "unknown",
        software_versions={"serveverdict": __version__},
        pip_freeze_hash=env.pip_freeze_hash,
        backend=identity.backend,
        model_id=identity.model_id,
        model_revision=identity.model_revision,
        tokenizer_revision=getattr(args, "tokenizer_revision", None),
        server_command=args.server_command,
        engine_config={},
        workload_config=effective_workload,
        slo_version=int(slo.get("slo_version", 0)),
        slo_snapshot=slo,
        n_requests=len(result.raw_records),
        warmup=len(result.warmup_records),
        seed=identity.seed,
        repeat_index=identity.repeat_index,
        arm_order_index=identity.arm_order_index,
        output_len_compliance=compliance,
    )


def _export_result(
    results_dir: Path,
    manifest: RunManifest,
    result: RunResult,
) -> None:
    export_run_artifacts(results_dir=results_dir, manifest=manifest, result=result)
    valid, errors = verify_sync_index(results_dir)
    if not valid:
        raise RuntimeError("export verification failed: " + "; ".join(errors))


async def run_smoke(args: argparse.Namespace) -> int:
    repo_root = _repo_root(args)
    smoke_cfg = _load_yaml(repo_root / "configs" / "smoke.yaml")
    static_errors = _static_smoke_config_errors(repo_root, smoke_cfg, args.backend)
    if static_errors:
        for error in static_errors:
            logger.error("Static smoke config: %s", error)
        return 1
    logger.info("Static smoke config: PASS")
    if args.backend == "vllm":
        logger.info("Actual prefix-cache server behavior: TODO_VERIFY_DAY1")
    gpu = get_gpu_info()
    gpu_cfg = smoke_cfg.get("gpu", {})
    expected = gpu_cfg.get(
        "required_name_substring", gpu_cfg.get("expected_substring", "Tesla T4")
    )
    min_vram = int(gpu_cfg.get("vram_min_mb", 0))
    allow_shakedown = bool(getattr(args, "allow_shakedown", False))
    if expected not in gpu["gpu_name"] and not allow_shakedown:
        logger.error("GPU mismatch: got %r, expected %r", gpu["gpu_name"], expected)
        return 1
    if gpu["vram_mb"] < min_vram and not allow_shakedown:
        logger.error("VRAM insufficient: %d MB < %d MB", gpu["vram_mb"], min_vram)
        return 1

    backend = args.backend
    endpoint = args.endpoint or _default_endpoint(backend)
    if backend != "mock":
        from urllib.parse import urlparse

        if urlparse(endpoint).hostname not in {"127.0.0.1", "localhost", "::1"}:
            logger.error("Smoke endpoints must be localhost-only (D29)")
            return 1
    workload = {}
    client = _make_client(args, repo_root, workload, backend)
    if not await client.check_health():
        logger.error("Endpoint health check failed on %s", endpoint)
        return 1

    if backend == "ollama":
        canary = smoke_cfg.get("canary", {}).get("ollama", {})
        target = int(
            canary.get("sanity_target_tokens", canary.get("prompt_tokens_target", 512))
        )
        ratio = float(canary.get("tolerance_ratio", canary.get("min_ratio", 0.95)))
        passed, _count, message = await client.check_canary(  # type: ignore[attr-defined]
            prompt_tokens_target=target,
            min_ratio=ratio,
            num_ctx=_num_ctx(args, workload),
        )
        if not passed and not allow_shakedown:
            logger.error("Ollama canary failed: %s", message)
            return 1
        logger.info("Ollama canary: %s", message)
    logger.info("Smoke gates passed (shakedown=%s)", allow_shakedown)
    return 0


async def run_canary(args: argparse.Namespace) -> int:
    repo_root = _repo_root(args)
    smoke_cfg = _load_yaml(repo_root / "configs" / "smoke.yaml")
    canary = smoke_cfg.get("canary", {}).get("ollama", {})
    target = int(canary.get("sanity_target_tokens", canary.get("prompt_tokens_target", 512)))
    ratio = float(canary.get("tolerance_ratio", canary.get("min_ratio", 0.95)))
    client = OllamaClient(
        base_url=args.endpoint or _default_endpoint("ollama"),
        model_id=args.model_id or _default_model(repo_root, "ollama"),
        num_ctx=getattr(args, "num_ctx", None),
    )
    passed, _count, message = await client.check_canary(
        prompt_tokens_target=target, min_ratio=ratio, num_ctx=getattr(args, "num_ctx", None)
    )
    if passed:
        logger.info("Canary passed: %s", message)
        return 0
    logger.error("Canary failed: %s", message)
    return 1


async def run_experiment(args: argparse.Namespace) -> int:
    repo_root = _repo_root(args)
    workload_name = _WORKLOAD_ALIASES.get(args.workload, args.workload)
    workload_path = repo_root / "configs" / "workloads" / f"{workload_name}.yaml"
    if not workload_path.exists():
        logger.error("Workload config not found: %s", workload_path)
        return 1
    workload = _load_yaml(workload_path)
    if getattr(args, "prefix_file", None):
        workload = dict(workload)
        workload["prefix_file"] = args.prefix_file
        workload["input_target_tokens"] = None
    slo = _load_slo(repo_root)

    backend = "mock" if args.dry_run else args.backend
    if backend == "ollama" and args.min_tokens is not None and not args.allow_forced_length_on_ollama:
        logger.error("Ollama does not support min_tokens; forced length is vLLM-only (D16)")
        return 1
    client = _make_client(args, repo_root, workload, backend)
    if not await client.check_health():
        logger.error("Endpoint %s check_health failed", args.endpoint)
        return 1

    force_length = bool(getattr(args, "force_length", False)) or (
        args.min_tokens is not None and args.max_tokens is not None
        and args.min_tokens == args.max_tokens
    )
    planner = build_planner(
        workload,
        repo_root,
        args.seed,
        max_tokens_override=args.max_tokens,
        force_length=force_length,
        output_tokens_target=args.output_tokens_target,
        min_tokens_override=args.min_tokens,
        prefix_file_override=getattr(args, "prefix_file", None),
    )
    env = capture_environment(
        server_command=args.server_command, model_revision=args.model_revision
    )
    is_t4 = "Tesla T4" in env.gpu_name
    if not is_t4 and backend in {"vllm", "ollama"} and not args.allow_shakedown:
        logger.error("Non-T4 hardware requires --allow-shakedown")
        return 1
    hardware_class = "t4_16gb" if is_t4 else "shakedown"
    if backend == "mock":
        confidence_label = "simulated"
    elif not is_t4:
        confidence_label = "shakedown"
    else:
        confidence_label = "measured"

    model_id = args.model_id or _default_model(repo_root, backend)
    if backend == "ollama":
        model_id = _cell_model(repo_root, getattr(args, "cell", None), model_id)
    identity = RunIdentity(
        run_id=args.run_id or f"{args.experiment}-{int(time.time())}",
        experiment_id=args.experiment,
        backend=backend,
        model_id=model_id,
        model_revision=args.model_revision or _default_revision(repo_root, backend),
        gpu_name=env.gpu_name,
        hardware_class=hardware_class,
        workload=workload_name,
        schedule=_canonical_schedule(args.schedule),
        seed=args.seed,
        repeat_index=(
            args.repeat if getattr(args, "repeat", None) is not None else args.repeat_index
        ),
        arm_order_index=args.arm_order_index,
    )

    extra_caveats: list[str] = []
    if backend == "ollama":
        extra_caveats.append(
            "Ollama backend does not export Prometheus /metrics; engine metrics omitted"
        )
    if backend == "ollama" and args.allow_forced_length_on_ollama and args.min_tokens is not None:
        extra_caveats.append("Ollama forced-length override requested; min_tokens is unsupported")
    if not is_t4:
        extra_caveats.append("non-T4 shakedown run; excluded from headline results")

    hooks: Optional[EngineMetricsHooks] = None
    if backend == "vllm":
        smoke_cfg = _load_yaml(repo_root / "configs" / "smoke.yaml")
        required = smoke_cfg.get("required_metrics", smoke_cfg.get("metrics", {}))

        async def fetch_vllm_metrics() -> Dict[str, float]:
            async with httpx.AsyncClient(timeout=5.0) as hc:
                response = await hc.get(f"{args.endpoint or _default_endpoint('vllm')}/metrics")
                response.raise_for_status()
                return parse_prometheus_text(response.text)

        hooks = EngineMetricsHooks(
            fetch_metrics_fn=fetch_vllm_metrics,
            counter_names=required.get("counters", []),
            gauge_names=required.get("gauges", []),
        )

    results_dir = repo_root / "results"
    results_dir.mkdir(parents=True, exist_ok=True)
    common = dict(
        client=client,
        planner=planner,
        renderer=render_prompt,
        confidence_label=confidence_label,
        slo_row_resolver=_slo_resolver(slo),
        error_rate_max=slo.get("error_rate_max"),
        extra_caveats=extra_caveats,
    )

    if args.schedule == "closed":
        result = await run_closed_cell(
            **common,
            identity=identity,
            n_requests=args.requests,
            concurrency=args.concurrency,
            n_warmup=args.warmup,
            timeout_s=args.timeout,
            hooks=hooks,
        )
        _export_result(results_dir, _manifest(args, identity, env, workload, slo, result), result)
    elif args.schedule == "open":
        result = await run_open_cell(
            **common,
            identity=identity,
            rate=args.rate,
            budget=open_loop_budget(rate=args.rate, duration_s=args.duration),
            n_warmup=args.warmup,
            hooks=hooks,
        )
        _export_result(results_dir, _manifest(args, identity, env, workload, slo, result), result)
    elif args.schedule == "sweep":
        rates = [float(r.strip()) for r in args.rates.split(",") if r.strip()]

        def export_cell(result: RunResult) -> None:
            cell_identity = replace(identity, run_id=result.run_id)
            _export_result(
                results_dir,
                _manifest(args, cell_identity, env, workload, slo, result),
                result,
            )

        results = await run_rate_sweep(
            client=client,
            planner=planner,
            renderer=render_prompt,
            base_identity=identity,
            rates=rates,
            confidence_label=confidence_label,
            make_budget=lambda rate: open_loop_budget(rate=rate, duration_s=args.duration),
            n_warmup=args.warmup,
            slo_row_resolver=_slo_resolver(slo),
            error_rate_max=slo.get("error_rate_max"),
            hooks_factory=(lambda _rate: hooks) if hooks is not None else None,
            extra_caveats=extra_caveats,
            on_result=export_cell,
        )
        if not results:
            logger.error("Rate sweep produced no results")
            return 1
    else:
        logger.error("Unknown schedule: %s", args.schedule)
        return 1
    return 0


def run_export(args: argparse.Namespace) -> int:
    try:
        valid, errors = verify_sync_index(Path(args.results_dir).resolve())
    except Exception as exc:  # corrupt JSON must produce a nonzero CLI result
        logger.error("Export integrity error: %s", exc)
        return 1
    if valid:
        logger.info("SYNC_INDEX verification passed")
        return 0
    for error in errors:
        logger.error("Export integrity error: %s", error)
    return 1


def _is_summary_dict(value: Any) -> bool:
    return isinstance(value, dict) and {
        "run_id",
        "experiment_id",
        "confidence_label",
    } <= value.keys()

def _resolve_cli_path(path: str, repo_root: str) -> Path:
    candidate = Path(path)
    if candidate.is_absolute() or repo_root in ("", "."):
        return candidate
    return Path(repo_root) / candidate

def _load_summary(path: Path, selector: Optional[str], label: str) -> Summary:
    """Load a Summary from direct JSON or a workload-keyed summary mapping."""
    data = json.loads(path.read_text(encoding="utf-8"))
    if _is_summary_dict(data):
        if selector is not None:
            raise ValueError(
                f"{label} selector {selector!r} was supplied, "
                f"but {path} contains one direct summary"
            )
        return Summary.model_validate(data)

    if isinstance(data, dict):
        candidates = {
            key: value for key, value in data.items() if _is_summary_dict(value)
        }
        if selector is not None:
            if selector not in candidates:
                available = ", ".join(sorted(candidates)) or "(none)"
                raise ValueError(
                    f"{label} key {selector!r} not found in {path}; "
                    f"available keys: {available}"
                )
            return Summary.model_validate(candidates[selector])
        if len(candidates) == 1:
            return Summary.model_validate(next(iter(candidates.values())))
        if len(candidates) > 1:
            available = ", ".join(sorted(candidates))
            raise ValueError(
                f"{label} file {path} contains multiple summaries; "
                f"pass --{label}-key with one of: {available}"
            )

    raise ValueError(f"{label} file {path} does not contain a Summary object")

def run_verdict(args: argparse.Namespace) -> int:
    try:
        summary = _load_summary(
            _resolve_cli_path(args.summary, args.repo_root),
            args.summary_key,
            "summary",
        )
        baseline = None
        if args.baseline is not None:
            baseline = _load_summary(
                _resolve_cli_path(args.baseline, args.repo_root),
                args.baseline_key,
                "baseline",
            )
    except Exception as exc:
        logger.error("Verdict input error: %s", exc)
        return 1

    result = evaluate_verdict(summary, baseline=baseline)
    if args.format == "json":
        print(json.dumps(verdict_to_dict(result), indent=2))
    else:
        title = args.title or (
            f"{summary.run_id} vs {baseline.run_id}" if baseline else summary.run_id
        )
        print(render_verdict_markdown(result, title=title), end="")
    return 0


def _add_repo_root(
    parser: argparse.ArgumentParser, *, subcommand: bool = False
) -> None:
    # SUPPRESS prevents a subparser default from overwriting a global value.
    parser.add_argument(
        "--repo-root",
        default=argparse.SUPPRESS if subcommand else ".",
        help="Repository root",
    )


def _add_model_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--model-id", "--model", dest="model_id", default=None)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="serveverdict", description="ServeVerdict CLI")
    _add_repo_root(parser)
    subparsers = parser.add_subparsers(dest="subcommand", required=True)

    smoke = subparsers.add_parser("smoke", help="Run D26 smoke verification gates")
    _add_repo_root(smoke, subcommand=True)
    smoke.add_argument("--backend", default="vllm", choices=["vllm", "ollama", "mock"])
    smoke.add_argument("--endpoint", default=None)
    _add_model_args(smoke)
    smoke.add_argument("--num-ctx", type=int, default=None)
    smoke.add_argument("--allow-shakedown", action="store_true")
    smoke.set_defaults(func=run_smoke, timeout=120.0)

    canary = subparsers.add_parser("canary", help="Run D13 Ollama context canary")
    _add_repo_root(canary, subcommand=True)
    canary.add_argument("--backend", default="ollama", choices=["ollama"])
    canary.add_argument("--endpoint", default=None)
    _add_model_args(canary)
    canary.add_argument("--num-ctx", type=int, default=None)
    canary.set_defaults(func=run_canary)

    run = subparsers.add_parser("run", help="Run an experiment cell")
    _add_repo_root(run, subcommand=True)
    run.add_argument("--experiment", required=True)
    run.add_argument("--workload", required=True)
    run.add_argument("--backend", default="mock", choices=["vllm", "ollama", "mock"])
    run.add_argument("--endpoint", default=None)
    run.add_argument("--schedule", default="closed", choices=["closed", "open", "sweep"])
    run.add_argument("--requests", type=int, default=50)
    run.add_argument("--concurrency", type=int, default=4)
    run.add_argument("--warmup", type=int, default=10)
    run.add_argument("--timeout", type=float, default=120.0)
    run.add_argument("--rate", type=float, default=1.0)
    run.add_argument("--duration", type=float, default=150.0)
    run.add_argument("--rates", default="0.25,0.5,1.0,2.0,4.0")
    run.add_argument("--seed", type=int, default=42)
    run.add_argument("--repeat-index", type=int, default=0)
    run.add_argument("--repeat", type=int, default=None)
    run.add_argument("--arm-order-index", type=int, default=0)
    _add_model_args(run)
    run.add_argument("--model-revision", default=None)
    run.add_argument("--tokenizer-revision", default=None)
    run.add_argument("--server-command", default=None)
    run.add_argument("--run-id", default=None)
    run.add_argument("--max-tokens", type=int, default=None)
    run.add_argument("--prefix-file", default=None,
                     help="Override workload prefix file (B2 prefix sweep)")
    run.add_argument("--min-tokens", type=int, default=None)
    run.add_argument("--output-tokens-target", type=int, default=None)
    run.add_argument("--force-length", action="store_true")
    run.add_argument("--num-ctx", type=int, default=None)
    run.add_argument("--cell", default=None)
    run.add_argument("--allow-forced-length-on-ollama", action="store_true")
    run.add_argument("--allow-shakedown", action="store_true")
    run.add_argument("--dry-run", action="store_true")
    run.set_defaults(func=run_experiment)

    export = subparsers.add_parser("export", help="Verify D28 export integrity and index")
    _add_repo_root(export, subcommand=True)
    export.add_argument("--results-dir", default="./results")
    export.set_defaults(func=run_export)

    verdict = subparsers.add_parser(
        "verdict", help="Generate a verdict card from measured summary JSON"
    )
    _add_repo_root(verdict, subcommand=True)
    verdict.add_argument("--summary", required=True, help="Measured summary JSON path")
    verdict.add_argument(
        "--baseline", default=None, help="Optional baseline summary JSON path"
    )
    verdict.add_argument(
        "--summary-key",
        default=None,
        help="Workload key when the summary file contains multiple summaries",
    )
    verdict.add_argument(
        "--baseline-key",
        default=None,
        help="Workload key when the baseline file contains multiple summaries",
    )
    verdict.add_argument("--title", default=None, help="Verdict card title")
    verdict.add_argument(
        "--format", default="markdown", choices=["markdown", "json"]
    )
    verdict.set_defaults(func=run_verdict)
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    if args.subcommand in {"smoke", "canary", "run"}:
        return asyncio.run(args.func(args))
    return int(args.func(args))


if __name__ == "__main__":
    sys.exit(main())
