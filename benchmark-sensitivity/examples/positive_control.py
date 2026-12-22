"""Positive control: inject a known bias against group B and see what is reported.

What the sweep shows:

* The range does not move. It is fixed by the benchmarks, not the model.
* The BSR rises, falls, and is near 1 when the two benchmarks have equal size and
  opposite sign. It cannot tell real bias from artifact.
* The direction label is right only once the bias exceeds what the benchmark lag
  can offset. Below that it reports conflict or inconclusive.

Run: python examples/positive_control.py
"""

import numpy as np

from bsr import benchmark_sensitivity_ratio, disparity, sensitivity_report

SEED = 20260905
BIAS_LEVELS = np.linspace(0.0, 0.30, 13)


def simulate(n=4000, seed=SEED):
    """Same DGP as synthetic_demo.py, also returning true value."""
    rng = np.random.default_rng(seed)
    group = rng.integers(0, 2, n)
    sqft = rng.normal(1650 - 180 * group, 320, n).clip(600)
    age = rng.normal(48 + 14 * group, 18, n).clip(1)
    quality = rng.normal(-0.35 * group, 1.0, n)
    true_value = np.exp(4.9 + 0.62 * np.log(sqft) - 0.004 * age + 0.11 * quality) * 1000
    sale_price = true_value * np.exp(rng.normal(0, 0.07 + 0.06 * group, n))
    assessed = true_value * np.exp(-0.11 - 0.09 * group + rng.normal(0, 0.05, n))
    return group, sqft, age, sale_price, assessed, true_value


def fit_avm(sqft, age, sale_price, train):
    """OLS on log price. Sees size and age; cannot see quality."""
    X = np.column_stack([np.ones(sqft.size), np.log(sqft), age])
    beta, *_ = np.linalg.lstsq(X[train], np.log(sale_price[train]), rcond=None)
    return np.exp(X @ beta)


def main():
    group, sqft, age, sale_price, assessed, true_value = simulate()
    n = group.size
    held = slice(n // 2, None)
    g = group[held]
    base = np.log(fit_avm(sqft, age, sale_price, slice(0, n // 2)))

    print("Disparities are B minus A in log points, on held-out homes.")
    print(f"{'bias':>6} {'truth':>8} {'sale':>8} {'assessed':>9} {'range':>7} {'raw BSR':>8}  direction")
    for bias in BIAS_LEVELS:
        pred = base - bias * group
        rep = sensitivity_report(
            {"sale": (pred - np.log(sale_price))[held], "assessed": (pred - np.log(assessed))[held]},
            g, n_boot=1000,
        )
        truth = disparity((pred - np.log(true_value))[held], g)
        bsr = benchmark_sensitivity_ratio(rep.estimates.values())
        print(f"{bias:>6.1%} {truth:>+8.3f} {rep.estimates['sale']:>+8.3f} "
              f"{rep.estimates['assessed']:>+9.3f} {rep.range:>7.3f} {bsr:>8.2f}  {rep.direction}")


if __name__ == "__main__":
    main()
