from pathlib import Path

from serveverdict.runner.plan import load_bank, load_yaml

ROOT = Path(__file__).resolve().parents[1]

def test_agent_freetext_matches_agent_json_except_output_format():
    json_cfg = load_yaml(ROOT / "configs/workloads/agent_json.yaml")
    free_cfg = load_yaml(ROOT / "configs/workloads/agent_freetext.yaml")

    for key in (
        "slo_key",
        "prefix_file",
        "input_target_tokens",
        "max_tokens",
        "min_tokens",
        "temperature",
        "quality_required",
    ):
        assert free_cfg[key] == json_cfg[key]

    assert json_cfg["template_id"] == "agent_json"
    assert free_cfg["template_id"] == "default"

    json_bank = load_bank(ROOT / json_cfg["item_bank"])
    free_bank = load_bank(ROOT / free_cfg["item_bank"])

    assert list(free_bank) == [f"agt-ft-00{i}" for i in range(1, 5)]
    assert len(free_bank) == len(json_bank)

    for json_item, free_item in zip(json_bank.values(), free_bank.values()):
        assert "plain text, not JSON" in free_item["input"]
        assert free_item["quality_type"] == "regex_fields"
        for marker in ("Ticket:", "Incident:", "Request:"):
            if marker in json_item["input"]:
                assert (
                    json_item["input"].split(marker, 1)[1]
                    == free_item["input"].split(marker, 1)[1]
                )
