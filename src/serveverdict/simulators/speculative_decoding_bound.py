from __future__ import annotations

import random
from typing import Any, Dict

from serveverdict.simulators.base import (
    SimResult,
    require_frac,
    require_int,
    require_num,
    require_seed,
)


def simulate_speculative_bound(
    *,
    seed: int,
    gamma: int,
    acceptance_alpha: float,
    draft_cost_ratio: float,
    verify_cost_ratio: float = 1.0,
    n_trials: int = 0,
) -> SimResult:
    """Theoretical speedup bound for draft-and-verify decoding.

    E[tokens per verify step] = (1 - alpha^(gamma+1)) / (1 - alpha), including the
    bonus/correction token, under i.i.d. per-position acceptance.
    Cost per step = gamma * draft_cost_ratio + verify_cost_ratio (decode-step units).
    """
    require_seed(seed)
    require_int("gamma", gamma, 1)
    require_frac("acceptance_alpha", acceptance_alpha)
    require_num("draft_cost_ratio", draft_cost_ratio, nonneg=True)
    require_num("verify_cost_ratio", verify_cost_ratio, pos=True)
    require_int("n_trials", n_trials, 0)

    if acceptance_alpha < 1.0:
        expected = (1.0 - acceptance_alpha ** (gamma + 1)) / (1.0 - acceptance_alpha)
    else:
        expected = float(gamma + 1)

    step_cost = gamma * draft_cost_ratio + verify_cost_ratio
    speedup_bound = expected / step_cost

    metrics: Dict[str, Any] = {
        "gamma": gamma,
        "acceptance_alpha": acceptance_alpha,
        "expected_tokens_per_step": expected,
        "step_cost_decode_units": step_cost,
        "speedup_bound": speedup_bound,
        "bound_exceeds_one": speedup_bound > 1.0,
        "caveats": [
            "speedup_bound is a model bound, not a measured speedup",
            "acceptance_alpha must be measured per workload; this module does not estimate it",
            "n-gram draft_cost_ratio must be measured separately before any use",
        ],
    }

    if n_trials > 0:
        rng = random.Random(seed)
        total = 0
        for _ in range(n_trials):
            accepted = 0
            for _pos in range(gamma):
                if rng.random() < acceptance_alpha:
                    accepted += 1
                else:
                    break
            total += accepted + 1
        metrics["mc_trials"] = n_trials
        metrics["mc_expected_tokens_per_step"] = total / n_trials

    return SimResult(
        name="speculative_decoding_bound",
        seed=seed,
        assumptions=[
            "i.i.d. per-position acceptance with probability alpha",
            "verifying gamma+1 positions costs verify_cost_ratio decode steps (memory-bound assumption)",
            "draft cost is linear in gamma with ratio draft_cost_ratio per token",
            "no batching effects, no scheduling overhead, no rejection-sampling overhead",
        ],
        metrics=metrics,
    )
