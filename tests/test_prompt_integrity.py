"""tests/test_prompt_integrity.py

CI-safe: no network, no GPU, no tokenizer install. Tokenizer-dependent
logic is exercised with a deterministic fake count function (word count).
Committed-artifact tests skip until the Day 1 prefix build has been done;
after that they enforce hashes, tolerance, and real-tokenizer mode.
"""

import json
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import build_prompts as bp  # noqa: E402

PROMPTS_DIR = REPO_ROOT / "prompts"


def fake_count(text: str) -> int:
    return len(text.split())


MINI_SEED = """# Synthetic knowledge-base seed (fictional)

Intro text that must be ignored by the parser entirely.

## CORE

- Alpha fact one.
- Alpha fact two.

## FILLER

Para one sentence one. Para one sentence two. Sentence three here.

Para two sentence one. Para two sentence two. Sentence three of para two.

A third short paragraph appears here. It also has a second sentence.
"""


# --------------------------------------------------------------------------
# Seed parsing and composition
# --------------------------------------------------------------------------

def test_parse_seed_extracts_core_and_filler():
    core, filler = bp.parse_seed(MINI_SEED)
    assert core == ["Alpha fact one.", "Alpha fact two."]
    assert len(filler) == 3
    assert "Para one sentence one." in filler[0]


def test_parse_seed_missing_sections_fail():
    with pytest.raises(bp.BuildError):
        bp.parse_seed("## CORE\n\n- only core, no filler\n")
    with pytest.raises(bp.BuildError):
        bp.parse_seed("## FILLER\n\nonly filler, no core.\n")


@pytest.mark.parametrize("target", [512, 2048, 3072, 4096, 8192])
def test_compose_prefix_within_tolerance(target):
    core, filler = bp.parse_seed(MINI_SEED)
    text, n = bp.compose_prefix(core, filler, target, fake_count)
    assert abs(n - target) <= bp.PREFIX_TOLERANCE
    assert isinstance(text, str) and text.strip()


def test_compose_prefix_is_deterministic():
    core, filler = bp.parse_seed(MINI_SEED)
    text_a, n_a = bp.compose_prefix(core, filler, 512, fake_count, seed=7)
    text_b, n_b = bp.compose_prefix(core, filler, 512, fake_count, seed=7)
    assert text_a == text_b
    assert n_a == n_b


def test_compose_prefix_seed_changes_order():
    core, filler = bp.parse_seed(MINI_SEED)
    text_a, _ = bp.compose_prefix(core, filler, 512, fake_count, seed=7)
    text_b, _ = bp.compose_prefix(core, filler, 512, fake_count, seed=13)
    assert text_a != text_b


def test_compose_prefix_target_too_small_fails():
    core, filler = bp.parse_seed(MINI_SEED)
    with pytest.raises(bp.BuildError):
        bp.compose_prefix(core, filler, 30, fake_count)


def test_long_filler_sentence_rejected():
    core, _ = bp.parse_seed(MINI_SEED)
    long_sentence = " ".join(["word"] * 40) + "."
    with pytest.raises(bp.BuildError):
        bp.compose_prefix(core, [long_sentence], 512, fake_count)


def test_compose_prefix_with_committed_seed_file():
    if not bp.SEED_FILE.exists():
        pytest.skip("seed source not committed yet")
    core, filler = bp.parse_seed(bp.SEED_FILE.read_text(encoding="utf-8"))
    text, n = bp.compose_prefix(core, filler, 3072, fake_count)
    assert abs(n - 3072) <= bp.PREFIX_TOLERANCE


def test_prefix_targets_include_3k_for_b8():
    targets = dict(bp.PREFIX_TARGETS)
    assert targets["rag_prefix_3k.txt"] == 3072
    assert len(bp.PREFIX_TARGETS) == 5


# --------------------------------------------------------------------------
# Item validation
# --------------------------------------------------------------------------

VALID_ITEMS = [
    {"id": "x-1", "input": "q", "expected": "a",
     "quality_type": "exact_match",
     "quality_params": {"normalize": "lower_strip_punct"}},
    {"id": "x-2", "input": "q", "expected": None,
     "quality_type": "required_terms",
     "quality_params": {"terms": ["t1", "t2"], "mode": "all",
                        "case_sensitive": False}},
    {"id": "x-3", "input": "q", "expected": None,
     "quality_type": "json_schema",
     "quality_params": {"schema": {"type": "object", "required": ["a"]}}},
    {"id": "x-4", "input": "q", "expected": None,
     "quality_type": "regex_fields",
     "quality_params": {"fields": {"a": r"\d+"}}},
]


@pytest.mark.parametrize("item", VALID_ITEMS, ids=lambda i: i["id"])
def test_valid_items_pass(item):
    assert bp.validate_item(item, "unit") == []


BAD_ITEMS = {
    "missing_field": {"id": "y", "input": "q", "expected": "a",
                      "quality_type": "exact_match"},
    "bad_quality_type": {"id": "y", "input": "q", "expected": None,
                         "quality_type": "llm_judge", "quality_params": {}},
    "exact_match_null_expected": {"id": "y", "input": "q", "expected": None,
                                  "quality_type": "exact_match",
                                  "quality_params": {"normalize": "none"}},
    "exact_match_bad_normalize": {"id": "y", "input": "q", "expected": "a",
                                  "quality_type": "exact_match",
                                  "quality_params": {"normalize": "unicode_nfc"}},
    "non_exact_with_expected": {"id": "y", "input": "q", "expected": "a",
                                "quality_type": "required_terms",
                                "quality_params": {"terms": ["a"]}},
    "empty_terms": {"id": "y", "input": "q", "expected": None,
                    "quality_type": "required_terms",
                    "quality_params": {"terms": []}},
    "bad_mode": {"id": "y", "input": "q", "expected": None,
                 "quality_type": "required_terms",
                 "quality_params": {"terms": ["a"], "mode": "most"}},
    "schema_not_object": {"id": "y", "input": "q", "expected": None,
                          "quality_type": "json_schema",
                          "quality_params": {"schema": "object"}},
    "invalid_regex": {"id": "y", "input": "q", "expected": None,
                      "quality_type": "regex_fields",
                      "quality_params": {"fields": {"a": "("}}},
    "empty_input": {"id": "y", "input": "  ", "expected": "a",
                    "quality_type": "exact_match",
                    "quality_params": {}},
}


@pytest.mark.parametrize("name", sorted(BAD_ITEMS), ids=sorted(BAD_ITEMS))
def test_invalid_items_rejected(name):
    item = BAD_ITEMS[name]
    assert bp.validate_item(item, "unit") != []


def test_bank_loading_valid(tmp_path):
    path = tmp_path / "bank.jsonl"
    lines = [json.dumps(item) for item in VALID_ITEMS]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    items, errors = bp.load_bank(path)
    assert errors == []
    assert len(items) == 4


def test_bank_loading_malformed_json(tmp_path):
    path = tmp_path / "bank.jsonl"
    path.write_text('{not json}\n', encoding="utf-8")
    items, errors = bp.load_bank(path)
    assert errors and "invalid JSON" in errors[0]
    assert items == []


def test_duplicate_ids_within_and_across_banks(tmp_path):
    bank_a = tmp_path / "a.jsonl"
    bank_b = tmp_path / "b.jsonl"
    bank_a.write_text(json.dumps(VALID_ITEMS[0]) + "\n"
                      + json.dumps(VALID_ITEMS[0]) + "\n", encoding="utf-8")
    bank_b.write_text(json.dumps(VALID_ITEMS[0]) + "\n", encoding="utf-8")
    _ids, _types, _counts, errors = bp.validate_banks([bank_a, bank_b])
    assert any("duplicate item id" in e for e in errors)


# --------------------------------------------------------------------------
# Mixed seed validation
# --------------------------------------------------------------------------

VALID_MIXED = {
    "version": 0, "seed": 1, "ratio_short": 0.7,
    "short_pool": ["x-1"], "long_pool": ["x-2", "x-3"],
}


def test_valid_mixed_seed_passes():
    known = {"x-1", "x-2", "x-3"}
    assert bp.validate_mixed_seed(dict(VALID_MIXED), known) == []


@pytest.mark.parametrize("mutate,expect_fragment", [
    (lambda d: d.update(ratio_short=1.5), "ratio_short"),
    (lambda d: d.update(ratio_short=0.0), "ratio_short"),
    (lambda d: d.update(short_pool=["nope"]), "unknown item id"),
    (lambda d: d.update(long_pool=["x-1"]), "overlap"),
    (lambda d: d.pop("seed"), "missing field"),
])
def test_invalid_mixed_seed_rejected(mutate, expect_fragment):
    data = dict(VALID_MIXED)
    mutate(data)
    errors = bp.validate_mixed_seed(data, {"x-1", "x-2", "x-3"})
    assert any(expect_fragment in e for e in errors)


# --------------------------------------------------------------------------
# Committed artifacts (enforced once present; skipped before Day 1 build)
# --------------------------------------------------------------------------

def _bank_paths():
    return [PROMPTS_DIR / b for b in bp.ITEM_BANKS]


@pytest.mark.skipif(not (PROMPTS_DIR / "questions_rag.jsonl").exists(),
                    reason="sample item banks not committed yet")
def test_committed_banks_valid():
    known_ids, types_seen, counts, errors = bp.validate_banks(_bank_paths())
    assert errors == []
    for bank, n in counts.items():
        assert n >= 3, f"{bank}: spec requires at least 3 sample items"
    assert types_seen == set(bp.QUALITY_TYPES)
    assert len(known_ids) == sum(counts.values())


@pytest.mark.skipif(not (PROMPTS_DIR / "mixed_seed.json").exists(),
                    reason="mixed seed not committed yet")
def test_committed_mixed_seed_valid():
    _ids, _types, _counts, bank_errors = bp.validate_banks(_bank_paths())
    assert bank_errors == []
    data = json.loads((PROMPTS_DIR / "mixed_seed.json").read_text(
        encoding="utf-8"))
    errors = bp.validate_mixed_seed(data, _ids)
    assert errors == []
    assert data["ratio_short"] == 0.7


@pytest.mark.skipif(not bp.BUILD_REPORT.exists(),
                    reason="prefix artifacts not built yet (Day 1)")
def test_prefix_report_is_real_mode_and_hashes_match():
    errors = bp.check_prefix_artifacts(recount=False)
    assert errors == []


# --------------------------------------------------------------------------
# Stub-mode refusal
# --------------------------------------------------------------------------

def test_stub_prefix_build_refused_without_force():
    import argparse
    args = argparse.Namespace(tokenizer="stub", force_stub=False)
    with pytest.raises(bp.BuildError, match="stub"):
        bp.cmd_prefixes(args)
