"""Demonstration: one model, two benchmarks, and a coverage gap with two causes.

Both groups share one valuation function, so nothing in the data-generating
process misprices a group. Group B differs in observable characteristics, in
unobserved quality, in sale noise (thinner markets), and in how far assessed
values lag. The lag is typed into ``simulate``, so the size of the disagreement
between benchmarks is an ASSUMPTION of this demo, not a finding.

The fitted model does have a disparity against true value: it cannot see quality,
which is lower on average in group B. See stress_test.py for controls.

Run: python examples/synthetic_demo.py
"""

import numpy as np

from bsr import coverage_audit, sensitivity_report

SEED = 20260905


def simulate(n=4000, seed=SEED):
    """Synthetic county with zero true disparity by construction."""
    rng = np.random.default_rng(seed)

    group = rng.integers(0, 2, n)
    sqft = rng.normal(1650 - 180 * group, 320, n).clip(600)
    age = rng.normal(48 + 14 * group, 18, n).clip(1)
    quality = rng.normal(-0.35 * group, 1.0, n)  # unobserved by the modeler

    # Same valuation function for both groups. No discrimination in the DGP.
    true_value = np.exp(4.9 + 0.62 * np.log(sqft) - 0.004 * age + 0.11 * quality) * 1000

    # Sales are unbiased but noisier in the thinner group-B market.
    sale_price = true_value * np.exp(rng.normal(0, 0.07 + 0.06 * group, n))

    # Assessed values lag the market, and lag further in group B. An
    # administrative fact, not valuation discrimination.
    assessed = true_value * np.exp(-0.11 - 0.09 * group + rng.normal(0, 0.05, n))

    return group, sqft, age, sale_price, assessed


def fit_avm(sqft, age, sale_price, train):
    """OLS on log price. Sees size and age; cannot see quality."""
    X = np.column_stack([np.ones(sqft.size), np.log(sqft), age])
    beta, *_ = np.linalg.lstsq(X[train], np.log(sale_price[train]), rcond=None)
    return np.exp(X @ beta)


def main():
    group, sqft, age, sale_price, assessed = simulate()
    n = group.size
    train = slice(0, n // 2)
    cal = slice(n // 2, n // 2 + n // 4)
    test = slice(n // 2 + n // 4, None)
    held = slice(n // 2, None)

    log_pred = np.log(fit_avm(sqft, age, sale_price, train))
    log_sale, log_assessed = np.log(sale_price), np.log(assessed)

    print("DISPARITY BY BENCHMARK (log points, B minus A, held-out homes)")
    print(sensitivity_report(
        {"sale price": (log_pred - log_sale)[held], "assessed value": (log_pred - log_assessed)[held]},
        group[held], n_boot=1000,
    ))
    print()
    print("  The range here comes from the 0.09 assessment lag set in simulate().")
    print()

    def audit(noise_sd=None):
        return coverage_audit(log_sale[cal], log_pred[cal], log_sale[test], log_pred[test],
                              group[test], alpha=0.10, noise_sd=noise_sd)

    print("COVERAGE AUDIT, sale prices only")
    print(audit())
    print()
    print("COVERAGE AUDIT, sale noise known (0.07 in A, 0.13 in B)")
    print(audit({0: 0.07, 1: 0.13}))
    print()
    print("  Group B is undercovered, but model error is about the same in both groups.")
    print("  The gap comes from noisier sales, not from a worse model.")


if __name__ == "__main__":
    main()
