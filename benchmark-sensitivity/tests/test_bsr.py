import numpy as np
import pytest

from bsr import (
    benchmark_sensitivity_ratio,
    conformal_halfwidth,
    coverage_audit,
    coverage_by_group,
    disparity,
    repeat_sales_noise_sd,
    sensitivity_report,
)


# --- disparity ---------------------------------------------------------------

def test_disparity_is_zero_for_identical_groups():
    m = np.array([1.0, 2.0, 1.0, 2.0])
    g = np.array([0, 0, 1, 1])
    assert disparity(m, g) == pytest.approx(0.0)


def test_disparity_sign_follows_focal_minus_reference():
    m = np.array([0.0, 0.0, 1.0, 1.0])
    g = np.array([0, 0, 1, 1])
    assert disparity(m, g, focal=1, reference=0) == pytest.approx(1.0)
    assert disparity(m, g, focal=0, reference=1) == pytest.approx(-1.0)


def test_disparity_rejects_empty_group():
    with pytest.raises(ValueError):
        disparity(np.array([1.0, 2.0]), np.array([0, 0]), focal=1, reference=0)


# --- BSR ---------------------------------------------------------------------

def test_bsr_is_one_when_all_benchmarks_agree():
    assert benchmark_sensitivity_ratio([0.05, 0.05, -0.05]) == pytest.approx(1.0)


def test_bsr_grows_with_disagreement():
    assert benchmark_sensitivity_ratio([0.01, 0.10]) == pytest.approx(10.0)


def test_bsr_ignores_exact_zeros_in_denominator():
    # A benchmark yielding exactly zero should not send BSR to infinity.
    assert np.isfinite(benchmark_sensitivity_ratio([0.0, 0.02, 0.04]))


def test_bsr_is_nan_when_every_estimate_is_zero():
    assert np.isnan(benchmark_sensitivity_ratio([0.0, 0.0]))


# --- sensitivity_report ------------------------------------------------------

def test_report_detects_sign_flip():
    g = np.repeat([0, 1], 50)
    up = np.where(g == 1, 1.0, 0.0)
    down = np.where(g == 1, 0.0, 1.0)
    rep = sensitivity_report({"a": up, "b": down}, g)
    assert rep.sign_flip is True


def _two_benchmarks(d_a, d_b, n=2000, sd=0.1, seed=0):
    rng = np.random.default_rng(seed)
    g = np.repeat([0, 1], n // 2)
    return {"a": d_a * g + rng.normal(0, sd, n), "b": d_b * g + rng.normal(0, sd, n)}, g


def test_direction_is_not_assessed_without_intervals():
    b, g = _two_benchmarks(0.1, 0.11)
    assert sensitivity_report(b, g).direction == "not assessed"


@pytest.mark.parametrize(
    "d_a, d_b, expected",
    [(0.1, 0.2, "positive"), (-0.1, -0.2, "negative"), (0.1, -0.1, "conflict"), (0.0, 0.1, "inconclusive")],
)
def test_direction(d_a, d_b, expected):
    b, g = _two_benchmarks(d_a, d_b)
    rep = sensitivity_report(b, g, n_boot=300)
    assert rep.direction == expected
    assert rep.range == pytest.approx(rep.hi - rep.lo)


def test_bsr_is_withheld_when_an_estimate_is_indistinguishable_from_zero():
    b, g = _two_benchmarks(0.0, 0.1)
    assert np.isfinite(sensitivity_report(b, g).bsr)
    assert np.isnan(sensitivity_report(b, g, n_boot=300).bsr)


def test_envelope_spans_every_interval_and_contrast_is_signed():
    b, g = _two_benchmarks(0.1, 0.2)
    rep = sensitivity_report(b, g, n_boot=300)
    assert rep.envelope == (rep.intervals["a"][0], rep.intervals["b"][1])
    lo, hi = rep.contrasts[("a", "b")]
    assert lo < -0.1 < hi < 0


def test_iid_bootstrap_matches_the_textbook_standard_error():
    b, g = _two_benchmarks(0.1, 0.2, n=4000, sd=0.1)
    lo, hi = sensitivity_report(b, g, n_boot=2000).intervals["a"]
    expected = 2 * 1.96 * 0.1 * np.sqrt(2 / 2000)
    assert hi - lo == pytest.approx(expected, rel=0.1)


def test_clustered_intervals_are_wider_when_errors_are_shared():
    rng = np.random.default_rng(3)
    tract = np.repeat(np.arange(100), 40)
    g = tract % 2
    m = rng.normal(0, 0.1, 100)[tract] + rng.normal(0, 0.1, tract.size)
    width = lambda **k: np.subtract(*sensitivity_report({"a": m}, g, n_boot=500, **k).intervals["a"][::-1])
    assert width(cluster=tract) > 3 * width()


def test_bootstrap_rejects_a_single_cluster():
    b, g = _two_benchmarks(0.1, 0.1)
    with pytest.raises(ValueError):
        sensitivity_report(b, g, n_boot=10, cluster=np.zeros(g.size))


def test_report_requires_a_benchmark():
    with pytest.raises(ValueError):
        sensitivity_report({}, np.array([0, 1]))


# --- conformal coverage ------------------------------------------------------

def test_marginal_coverage_hits_target_on_exchangeable_data():
    rng = np.random.default_rng(0)
    y = rng.normal(size=8000)
    pred = np.zeros_like(y)
    q = conformal_halfwidth(y[:4000], pred[:4000], alpha=0.10)
    cov = coverage_by_group(y[4000:], pred[4000:], q, np.zeros(4000))
    assert cov["marginal"] == pytest.approx(0.90, abs=0.02)


def test_conformal_halfwidth_is_conservative_for_tiny_calibration_sets():
    # With n small, ceil((n+1)(1-alpha))/n can exceed 1 and must be clipped.
    q = conformal_halfwidth(np.array([0.0, 1.0]), np.array([0.0, 0.0]), alpha=0.10)
    assert np.isfinite(q) and q >= 1.0


def test_conformal_halfwidth_rejects_empty_calibration():
    with pytest.raises(ValueError):
        conformal_halfwidth(np.array([]), np.array([]))


def test_audit_detects_subgroup_undercoverage():
    rng = np.random.default_rng(1)
    n = 12000
    group = rng.integers(0, 2, n)
    # Group 1 is three times noisier, so a shared interval undercovers it.
    y = rng.normal(0, 1 + 2 * group, n)
    pred = np.zeros_like(y)
    cal, test = slice(0, n // 2), slice(n // 2, None)
    rep = coverage_audit(y[cal], pred[cal], y[test], pred[test], group[test], alpha=0.10)
    assert rep.coverage[0] > rep.coverage[1]
    assert rep.worst_gap < 0
    assert rep.spread > 0.05


def test_audit_reports_no_spread_when_groups_are_alike():
    rng = np.random.default_rng(2)
    n = 12000
    group = rng.integers(0, 2, n)
    y = rng.normal(0, 1, n)
    pred = np.zeros_like(y)
    cal, test = slice(0, n // 2), slice(n // 2, None)
    rep = coverage_audit(y[cal], pred[cal], y[test], pred[test], group[test], alpha=0.10)
    assert rep.spread < 0.05


def _audit_known_noise(shift=0.0, model_sd=(0.0, 0.0), noise=(0.07, 0.13), n=40000, supply=True):
    rng = np.random.default_rng(4)
    g = rng.integers(0, 2, n)
    y = rng.normal(0, np.array(noise)[g])
    pred = shift * g + rng.normal(0, 1, n) * np.array(model_sd)[g]
    h = n // 2
    return coverage_audit(y[:h], pred[:h], y[h:], pred[h:], g[h:],
                          noise_sd=dict(enumerate(noise)) if supply else None)


def test_perfect_model_is_undercovered_by_noise_alone():
    # Regression test: this gap was once documented as evidence of model failure.
    rep = _audit_known_noise()
    assert rep.coverage[1] < 0.86
    assert rep.coverage[1] == pytest.approx(rep.noise_only[1], abs=0.01)
    assert rep.model_sd[1] < 0.02


def test_audit_separates_model_error_from_noise():
    rep = _audit_known_noise(model_sd=(0.05, 0.15))
    assert rep.model_sd[0] == pytest.approx(0.05, abs=0.01)
    assert rep.model_sd[1] == pytest.approx(0.15, abs=0.01)
    assert rep.coverage[1] < rep.noise_only[1] - 0.05


def test_audit_reports_shift_and_recentering():
    rep = _audit_known_noise(shift=-0.2, noise=(0.1, 0.1))
    assert rep.shift[1] == pytest.approx(0.2, abs=0.01)
    assert rep.recentered[1] > rep.coverage[1] + 0.05


def test_audit_does_not_attribute_cause_without_a_noise_estimate():
    rep = _audit_known_noise(supply=False)
    assert rep.model_sd == {} and "cause not identified" in str(rep)


def test_audit_requires_noise_for_every_group():
    z = np.zeros(4)
    with pytest.raises(ValueError):
        coverage_audit(z, z, z, z, np.array([0, 0, 1, 1]), noise_sd={0: 0.1})


def test_repeat_sales_recovers_noise_and_ignores_drift():
    rng = np.random.default_rng(5)
    n = 50000
    t = rng.uniform(0.5, 8, n)
    d = rng.normal(0, np.sqrt(2 * 0.13**2 + 0.004 * t))
    assert repeat_sales_noise_sd(d, t) == pytest.approx(0.13, abs=0.01)


def test_repeat_sales_requires_varying_gaps():
    with pytest.raises(ValueError):
        repeat_sales_noise_sd(np.ones(5), np.ones(5))


def test_log_contrast_between_benchmarks_does_not_depend_on_the_model():
    # D(b1) - D(b2) = group gap in log(b2 / b1). The prediction cancels.
    rng = np.random.default_rng(6)
    n = 1000
    g = rng.integers(0, 2, n)
    log_sale, log_assessed = rng.normal(12, 1, n), rng.normal(12, 1, n)
    expected = disparity(log_assessed - log_sale, g)
    for pred in (np.zeros(n), rng.normal(12, 2, n) + g):
        rep = sensitivity_report({"s": pred - log_sale, "a": pred - log_assessed}, g)
        assert rep.estimates["s"] - rep.estimates["a"] == pytest.approx(expected)


def test_impossible_noise_estimate_is_flagged_not_read_as_a_perfect_model():
    rng = np.random.default_rng(7)
    y, z, g = rng.normal(0, 0.1, 2000), np.zeros(2000), np.repeat([0, 1], 1000)
    rep = coverage_audit(y, z, y, z, g, noise_sd={0: 0.3, 1: 0.05})
    assert np.isnan(rep.model_sd[0]) and rep.model_sd[1] > 0
