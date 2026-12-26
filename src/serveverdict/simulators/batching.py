"""Part 1 batching path; canonical implementation is continuous_batching."""

from serveverdict.simulators.continuous_batching import simulate_continuous_batching

simulate_batching = simulate_continuous_batching

__all__ = ["simulate_batching", "simulate_continuous_batching"]
