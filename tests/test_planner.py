import json
from pathlib import Path

import pytest
import yaml

from serveverdict.runner.plan import (
    MixedPlanner,
    SingleWorkloadPlanner,
    build_planner,
)


def _write_bank(path: Path, ids):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(
            json.dumps(
                {
                    "id": item_id,
                    "input": f"input-{item_id}",
                    "expected": "ok",
                    "quality_type": "exact_match",
                    "quality_params": {"normalize": "none"},
                }
            )
            for item_id in ids
        )
        + "\n",
        encoding="utf-8",
    )


def _single_cfg():
    return {
        "workload_id": "classifier",
        "slo_key": "classifier",
        "item_bank": "prompts/bank.jsonl",
        "prefix_file": "prompts/prefix.txt",
        "template_id": "raw",
        "max_tokens": 16,
        "min_tokens": None,
    }


def test_single_planner_seed_cycle_and_forced_length(tmp_path):
    _write_bank(tmp_path / "prompts/bank.jsonl", ["a", "b"])
    (tmp_path / "prompts/prefix.txt").write_text("PREFIX\n", encoding="utf-8")
    planner = SingleWorkloadPlanner(
        _single_cfg(), tmp_path, seed=4, max_tokens_override=32, force_length=True
    )
    first, cycled = planner.prepare(0), planner.prepare(2)
    assert first.request_index == 0
    assert cycled.request_index == 2
    assert first.item_id == cycled.item_id
    assert first.prefix_text == cycled.prefix_text == "PREFIX\n"
    assert first.min_tokens == cycled.min_tokens == 32
    assert first.output_tokens_target == cycled.output_tokens_target == 32
    assert planner.prepare(0).min_tokens == 32
    assert planner.prepare(0).output_tokens_target == 32
    assert {planner.prepare(i).item_id for i in range(4)} == {"a", "b"}


def test_single_planner_min_tokens_override(tmp_path):
    _write_bank(tmp_path / "prompts/bank.jsonl", ["a"])
    (tmp_path / "prompts/prefix.txt").write_text("P", encoding="utf-8")
    planner = SingleWorkloadPlanner(
        _single_cfg(), tmp_path, seed=4, min_tokens_override=7
    )
    assert planner.prepare(0).min_tokens == 7


def _mixed_repo(tmp_path: Path):
    _write_bank(tmp_path / "prompts/short.jsonl", ["s1", "s2"])
    _write_bank(tmp_path / "prompts/long.jsonl", ["l1"])
    (tmp_path / "prompts/prefix.txt").write_text("LONG PREFIX", encoding="utf-8")
    (tmp_path / "prompts/mixed.json").write_text(
        json.dumps({"version": 0, "seed": 1, "ratio_short": 0.5,
                    "short_pool": ["s1", "s2"], "long_pool": ["l1"]}),
        encoding="utf-8",
    )
    workloads = tmp_path / "configs/workloads"
    workloads.mkdir(parents=True)
    short_cfg = {
        "workload_id": "short", "slo_key": "classifier", "item_bank": "prompts/short.jsonl",
        "prefix_file": None, "template_id": "raw", "max_tokens": 4, "min_tokens": None,
    }
    long_cfg = {
        "workload_id": "long", "slo_key": "rag", "item_bank": "prompts/long.jsonl",
        "prefix_file": "prompts/prefix.txt", "template_id": "raw", "max_tokens": 8,
        "min_tokens": None,
    }
    for name, cfg in (("short", short_cfg), ("long", long_cfg)):
        (workloads / f"{name}.yaml").write_text(yaml.safe_dump(cfg), encoding="utf-8")
    return {
        "workload_id": "mixed", "seed_file": "prompts/mixed.json", "ratio_short": 0.5,
        "item_routing_map": {
            "s1": {"workload": "short", "template_id": "raw", "prefix_file": None,
                   "max_tokens": 4, "min_tokens": None},
            "s2": {"workload": "short", "template_id": "raw", "prefix_file": None,
                   "max_tokens": 4, "min_tokens": None},
            "l1": {"workload": "long", "template_id": "raw", "prefix_file": "prompts/prefix.txt",
                   "max_tokens": 8, "min_tokens": None},
        },
    }


def test_mixed_planner_is_index_pure_and_routes(tmp_path):
    cfg = _mixed_repo(tmp_path)
    planner = MixedPlanner(cfg, tmp_path, seed=9)
    first = planner.prepare(0)
    planner.prepare(1)
    assert planner.prepare(0) == first
    assert first.item_id in {"s1", "s2", "l1"}
    assert planner.slo_key_by_workload == {"short": "classifier", "long": "rag"}
    assert isinstance(build_planner(cfg, tmp_path, seed=9), MixedPlanner)


def test_mixed_planner_rejects_unknown_pool_id(tmp_path):
    cfg = _mixed_repo(tmp_path)
    data = json.loads((tmp_path / "prompts/mixed.json").read_text())
    data["long_pool"] = ["missing"]
    (tmp_path / "prompts/mixed.json").write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="unknown item"):
        MixedPlanner(cfg, tmp_path, seed=9)


def test_single_planner_prefix_file_override(tmp_path):
    _write_bank(tmp_path / "prompts/bank.jsonl", ["a"])
    (tmp_path / "prompts/prefix.txt").write_text("OLD", encoding="utf-8")
    (tmp_path / "prompts/other.txt").write_text("NEW", encoding="utf-8")
    planner = build_planner(
        _single_cfg(), tmp_path, seed=4,
        prefix_file_override="prompts/other.txt")
    assert planner.prefix_file == "prompts/other.txt"
    assert planner.prepare(0).prefix_text == "NEW"
