"""CI-safe smoke configuration and launch-default checks (D26/D21)."""

from pathlib import Path
import subprocess
import sys

import yaml

from serveverdict.cli import _static_smoke_config_errors

ROOT = Path(__file__).resolve().parents[1]


def _load(relative):
    return yaml.safe_load((ROOT / relative).read_text(encoding="utf-8"))


def test_prefix_cache_base_default_and_b8_arms_are_explicit():
    smoke = _load("configs/smoke.yaml")
    base = _load(smoke["prefix_caching"]["base_config"])
    b8 = _load("configs/experiments/b8_prefix_cache_ab.yaml")
    assert smoke["prefix_caching"]["base_enabled"] is False
    assert base["prefix_caching"] is False
    assert "--enable-prefix-caching" not in base["command"]
    assert b8["arms"]["arm_a"]["enable_prefix_caching"] is False
    assert b8["arms"]["arm_b"]["enable_prefix_caching"] is True
    assert smoke["prefix_caching"]["ab_flag"] == "--enable-prefix-caching"
    assert smoke["prefix_caching"]["actual_server_behavior"] == "TODO_VERIFY_DAY1"
    assert smoke["prefix_caching"]["ab_flag"] in smoke["required_flags"]["vllm"]


def test_base_launch_is_localhost_and_helper_contains_the_same_flags():
    base = _load("configs/engines/vllm_base.yaml")
    command = base["command"]
    assert command[command.index("--host") + 1] == "127.0.0.1"
    helper = (ROOT / "scripts" / "serve_vllm.sh").read_text(encoding="utf-8")
    for flag in ("--dtype", "--quantization", "--enable-chunked-prefill",
                 "--max-num-batched-tokens", "--max-model-len",
                 "--gpu-memory-utilization", "--host", "--port"):
        assert flag in command
        assert flag in helper


def test_non_b8_vllm_experiments_keep_prefix_cache_off():
    for path in (ROOT / "configs" / "experiments").glob("*.yaml"):
        cfg = yaml.safe_load(path.read_text(encoding="utf-8"))
        if cfg.get("backend") == "vllm" and not cfg.get("experiment_id", "").startswith("b8"):
            assert cfg["engine_config"]["enable_prefix_caching"] is False, path


def test_static_smoke_config_passes_without_engine_observation():
    smoke = _load("configs/smoke.yaml")
    assert _static_smoke_config_errors(ROOT, smoke, "vllm") == []


def test_smoke_helper_help_mode_is_ci_safe():
    result = subprocess.run(
        [sys.executable, "scripts/smoke_server.py", "--backend", "vllm", "--help-output"],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )
    assert result.returncode == 0
    assert "serve_vllm.sh" in result.stdout
