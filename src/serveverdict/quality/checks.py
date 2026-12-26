"""Deterministic output quality checks (D7); no LLM judge."""

from __future__ import annotations

import json
import re
import string
from typing import Any, Optional, Sequence

from jsonschema import ValidationError
from jsonschema import validate as _jsonschema_validate

from serveverdict.metrics.records import MetricStatus, QualityResult, RequestRecord

_PUNCT_TABLE = str.maketrans("", "", string.punctuation)
_FENCE_RE = re.compile(r"```[a-zA-Z0-9_-]*\s*(.*?)```", re.DOTALL)
_PARSE_FAILED = object()


def _normalize_lower_strip_punct(value: str) -> str:
    return " ".join(value.lower().translate(_PUNCT_TABLE).split())


def check_exact_match(
    text: str, expected: str, normalize: str = "none"
) -> QualityResult:
    candidate = text.strip()
    if normalize == "lower_strip_punct":
        cand = _normalize_lower_strip_punct(candidate)
        # Item banks store the expected value already normalized (Part 2).
        exp = expected
    elif normalize == "none":
        cand, exp = candidate, expected
    else:
        raise ValueError(f"unknown exact_match normalization: {normalize}")
    passed = cand == exp
    return QualityResult(
        passed=passed,
        quality_type="exact_match",
        score=1.0 if passed else 0.0,
        details={"normalized_candidate": cand, "expected": exp},
    )


def check_required_terms(
    text: str,
    terms: Sequence[str],
    mode: str = "all",
    case_sensitive: bool = False,
) -> QualityResult:
    cand = text if case_sensitive else text.lower()
    matched = {
        term: (term if case_sensitive else term.lower()) in cand for term in terms
    }
    if mode == "any":
        passed = any(matched.values())
    elif mode == "all":
        passed = bool(terms) and all(matched.values())
    else:
        raise ValueError(f"unknown required_terms mode: {mode}")
    if not text.strip():
        passed = False
    return QualityResult(
        passed=passed,
        quality_type="required_terms",
        score=1.0 if passed else 0.0,
        details={"matched": matched},
    )


def _try_parse_json(text: str) -> tuple[Any, bool, bool]:
    """Return (value, via_fence, parsed), using a sentinel for failures."""
    try:
        return json.loads(text), False, True
    except json.JSONDecodeError:
        pass
    for block in _FENCE_RE.findall(text):
        try:
            return json.loads(block), True, True
        except json.JSONDecodeError:
            continue
    return _PARSE_FAILED, False, False


def check_json_schema(text: str, schema: dict) -> QualityResult:
    parsed, via_fence, ok = _try_parse_json(text.strip())
    if not ok:
        return QualityResult(
            passed=False,
            quality_type="json_schema",
            score=0.0,
            details={"error": "output is not valid JSON", "via_fence": via_fence},
        )
    try:
        _jsonschema_validate(instance=parsed, schema=schema)
    except ValidationError as exc:
        return QualityResult(
            passed=False,
            quality_type="json_schema",
            score=0.0,
            details={"error": f"schema violation: {exc.message}"},
        )
    return QualityResult(
        passed=True,
        quality_type="json_schema",
        score=1.0,
        details={"via_fence": via_fence},
    )


def check_regex_fields(text: str, fields: dict) -> QualityResult:
    results = {name: re.search(pattern, text) is not None for name, pattern in fields.items()}
    passed = bool(results) and all(results.values())
    return QualityResult(
        passed=passed,
        quality_type="regex_fields",
        score=1.0 if passed else 0.0,
        details={"fields": results},
    )


def check_output(text: str, item: dict) -> QualityResult:
    """Dispatch on one JSONL item's quality_type and quality_params."""
    qt = item["quality_type"]
    params = item.get("quality_params") or {}
    if qt == "exact_match":
        return check_exact_match(
            text, item.get("expected", ""), params.get("normalize", "none")
        )
    if qt == "required_terms":
        return check_required_terms(
            text,
            params.get("terms", []),
            params.get("mode", "all"),
            params.get("case_sensitive", False),
        )
    if qt == "json_schema":
        return check_json_schema(text, params.get("schema", {}))
    if qt == "regex_fields":
        return check_regex_fields(text, params.get("fields", {}))
    raise ValueError(f"unknown quality_type: {qt}")


def evaluate_and_attach(
    records: Sequence[RequestRecord], items_by_id: dict
) -> list[RequestRecord]:
    """Return new records with quality attached to ok requests with known items."""
    out = []
    for record in records:
        item = items_by_id.get(record.item_id) if record.item_id else None
        if item is not None and record.status == MetricStatus.OK:
            qr = check_output(record.output_text or "", item)
            out.append(record.model_copy(update={"quality": qr}))
        else:
            out.append(record)
    return out


def quality_pass_rate(records: Sequence[RequestRecord]) -> Optional[float]:
    """Return passed_ok / n_ok, or None when the denominator is incomplete.

    Non-ok records are excluded.  If any ok record lacks a quality result,
    returning a rate over only the evaluated subset would silently shrink the
    denominator, so the honest result is ``None`` (and the verdict gate becomes
    inconclusive).
    """
    ok_records = [r for r in records if r.status == MetricStatus.OK]
    if not ok_records or any(r.quality is None for r in ok_records):
        return None
    return sum(1 for r in ok_records if r.quality.passed) / len(ok_records)
