### ServeVerdict Part 6 Chunk 1 of 3: Verdict Engine + Calculators

```python
# src/serveverdict/verdict/rules.py
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from serveverdict.metrics.records import Summary

# Single canonical threshold dictionary (deterministic, unit-testable).
THRESHOLDS: Dict[str, float] = {
    # data-quality gates -> inconclusive
    "min_n_measured": 20.0,
    "min_n_ok": 10.0,
    "max_error_rate": 0.05,
    "min_output_len_compliance": 0.80,
    "max_severe_caveats": 0.0,
    # rule triggers
    "prefill_ttft_share": 0.50,
    "decode_share": 0.50,
    "queueing_wait_share_p95": 0.30,
    "queueing_waiting_gauge_mean": 0.50,
    "kv_usage_peak": 0.85,
    "kv_acceptance_ratio_max": 0.95,
    "cache_hit_rate_opportunity_max": 0.10,
    "cache_min_input_tokens": 512.0,
    "quality_regression_delta_pp": 0.02,
    "quality_pass_rate_min": 0.80,
}

# severe-caveat substrings that force inconclusive (D-honesty)
SEVERE_CAVEAT_KEYWORDS: Tuple[str, ...] = (
    "engine counter",
    "restart",
    "client contention",
    "token_counts_missing",
)

RULE_PRIORITY: Tuple[str, ...] = (
    "kv_capacity",
    "queueing",
    "prefill",
    "decode",
    "cache_opportunity",
    "quality_regression",
)

VERDICT_CATEGORIES: Tuple[str, ...] = RULE_PRIORITY + ("inconclusive",)


@dataclass(frozen=True)
class VerdictResult:
    bottleneck: str
    evidence: List[str]
    recommendation: str
    expected_effect: str
    confidence: str
    caveats: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class RuleOutcome:
    triggered: bool
    strength: float  # 0.0 .. 1.0
    evidence: List[str] = field(default_factory=list)


# ---------- evidence extraction (read-only; no new Summary fields) ----------

def _num(obj: Any, *names: str) -> Optional[float]:
    for n in names:
        v = getattr(obj, n, None)
        if isinstance(v, bool):
            continue
        if isinstance(v, (int, float)):
            return float(v)
    return None


def _pct(summary: Summary, base: str, q: int) -> Optional[float]:
    v = _num(summary, f"{base}_p{q}_s", f"{base}_p{q}")
    if v is not None:
        return v
    for name in (f"{base}_percentiles_s", f"{base}_percentiles"):
        d = getattr(summary, name, None)
        if isinstance(d, dict):
            for key in (f"p{q}", f"p{q}_s", q):
                if key in d and isinstance(d[key], (int, float)):
                    return float(d[key])
    return None


def extract_evidence(summary: Summary) -> Dict[str, Any]:
    gauges_peak = getattr(summary, "gauge_peak", None) or {}
    gauges_mean = getattr(summary, "gauge_mean", None) or {}

    def _gauge(src: Dict[str, float], needle: str) -> Optional[float]:
        for k, v in src.items():
            if needle in k:
                return float(v)
        return None

    return {
        "confidence_label": getattr(summary, "confidence_label", None),
        "n_measured": _num(summary, "n_measured", "n_requests"),
        "n_ok": _num(summary, "n_ok"),
        "error_rate": _num(summary, "error_rate"),
        "ttft_p50_s": _pct(summary, "ttft", 50),
        "ttft_p95_s": _pct(summary, "ttft", 95),
        "decode_p50_s": _pct(summary, "decode", 50),
        "decode_p95_s": _pct(summary, "decode", 95),
        "service_p50_s": _pct(summary, "service", 50),
        "service_p95_s": _pct(summary, "service", 95),
        "decode_tps_p50": _num(summary, "decode_tps_p50", "decode_tps_p50_per_s"),
        "goodput": _num(summary, "goodput"),
        "offered_rps": _num(summary, "offered_rps"),
        "accepted_rps": _num(summary, "accepted_rps"),
        "quality_pass_rate": _num(summary, "quality_pass_rate"),
        "output_len_compliance": _num(summary, "output_len_compliance"),
        "cache_hit_rate": _num(summary, "cache_hit_rate"),
        "input_tokens_total": _num(summary, "input_tokens_total"),
        "gauge_waiting_mean": _gauge(gauges_mean, "num_requests_waiting"),
        "gauge_waiting_peak": _gauge(gauges_peak, "num_requests_waiting"),
        "gauge_kv_peak": _gauge(gauges_peak, "gpu_cache_usage"),
        "gauge_kv_mean": _gauge(gauges_mean, "gpu_cache_usage"),
        "caveats": list(getattr(summary, "caveats", None) or []),
    }


# ---------- data-quality gate ----------

def data_quality_issues(ev: Dict[str, Any]) -> List[str]:
    issues: List[str] = []
    t = THRESHOLDS
    if ev["confidence_label"] in (None, "shakedown"):
        issues.append(
            f"confidence_label={ev['confidence_label']!r}: not a measured run"
        )
    if ev["n_measured"] is None or ev["n_measured"] < t["min_n_measured"]:
        issues.append(
            f"insufficient sample: n_measured={ev['n_measured']} < {int(t['min_n_measured'])}"
        )
    if ev["n_ok"] is None or ev["n_ok"] < t["min_n_ok"]:
        issues.append(f"insufficient ok records: n_ok={ev['n_ok']} < {int(t['min_n_ok'])}")
    if ev["error_rate"] is not None and ev["error_rate"] > t["max_error_rate"]:
        issues.append(
            f"error_rate {ev['error_rate']:.3f} > {t['max_error_rate']:.2f}"
        )
    if (
        ev["output_len_compliance"] is not None
        and ev["output_len_compliance"] < t["min_output_len_compliance"]
    ):
        issues.append(
            f"output_len_compliance {ev['output_len_compliance']:.2f} < "
            f"{t['min_output_len_compliance']:.2f} (latency/TPS evidence unrepresentative)"
        )
    if ev["n_ok"] and ev["n_ok"] > 0 and ev["quality_pass_rate"] is None:
        issues.append("quality denominator missing (quality_pass_rate unset)")
    severe = [
        c
        for c in ev["caveats"]
        if any(k in c.lower() for k in SEVERE_CAVEAT_KEYWORDS)
    ]
    if len(severe) > t["max_severe_caveats"]:
        issues.append(f"severe caveats present: {severe}")
    return issues


# ---------- pure rules ----------

def _share(part: Optional[float], whole: Optional[float]) -> Optional[float]:
    if part is None or whole is None or whole <= 0:
        return None
    return part / whole


def rule_prefill(ev: Dict[str, Any]) -> RuleOutcome:
    share = _share(ev["ttft_p95_s"], ev["service_p95_s"])
    if share is None:
        return RuleOutcome(False, 0.0)
    if share > THRESHOLDS["prefill_ttft_share"]:
        return RuleOutcome(
            True,
            min(1.0, share),
            [
                f"TTFT share of service time at p95 = {share:.2f} "
                f"(> {THRESHOLDS['prefill_ttft_share']:.2f})"
            ],
        )
    return RuleOutcome(False, 0.0)


def rule_decode(ev: Dict[str, Any]) -> RuleOutcome:
    share = _share(ev["decode_p95_s"], ev["service_p95_s"])
    ttft_share = _share(ev["ttft_p95_s"], ev["service_p95_s"])
    if share is None:
        return RuleOutcome(False, 0.0)
    if share > THRESHOLDS["decode_share"] and (
        ttft_share is None or ttft_share <= THRESHOLDS["prefill_ttft_share"]
    ):
        return RuleOutcome(
            True,
            min(1.0, share),
            [
                f"decode share of service time at p95 = {share:.2f} "
                f"(> {THRESHOLDS['decode_share']:.2f}); TTFT small/flat"
            ],
        )
    return RuleOutcome(False, 0.0)


def rule_queueing(ev: Dict[str, Any]) -> RuleOutcome:
    waiting = ev["gauge_waiting_mean"]
    if waiting is not None and waiting > THRESHOLDS["queueing_waiting_gauge_mean"]:
        return RuleOutcome(
            True,
            min(1.0, waiting / (waiting + 1.0)),
            [
                f"engine waiting-requests gauge mean {waiting:.2f} > "
                f"{THRESHOLDS['queueing_waiting_gauge_mean']:.2f} (queueing; wait proxy derived)"
            ],
        )
    accounted = None
    if (
        ev["ttft_p95_s"] is not None
        and ev["decode_p95_s"] is not None
        and ev["service_p95_s"] is not None
        and ev["service_p95_s"] > 0
    ):
        accounted = (ev["ttft_p95_s"] + ev["decode_p95_s"]) / ev["service_p95_s"]
    if accounted is not None:
        wait_share = 1.0 - accounted
        if wait_share > THRESHOLDS["queueing_wait_share_p95"]:
            return RuleOutcome(
                True,
                min(1.0, wait_share),
                [
                    f"unaccounted service-time share at p95 = {wait_share:.2f} "
                    f"(> {THRESHOLDS['queueing_wait_share_p95']:.2f}); derived queue-wait proxy"
                ],
            )
    return RuleOutcome(False, 0.0)


def rule_kv_capacity(ev: Dict[str, Any]) -> RuleOutcome:
    kv = ev["gauge_kv_peak"]
    if kv is None or kv <= THRESHOLDS["kv_usage_peak"]:
        return RuleOutcome(False, 0.0)
    waiting = ev["gauge_waiting_mean"] or 0.0
    accept_ratio = None
    if ev["offered_rps"] and ev["offered_rps"] > 0 and ev["accepted_rps"] is not None:
        accept_ratio = ev["accepted_rps"] / ev["offered_rps"]
    plateau = accept_ratio is not None and accept_ratio < THRESHOLDS["kv_acceptance_ratio_max"]
    strength = min(1.0, kv)
    ev_lines = [
        f"KV cache usage gauge peak {kv:.2f} > {THRESHOLDS['kv_usage_peak']:.2f}",
        f"waiting-requests gauge mean {waiting:.2f}",
    ]
    if accept_ratio is not None:
        ev_lines.append(
            f"accepted/offered rps ratio {accept_ratio:.2f} "
            f"(plateau={plateau}, threshold {THRESHOLDS['kv_acceptance_ratio_max']:.2f})"
        )
    return RuleOutcome(True, strength, ev_lines)


def rule_cache_opportunity(ev: Dict[str, Any]) -> RuleOutcome:
    hit = ev["cache_hit_rate"]
    tokens = ev["input_tokens_total"]
    if hit is None:
        return RuleOutcome(False, 0.0)
    if hit <= THRESHOLDS["cache_hit_rate_opportunity_max"] and (
        tokens is None or tokens >= THRESHOLDS["cache_min_input_tokens"]
    ):
        return RuleOutcome(
            True,
            1.0 - hit,
            [
                f"prefix cache hit rate {hit:.2f} <= "
                f"{THRESHOLDS['cache_hit_rate_opportunity_max']:.2f} with repeated-prefix workload"
            ],
        )
    return RuleOutcome(False, 0.0)


def rule_quality_regression(
    ev: Dict[str, Any], baseline_ev: Optional[Dict[str, Any]]
) -> RuleOutcome:
    q = ev["quality_pass_rate"]
    if q is None:
        return RuleOutcome(False, 0.0)
    if baseline_ev is not None and baseline_ev["quality_pass_rate"] is not None:
        delta = baseline_ev["quality_pass_rate"] - q
        if delta > THRESHOLDS["quality_regression_delta_pp"]:
            return RuleOutcome(
                True,
                min(1.0, delta / 0.10),
                [
                    f"quality pass rate {q:.3f} is {delta * 100:.1f} pp below baseline "
                    f"{baseline_ev['quality_pass_rate']:.3f} "
                    f"(> {THRESHOLDS['quality_regression_delta_pp'] * 100:.0f} pp)"
                ],
            )
        return RuleOutcome(False, 0.0)
    if q < THRESHOLDS["quality_pass_rate_min"]:
        return RuleOutcome(
            True,
            1.0 - q,
            [
                f"quality pass rate {q:.3f} < {THRESHOLDS['quality_pass_rate_min']:.2f} "
                f"(no baseline arm supplied; arm comparison required to confirm regression)"
            ],
        )
    return RuleOutcome(False, 0.0)


# ---------- verdict selection ----------

_RECOMMENDATIONS: Dict[str, str] = {
    "prefill": (
        "Reduce prefill cost: shorten/trim prompt prefix, enable chunked prefill tuning "
        "(max_num_batched_tokens sweep per D4), or enable prefix caching for repeated prefixes."
    ),
    "decode": (
        "Decode-bound: reduce output length (D16-style length control), consider speculative "
        "decoding (n-gram per D6, verify support first), or a quantization variant with faster decode."
    ),
    "queueing": (
        "Queueing-dominated: lower concurrency/offered rate, raise max_num_seqs cautiously, "
        "or smooth arrivals; re-run at reduced concurrency to confirm."
    ),
    "kv_capacity": (
        "KV-capacity-bound: reduce max_model_len or concurrency, raise gpu_memory_utilization "
        "within safe margin, or use a smaller/KV-efficient variant; re-run to confirm."
    ),
    "cache_opportunity": (
        "Enable prefix caching for this repeated-prefix workload (D21 A/B protocol with fresh "
        "server per arm and alternating arm order)."
    ),
    "quality_regression": (
        "Quality regression detected: do not adopt the faster arm; investigate output "
        "differences with deterministic checks and human spot-check (D7)."
    ),
    "inconclusive": (
        "Evidence is insufficient or conflicting; collect more/better data "
        "(larger n, fix caveats) before recommending changes."
    ),
}


def _expected_effect(
    category: str,
    ev: Dict[str, Any],
    baseline_ev: Optional[Dict[str, Any]],
) -> str:
    label = ev["confidence_label"] if ev["confidence_label"] in ("measured",) else "theoretical"
    if category == "cache_opportunity":
        return (
            f"[{label}] Prefix caching typically reduces TTFT on repeated prefixes; "
            "effect size must be confirmed by the D21 A/B run before any claim."
        )
    if category == "kv_capacity":
        return (
            f"[{label}] Relieving KV pressure should reduce waiting and raise accepted rps; "
            "magnitude unknown until re-run."
        )
    if category == "queueing":
        return (
            f"[{label}] Reducing concurrency/offered rate typically lowers p95 wait; "
            "magnitude unknown until re-run."
        )
    if category == "prefill":
        return (
            f"[{label}] Prefill reduction should lower TTFT proportionally to the prefill share; "
            "exact magnitude requires an A/B run."
        )
    if category == "decode":
        return (
            f"[{label}] Shorter outputs or faster decode reduce service time roughly "
            "proportionally to decode share; exact magnitude requires an A/B run."
        )
    if category == "quality_regression":
        return f"[{label}] Reverting to the baseline arm restores baseline quality."
    return f"[{label}] No effect estimate possible without conclusive evidence."


def evaluate_verdict(
    summary: Summary,
    baseline: Optional[Summary] = None,
) -> VerdictResult:
    """Deterministic verdict from Summary evidence. Never upgrades confidence."""
    ev = extract_evidence(summary)
    baseline_ev = extract_evidence(baseline) if baseline is not None else None

    issues = data_quality_issues(ev)
    if issues:
        return VerdictResult(
            bottleneck="inconclusive",
            evidence=issues,
            recommendation=_RECOMMENDATIONS["inconclusive"],
            expected_effect="[theoretical] No effect estimate possible.",
            confidence="theoretical",
            caveats=["data-quality gate triggered inconclusive verdict"],
        )

    outcomes: Dict[str, RuleOutcome] = {
        "prefill": rule_prefill(ev),
        "decode": rule_decode(ev),
        "queueing": rule_queueing(ev),
        "kv_capacity": rule_kv_capacity(ev),
        "cache_opportunity": rule_cache_opportunity(ev),
        "quality_regression": rule_quality_regression(ev, baseline_ev),
    }

    triggered = [
        (cat, out)
        for cat, out in outcomes.items()
        if out.triggered and out.strength > 0.0
    ]
    if not triggered:
        return VerdictResult(
            bottleneck="inconclusive",
            evidence=["no verdict rule met its threshold"],
            recommendation=_RECOMMENDATIONS["inconclusive"],
            expected_effect="[theoretical] No effect estimate possible.",
            confidence=ev["confidence_label"] or "theoretical",
            caveats=list(ev["caveats"]),
        )

    triggered.sort(key=lambda x: (-x[1].strength, RULE_PRIORITY.index(x[0])))
    category, best = triggered[0]

    confidence = ev["confidence_label"] or "theoretical"
    caveats = list(ev["caveats"])
    if len(triggered) > 1:
        caveats.append(
            "multiple rules triggered: "
            + ", ".join(f"{c} (strength {o.strength:.2f})" for c, o in triggered)
        )

    return VerdictResult(
        bottleneck=category,
        evidence=list(best.evidence),
        recommendation=_RECOMMENDATIONS[category],
        expected_effect=_expected_effect(category, ev, baseline_ev),
        confidence=confidence,
        caveats=caveats,
    )
```

```python
# src/serveverdict/verdict/report.py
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
```

```python
# src/serveverdict/calculators/latency.py
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

FORMULA_LABEL = "theoretical"


@dataclass(frozen=True)
class LatencyResult:
    value_s: Optional[float]
    formula: str
    assumptions: List[str] = field(default_factory=list)
    unstable: bool = False
    message: Optional[str] = None


def utilization(arrival_rate_per_s: float, service_rate_per_s: float) -> float:
    if service_rate_per_s <= 0:
        raise ValueError("service_rate_per_s must be > 0")
    if arrival_rate_per_s < 0:
        raise ValueError("arrival_rate_per_s must be >= 0")
    return arrival_rate_per_s / service_rate_per_s


def mm1_wait_s(arrival_rate_per_s: float, service_rate_per_s: float) -> LatencyResult:
    """M/M/1 mean queue wait Wq = rho / (mu - lambda). Theoretical."""
    rho = utilization(arrival_rate_per_s, service_rate_per_s)
    if rho >= 1.0:
        return LatencyResult(
            value_s=None,
            formula=FORMULA_LABEL,
            assumptions=["M/M/1: Poisson arrivals, exponential service, single server"],
            unstable=True,
            message=f"unstable queue: rho={rho:.3f} >= 1 (arrival >= service rate)",
        )
    wq = rho / (service_rate_per_s - arrival_rate_per_s)
    return LatencyResult(
        value_s=wq,
        formula=FORMULA_LABEL,
        assumptions=["M/M/1: Poisson arrivals, exponential service, single server"],
    )


def md1_wait_s(arrival_rate_per_s: float, service_rate_per_s: float) -> LatencyResult:
    """M/D/1 mean queue wait Wq = rho / (2*mu*(1-rho)). Theoretical."""
    rho = utilization(arrival_rate_per_s, service_rate_per_s)
    if rho >= 1.0:
        return LatencyResult(
            value_s=None,
            formula=FORMULA_LABEL,
            assumptions=["M/D/1: Poisson arrivals, deterministic service, single server"],
            unstable=True,
            message=f"unstable queue: rho={rho:.3f} >= 1 (arrival >= service rate)",
        )
    wq = rho / (2.0 * service_rate_per_s * (1.0 - rho))
    return LatencyResult(
        value_s=wq,
        formula=FORMULA_LABEL,
        assumptions=["M/D/1: Poisson arrivals, deterministic service, single server"],
    )


def littles_law_concurrency(throughput_per_s: float, mean_latency_s: float) -> LatencyResult:
    """Little's Law L = lambda * W (mean in-system concurrency). Theoretical."""
    if throughput_per_s < 0 or mean_latency_s < 0:
        raise ValueError("throughput_per_s and mean_latency_s must be >= 0")
    return LatencyResult(
        value_s=throughput_per_s * mean_latency_s,
        formula=FORMULA_LABEL,
        assumptions=["Little's Law: stable system, long-run averages"],
    )


def littles_law_wait_s(mean_in_system: float, throughput_per_s: float) -> LatencyResult:
    """Little's Law W = L / lambda (mean time in system). Theoretical."""
    if mean_in_system < 0:
        raise ValueError("mean_in_system must be >= 0")
    if throughput_per_s <= 0:
        raise ValueError("throughput_per_s must be > 0")
    return LatencyResult(
        value_s=mean_in_system / throughput_per_s,
        formula=FORMULA_LABEL,
        assumptions=["Little's Law: stable system, long-run averages"],
    )
```

```python
# src/serveverdict/calculators/cost.py
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

FORMULA_LABEL = "theoretical"
SECONDS_PER_HOUR = 3600.0


@dataclass(frozen=True)
class CostResult:
    cost_per_1m_input_tokens_usd: Optional[float]
    cost_per_1m_output_tokens_usd: Optional[float]
    cost_per_1m_blended_tokens_usd: Optional[float]
    formula: str
    assumptions: List[str] = field(default_factory=list)


def cost_per_1m_tokens(hourly_cost_usd: float, tokens_per_s: float) -> float:
    if hourly_cost_usd < 0:
        raise ValueError("hourly_cost_usd must be >= 0")
    if tokens_per_s <= 0:
        raise ValueError("tokens_per_s must be > 0")
    tokens_per_hour = tokens_per_s * SECONDS_PER_HOUR
    return hourly_cost_usd / (tokens_per_hour / 1_000_000.0)


def blended_cost(
    hourly_cost_usd: float,
    input_tokens_per_s: float,
    output_tokens_per_s: float,
    input_share: float = 0.5,
) -> CostResult:
    """Cost per 1M tokens from user-supplied hourly cost and measured/calculated
    throughput. No hardcoded cloud prices; inputs are explicit. Theoretical."""
    if not (0.0 <= input_share <= 1.0):
        raise ValueError("input_share must be in [0, 1]")

    per_1m_in = (
        cost_per_1m_tokens(hourly_cost_usd, input_tokens_per_s)
        if input_tokens_per_s > 0
        else None
    )
    per_1m_out = (
        cost_per_1m_tokens(hourly_cost_usd, output_tokens_per_s)
        if output_tokens_per_s > 0
        else None
    )

    per_1m_blended: Optional[float] = None
    if per_1m_in is not None and per_1m_out is not None:
        per_1m_blended = input_share * per_1m_in + (1.0 - input_share) * per_1m_out

    return CostResult(
        cost_per_1m_input_tokens_usd=per_1m_in,
        cost_per_1m_output_tokens_usd=per_1m_out,
        cost_per_1m_blended_tokens_usd=per_1m_blended,
        formula=FORMULA_LABEL,
        assumptions=[
            "hourly_cost_usd supplied by caller (no cloud price data embedded)",
            "throughput values are caller-supplied (measured/calculated); utilization 100% assumed",
            f"blended mix: input_share={input_share:.2f}",
        ],
    )
```

```python
# src/serveverdict/calculators/gpu_selector.py
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List

FORMULA_LABEL = "theoretical"


@dataclass(frozen=True)
class GpuFitResult:
    fits: bool
    required_vram_gib: float
    usable_vram_gib: float
    headroom_gib: float
    formula: str
    assumptions: List[str] = field(default_factory=list)


def estimate_required_vram_gib(
    model_weight_gib: float,
    kv_cache_gib: float,
    activation_overhead_fraction: float = 0.10,
) -> float:
    if model_weight_gib < 0 or kv_cache_gib < 0:
        raise ValueError("model_weight_gib and kv_cache_gib must be >= 0")
    if not (0.0 <= activation_overhead_fraction < 1.0):
        raise ValueError("activation_overhead_fraction must be in [0, 1)")
    subtotal = model_weight_gib + kv_cache_gib
    return subtotal * (1.0 + activation_overhead_fraction)


def check_gpu_fit(
    gpu_vram_gib: float,
    model_weight_gib: float,
    kv_cache_gib: float,
    gpu_memory_utilization: float = 0.90,
    activation_overhead_fraction: float = 0.10,
) -> GpuFitResult:
    """Binary fit check with explicit inputs. No GPU ranking or price claims.
    KV estimate comes from caller (e.g. calculators.kv_cache). Theoretical."""
    if gpu_vram_gib <= 0:
        raise ValueError("gpu_vram_gib must be > 0")
    if not (0.0 < gpu_memory_utilization <= 1.0):
        raise ValueError("gpu_memory_utilization must be in (0, 1]")

    required = estimate_required_vram_gib(
        model_weight_gib, kv_cache_gib, activation_overhead_fraction
    )
    usable = gpu_vram_gib * gpu_memory_utilization
    headroom = usable - required

    return GpuFitResult(
        fits=headroom >= 0.0,
        required_vram_gib=required,
        usable_vram_gib=usable,
        headroom_gib=headroom,
        formula=FORMULA_LABEL,
        assumptions=[
            f"gpu_memory_utilization={gpu_memory_utilization:.2f}",
            f"activation_overhead_fraction={activation_overhead_fraction:.2f}",
            "kv_cache_gib supplied by caller (e.g. calculators.kv_cache)",
            "fit is necessary-but-not-sufficient; does not predict performance",
        ],
    )
```

---

Part 6 chunk 1 is complete.

#### Coordination Locks for Part 6 Chunk 2 (Simulators)
1. **All six simulators** in `src/serveverdict/simulators/`: batching/continuous-batching, prefill saturation, prefix caching, speculative decoding bound, quantization impact, autoscaling threshold.
2. **Every simulator output carries `confidence_label="simulated"`** and explicit assumption list; no simulator may emit measured-style claims or feed `Summary.confidence_label="measured"`.
3. Simulators consume **calculators from chunk 1** (latency/cost/gpu_selector) and KV cache calculator from Part 3 — no duplicated formulas.
4. Simulator outputs are **plain dicts or dataclasses**; they may feed `verdict.rules.evaluate_verdict` only through synthetic Summaries explicitly labeled `simulated`.
5. Deterministic: every simulator takes an explicit `seed` parameter; no wall-clock or unseeded randomness.
6. `test_simulators.py` covers determinism, instability rejection, and label enforcement.

Reply CONTINUE for chunk 2.
