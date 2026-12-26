from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List

SIMULATED = "simulated"


def require(cond: bool, msg: str) -> None:
    if not cond:
        raise ValueError(msg)


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def require_num(name: str, v: Any, *, pos: bool = False, nonneg: bool = False) -> None:
    require(_is_num(v), f"{name} must be a finite number, got {v!r}")
    if pos:
        require(v > 0, f"{name} must be > 0, got {v!r}")
    if nonneg:
        require(v >= 0, f"{name} must be >= 0, got {v!r}")


def require_int(name: str, v: Any, lo: int) -> None:
    require(
        isinstance(v, int) and not isinstance(v, bool) and v >= lo,
        f"{name} must be an int >= {lo}, got {v!r}",
    )


def require_frac(name: str, v: Any, *, low_open: bool = False, high_open: bool = False) -> None:
    require_num(name, v)
    lo_ok = v > 0 if low_open else v >= 0
    hi_ok = v < 1 if high_open else v <= 1
    require(lo_ok and hi_ok, f"{name} out of range, got {v!r}")


def require_seed(seed: Any) -> None:
    require(isinstance(seed, int) and not isinstance(seed, bool), f"seed must be int, got {seed!r}")


def mean_or_none(xs: List[float]) -> Any:
    return sum(xs) / len(xs) if xs else None


@dataclass(frozen=True)
class SimResult:
    name: str
    seed: int
    assumptions: List[str]
    metrics: Dict[str, Any]
    confidence_label: str = SIMULATED

    def __post_init__(self) -> None:
        require(
            self.confidence_label == SIMULATED,
            "simulator results must carry confidence_label='simulated'",
        )
        require(len(self.assumptions) > 0, "simulator results must list explicit assumptions")
