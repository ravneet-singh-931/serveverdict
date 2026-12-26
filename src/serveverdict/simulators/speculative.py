"""Part 1 speculative-decoding path (vLLM n-gram work, not Ollama)."""

from serveverdict.simulators.speculative_decoding_bound import simulate_speculative_bound

simulate_speculative = simulate_speculative_bound

__all__ = ["simulate_speculative", "simulate_speculative_bound"]
