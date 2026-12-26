from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from serveverdict.verdict.rules import VerdictResult


def verdict_to_dict(v: VerdictResult) -> Dict[str, Any]:
    return {
        "bottleneck": v.bottleneck,
        "evidence": list(v.evidence),
        "recommendation": v.recommendation,
        "expected_effect": v.expected_effect,
        "confidence": v.confidence,
        "caveats": list(v.caveats),
    }


def render_verdict_markdown(v: VerdictResult, title: Optional[str] = None) -> str:
    lines = [
        f"# ServeVerdict Verdict Card{': ' + title if title else ''}",
        "",
        f"- **Bottleneck:** `{v.bottleneck}`",
        f"- **Confidence:** `{v.confidence}`",
        "",
        "## Evidence",
    ]
    lines += [f"- {e}" for e in v.evidence] or ["- (none)"]
    lines += [
        "",
        "## Recommendation",
        v.recommendation,
        "",
        "## Expected Effect",
        v.expected_effect,
        "",
        "## Caveats",
    ]
    lines += [f"- {c}" for c in v.caveats] or ["- (none)"]
    lines.append("")
    return "\n".join(lines)


def write_verdict(
    v: VerdictResult,
    out_dir: Path,
    name: str,
    title: Optional[str] = None,
) -> Tuple[Path, Path]:
    """Append-only write (D28): refuses to overwrite existing verdict files."""
    out_dir.mkdir(parents=True, exist_ok=True)
    md_path = out_dir / f"{name}.verdict.md"
    json_path = out_dir / f"{name}.verdict.json"
    for p in (md_path, json_path):
        if p.exists():
            raise FileExistsError(f"refusing to overwrite existing verdict file: {p}")
    md_path.write_text(render_verdict_markdown(v, title=title), encoding="utf-8")
    json_path.write_text(json.dumps(verdict_to_dict(v), indent=2), encoding="utf-8")
    return md_path, json_path
