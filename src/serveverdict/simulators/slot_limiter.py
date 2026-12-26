"""Deterministic slot-limiter scenario (simulated)."""

from serveverdict.simulators.base import SimResult, require_int, require_seed


def simulate_slot_limiter(
    *, seed: int, num_requests: int, max_slots: int
) -> SimResult:
    require_seed(seed)
    require_int("num_requests", num_requests, 0)
    require_int("max_slots", max_slots, 1)
    accepted = min(num_requests, max_slots)
    return SimResult(
        name="slot_limiter",
        seed=seed,
        assumptions=["one slot is available per accepted request", "no timing or queue dynamics modeled"],
        metrics={
            "offered": num_requests,
            "accepted": accepted,
            "shed": num_requests - accepted,
            "acceptance_rate": accepted / num_requests if num_requests else 1.0,
        },
    )
