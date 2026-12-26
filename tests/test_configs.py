import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIGS = ROOT / "configs"


def _load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_all_config_yamls_parse_and_models_keys():
    paths = list(CONFIGS.rglob("*.yaml"))
    assert paths
    for path in paths:
        assert isinstance(_load(path), dict), path
    models = _load(CONFIGS / "models.yaml")["models"]
    for key in ("id", "revision", "tokenizer_revision"):
        assert key in models["primary"]
    for arm in ("q4_k_m", "q5_k_m", "q8_0"):
        assert models["ollama_local_arms"][arm]["tag"]


def test_vllm_engine_keys_and_b13_correction():
    for path in (CONFIGS / "experiments").glob("*.yaml"):
        cfg = _load(path)
        if cfg.get("backend") != "vllm":
            continue
        engine = cfg["engine_config"]
        for key in ("max_model_len", "dtype", "quantization", "enable_chunked_prefill"):
            assert key in engine, path
        assert engine["dtype"] == "float16"
        if path.name != "b8_prefix_cache_ab.yaml":
            assert engine["enable_prefix_caching"] is False
    b13 = _load(CONFIGS / "experiments/b13_mixed_batching.yaml")
    assert b13["engine_config"]["quantization"] == "awq"
    b18 = _load(CONFIGS / "experiments/b18_speculative_ngram.yaml")
    assert b18["backend"] == "vllm"


def test_workload_slo_keys_and_mixed_references():
    slo = _load(CONFIGS / "slo.yaml")
    allowed = set(slo) - {"slo_version", "error_rate_max"}
    ids = set()
    for name in ("questions_rag.jsonl", "questions_chat.jsonl", "tasks_classifier.jsonl",
                 "tasks_agent_json.jsonl"):
        for line in (ROOT / "prompts" / name).read_text().splitlines():
            if line.strip():
                ids.add(json.loads(line)["id"])
    for path in (CONFIGS / "workloads").glob("*.yaml"):
        cfg = _load(path)
        assert "slo_key" in cfg
        if cfg["slo_key"] is not None:
            assert cfg["slo_key"] in allowed
        assert cfg.get("item_bank") or cfg.get("seed_file")
    mixed = _load(CONFIGS / "workloads/mixed.yaml")
    assert set(mixed["item_routing_map"]) <= ids
    seed = json.loads((ROOT / "prompts/mixed_seed.json").read_text())
    assert set(seed["short_pool"] + seed["long_pool"]) <= ids


def test_smoke_config_has_required_gates_and_localhost_endpoints():
    smoke = _load(CONFIGS / "smoke.yaml")
    assert smoke["gpu"]["required_name_substring"] == "Tesla T4"
    assert "--enable-chunked-prefill" in smoke["required_flags"]["vllm"]
    assert "--quantization" in smoke["required_flags"]["vllm"]
    assert smoke["required_metrics"]["vllm"]["counters"]
    assert smoke["canary"]["ollama"]["tolerance_ratio"] == 0.95
    for endpoint in smoke["endpoints"].values():
        for url in endpoint.values():
            assert "127.0.0.1" in url
