"""Deterministic verdict rules and append-only verdict reports."""

from serveverdict.verdict.report import (
    render_verdict_markdown,
    verdict_to_dict,
    write_verdict,
)
from serveverdict.verdict.rules import VerdictResult, evaluate_verdict

__all__ = [
    "VerdictResult",
    "evaluate_verdict",
    "render_verdict_markdown",
    "verdict_to_dict",
    "write_verdict",
]
