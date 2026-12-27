import json
from pathlib import Path

from serveverdict.runner.plan import load_bank, load_yaml

ROOT = Path(__file__).resolve().parents[1]


def test_item_banks_have_unique_ids_and_all_quality_types():
    ids = set()
    quality_types = set()
    for name in ("questions_rag.jsonl", "questions_chat.jsonl", "tasks_classifier.jsonl",
                 "tasks_agent_json.jsonl"):
        bank = load_bank(ROOT / "prompts" / name)
        assert len(bank) >= 3
        assert not ids.intersection(bank)
        ids.update(bank)
        quality_types.update(item["quality_type"] for item in bank.values())
    assert quality_types == {"exact_match", "json_schema", "required_terms", "regex_fields"}
    assert len(ids) == 16


def test_mixed_seed_has_locked_ratio_and_known_ids():
    data = json.loads((ROOT / "prompts/mixed_seed.json").read_text())
    assert data["ratio_short"] == 0.7
    assert data["seed"] == 4242
    ids = set()
    for name in ("questions_rag.jsonl", "questions_chat.jsonl", "tasks_classifier.jsonl",
                 "tasks_agent_json.jsonl"):
        ids.update(load_bank(ROOT / "prompts" / name))
    assert set(data["short_pool"] + data["long_pool"]) <= ids


def test_part1_workload_paths_load():
    for name in ("rag_long_input", "chat_long_output", "agent_json", "classifier",
                 "rag_shared_prefix", "mixed"):
        cfg = load_yaml(ROOT / "configs/workloads" / f"{name}.yaml")
        assert cfg["workload_id"] == name
        assert cfg["temperature"] == 0.0


def test_b4_chat_workloads_differ_only_by_template():
    direct = load_yaml(ROOT / "configs/workloads/b4_chat_direct.yaml")
    reasoning = load_yaml(ROOT / "configs/workloads/b4_chat_reasoning.yaml")
    assert direct["workload_id"] == "b4_chat_direct"
    assert reasoning["workload_id"] == "b4_chat_reasoning"
    assert direct["template_id"] == "direct"
    assert reasoning["template_id"] == "reasoning"
    for key in ("slo_key", "item_bank", "prefix_file", "input_target_tokens",
                "max_tokens", "min_tokens", "temperature", "quality_required"):
        assert direct[key] == reasoning[key]
