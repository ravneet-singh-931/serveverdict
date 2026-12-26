import pytest

from serveverdict.simulators.autoscaling_threshold import simulate_autoscaling_threshold
from serveverdict.simulators.base import SimResult
from serveverdict.simulators.continuous_batching import simulate_continuous_batching
from serveverdict.simulators.prefill_saturation import simulate_prefill_saturation
from serveverdict.simulators.prefix_caching import simulate_prefix_caching
from serveverdict.simulators.quantization_impact import simulate_quantization_impact
from serveverdict.simulators.speculative_decoding_bound import simulate_speculative_bound


def _continuous_kwargs(**overrides):
    values = {
        "seed": 3,
        "duration_s": 1.0,
        "prompt_tokens": 2,
        "output_tokens": 2,
        "max_num_seqs": 2,
        "max_num_batched_tokens": 4,
        "prefill_tokens_per_step": 2,
        "decode_step_s": 0.01,
        "prefill_s_per_token": 0.001,
        "arrivals_s": [0.0, 0.05, 0.1],
        "max_queue_len": 0,
    }
    values.update(overrides)
    return values


def test_continuous_batching_determinism_conservation_and_zero_queue():
    first = simulate_continuous_batching(**_continuous_kwargs())
    second = simulate_continuous_batching(**_continuous_kwargs())
    assert first.metrics == second.metrics
    assert first.confidence_label == "simulated"
    metrics = first.metrics
    assert metrics["offered"] == (
        metrics["completed"] + metrics["shed"] + metrics["unfinished_at_horizon"]
    )
    # Zero is explicitly unbounded, not a zero-sized queue that sheds everything.
    assert metrics["shed"] == 0


def test_continuous_batching_invalid_inputs():
    with pytest.raises(ValueError):
        simulate_continuous_batching(**_continuous_kwargs(prefill_tokens_per_step=5))
    with pytest.raises(ValueError):
        simulate_continuous_batching(**_continuous_kwargs(max_queue_len=-1))
    with pytest.raises(ValueError):
        simulate_continuous_batching(
            **_continuous_kwargs(arrival_rate_rps=-1.0, arrivals_s=None)
        )


def _prefill_kwargs(**overrides):
    values = {
        "seed": 4,
        "prompt_lengths_tokens": [10, 20],
        "prefill_tokens_per_s": 100.0,
        "chunk_token_budget": 5,
    }
    values.update(overrides)
    return values


def test_prefill_saturation_determinism_and_unstable_queue():
    first = simulate_prefill_saturation(**_prefill_kwargs())
    second = simulate_prefill_saturation(**_prefill_kwargs())
    assert first.metrics == second.metrics
    assert [row["chunks"] for row in first.metrics["rows"]] == [2, 4]
    unstable = simulate_prefill_saturation(**_prefill_kwargs(arrival_rate_rps=1000.0))
    assert all(row["unstable"] for row in unstable.metrics["rows"])
    assert all(row["md1_queue_wait_s"] is None for row in unstable.metrics["rows"])
    with pytest.raises(ValueError):
        simulate_prefill_saturation(**_prefill_kwargs(arrival_rate_rps=-1.0))


def _prefix_kwargs(**overrides):
    values = {
        "seed": 5,
        "prefix_tokens": 10,
        "suffix_tokens": 5,
        "num_requests": 20,
        "num_distinct_prefixes": 3,
        # Two whole prefix slots: forces LRU eviction with three distinct IDs.
        "cache_capacity_bytes": 2 * 10 * 57344,
        "model_num_layers": 28,
        "model_num_kv_heads": 4,
        "model_head_dim": 128,
        "prefill_tokens_per_s": 100.0,
    }
    values.update(overrides)
    return values


def test_prefix_caching_determinism_and_lru_eviction():
    first = simulate_prefix_caching(**_prefix_kwargs())
    second = simulate_prefix_caching(**_prefix_kwargs())
    assert first.metrics == second.metrics
    metrics = first.metrics
    assert metrics["cache_slots_prefixes"] == 2
    assert metrics["evictions"] > 0
    assert metrics["hits"] + metrics["misses"] == metrics["num_requests"]


def _speculative_kwargs(**overrides):
    values = {
        "seed": 6,
        "gamma": 3,
        "acceptance_alpha": 0.5,
        "draft_cost_ratio": 0.1,
        "n_trials": 20,
    }
    values.update(overrides)
    return values


def test_speculative_bound_determinism_and_invalid_inputs():
    first = simulate_speculative_bound(**_speculative_kwargs())
    second = simulate_speculative_bound(**_speculative_kwargs())
    assert first.metrics == second.metrics
    assert first.metrics["mc_trials"] == 20
    with pytest.raises(ValueError):
        simulate_speculative_bound(**_speculative_kwargs(acceptance_alpha=-0.1))
    with pytest.raises(ValueError):
        simulate_speculative_bound(**_speculative_kwargs(draft_cost_ratio=-1.0))


def _quant_kwargs(**overrides):
    values = {
        "seed": 7,
        "n_params": 1.0e9,
        "bits_before": 16.0,
        "bits_after": 4.0,
        "memory_bandwidth_gb_s": 100.0,
        "kv_bytes_per_token": 1000.0,
        "context_tokens": 100,
        "batch_size": 2,
        "gpu_vram_gib": 16.0,
    }
    values.update(overrides)
    return values


def test_quantization_impact_determinism_and_bits_validation():
    first = simulate_quantization_impact(**_quant_kwargs())
    second = simulate_quantization_impact(**_quant_kwargs())
    assert first.metrics == second.metrics
    assert first.confidence_label == "simulated"
    with pytest.raises(ValueError):
        simulate_quantization_impact(**_quant_kwargs(bits_after=40.0))


def _auto_kwargs(**overrides):
    values = {
        "seed": 8,
        "arrival_rate_rps": 10.0,
        "service_rate_rps_per_replica": 5.0,
        "target_utilization": 0.5,
        "min_replicas": 1,
        "max_replicas": 4,
        "cooldown_s": 10.0,
    }
    values.update(overrides)
    return values


def test_autoscaling_determinism_validation_and_unstable_cap():
    first = simulate_autoscaling_threshold(**_auto_kwargs())
    second = simulate_autoscaling_threshold(**_auto_kwargs())
    assert first.metrics == second.metrics
    assert first.metrics["replicas"] == 4
    with pytest.raises(ValueError):
        simulate_autoscaling_threshold(**_auto_kwargs(target_utilization=1.0))
    with pytest.raises(ValueError):
        simulate_autoscaling_threshold(**_auto_kwargs(arrival_rate_rps=-1.0))
    unstable = simulate_autoscaling_threshold(
        **_auto_kwargs(arrival_rate_rps=100.0, service_rate_rps_per_replica=1.0,
                       max_replicas=1)
    )
    assert unstable.metrics["unstable"] is True


def test_sim_result_enforces_simulated_label_and_assumptions():
    with pytest.raises(ValueError):
        SimResult(name="x", seed=1, assumptions=["a"], metrics={}, confidence_label="measured")
    with pytest.raises(ValueError):
        SimResult(name="x", seed=1, assumptions=[], metrics={})
