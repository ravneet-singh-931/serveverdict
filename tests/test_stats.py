from serveverdict.metrics.stats import (
    bootstrap_delta_ci,
    bootstrap_mean_ci,
    ci_excludes_zero,
    decode_tps,
)


def test_bootstrap_ci_is_seeded_and_constant_delta_excludes_zero():
    a = [2.0, 2.0, 2.0]
    b = [1.0, 1.0, 1.0]
    first = bootstrap_delta_ci(a, b, n_resamples=100, seed=11)
    second = bootstrap_delta_ci(a, b, n_resamples=100, seed=11)
    assert first == second == (1.0, 1.0)
    assert ci_excludes_zero(first)
    assert not ci_excludes_zero((0.0, 1.0))
    assert bootstrap_mean_ci([], seed=1) is None
    assert bootstrap_delta_ci([], b, seed=1) is None


def test_decode_tps_formula_and_null_cases():
    assert decode_tps(2, 0.5) == 2.0
    assert decode_tps(1, 0.5) is None
    assert decode_tps(10, 0.0) is None
    assert decode_tps(None, 1.0) is None
