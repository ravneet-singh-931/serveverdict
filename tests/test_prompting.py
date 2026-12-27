import pytest

from serveverdict.prompting import format_chatml, render_prompt
from serveverdict.runner.plan import PreparedItem


def _prepared(template_id="raw"):
    return PreparedItem(
        request_index=0,
        item_id="x",
        item={"id": "x", "input": "  input  ", "quality_type": "exact_match",
              "quality_params": {}, "expected": "input"},
        workload_id="classifier",
        template_id=template_id,
        slo_key="classifier",
        max_tokens=8,
        prefix_text="  PREFIX\n",
    )


def test_raw_renderer_preserves_prefix_and_input_byte_exactly():
    prepared = _prepared("raw")
    assert render_prompt(prepared) == "  PREFIX\n\n\n  input  "


@pytest.mark.parametrize(
    "template", ["raw", "context_in_user", "default", "chat_direct", "chatml", "qwen",
                 "rag", "classifier", "agent_json", "direct", "reasoning"]
)
def test_known_templates_preserve_both_strings(template):
    rendered = render_prompt(_prepared(template))
    assert "  PREFIX\n" in rendered
    assert "  input  " in rendered


def test_unknown_template_fails_closed():
    with pytest.raises(ValueError, match="unknown template_id"):
        render_prompt(_prepared("not-a-template"))


def test_chatml_does_not_strip_content():
    rendered = format_chatml(" system ", " user ")
    assert " system <|im_end|>" in rendered
    assert " user <|im_end|>" in rendered


def test_classifier_instruction_lists_allowed_labels():
    rendered = render_prompt(_prepared("classifier"))
    assert (
        "Classify the user request into exactly one of these labels: "
        "billing, technical, general. Reply with the label only."
    ) in rendered
