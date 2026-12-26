"""Part 1 autoscaler path; canonical implementation is autoscaling_threshold."""

from serveverdict.simulators.autoscaling_threshold import simulate_autoscaling_threshold

simulate_autoscaler = simulate_autoscaling_threshold

__all__ = ["simulate_autoscaler", "simulate_autoscaling_threshold"]
