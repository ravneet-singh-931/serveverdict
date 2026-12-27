"""The single client-side prompt renderer used by both inference backends."""

from __future__ import annotations

from typing import Any, Mapping

from serveverdict.runner.plan import PreparedItem


def format_chatml(system: str, user: str) -> str:
    """Render one ChatML template without stripping either input string."""
    parts = []
    if system:
        parts.append(f"<|im_start|>system\n{system}<|im_end|>")
    parts.append(f"<|im_start|>user\n{user}<|im_end|>")
    parts.append("<|im_start|>assistant\n")
    return "\n".join(parts)


def _raw_join(prefix: str, user_input: str) -> str:
    # The separator is template syntax; neither source string is modified.
    return f"{prefix}\n\n{user_input}" if prefix else user_input


def render_prompt(prepared: PreparedItem) -> str:
    """Render exactly one raw prompt string for vLLM and Ollama (D12).

    Prefix and item input are preserved byte-for-byte as substrings.  Template
    ids are explicit: silently treating an unknown id as a chat template would
    change the workload semantics.  Clients send this returned string unchanged.
    """
    item: Mapping[str, Any] = prepared.item or {}
    user_input = item.get("input", "")
    if not isinstance(user_input, str):
        user_input = str(user_input)
    prefix = prepared.prefix_text or ""
    tpl = prepared.template_id

    if tpl == "raw":
        return _raw_join(prefix, user_input)
    if tpl == "context_in_user":
        return format_chatml(
            "You are a helpful assistant.", _raw_join(prefix, user_input)
        )

    # These ids are used by the committed workload configs.  Aliases are
    # listed explicitly rather than falling through for arbitrary strings.
    if tpl in {"default", "chat_direct", "chatml", "qwen", "rag"}:
        system = prefix if prefix else "You are a helpful assistant."
        return format_chatml(system=system, user=user_input)
    if tpl == "classifier":
        instruction = (
            "Classify the user request into exactly one of these labels: "
            "billing, technical, general. Reply with the label only."
        )
        system = _raw_join(prefix, instruction) if prefix else instruction
        return format_chatml(system=system, user=user_input)
    if tpl == "agent_json":
        instruction = "Return only a JSON object with the requested fields."
        system = _raw_join(prefix, instruction) if prefix else instruction
        return format_chatml(system=system, user=user_input)
    if tpl in {"direct", "reasoning"}:
        # B4 uses natural output length; no forced-length behavior is added here.
        instruction = (
            "Reason step by step before answering."
            if tpl == "reasoning"
            else "Answer directly."
        )
        system = _raw_join(prefix, instruction) if prefix else instruction
        return format_chatml(system=system, user=user_input)

    raise ValueError(f"unknown template_id: {tpl!r}")
