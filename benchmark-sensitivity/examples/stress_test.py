"""What the diagnostics report when the right answer is known.

Each scenario changes one thing in the synthetic county from synthetic_demo.py
and compares the diagnostics with the model's disparity against true value,
which only a simulation can see. Errors are in logs.

Run: PYTHONPATH=. python examples/stress_test.py --n-seeds 200
"""

import argparse
from collections import Counter

import numpy as np

from bsr import benchmark_sensitivity_ratio, coverage_audit, disparity, sensitivity_report

SEED = 20260905


def run_one(seed, lag=0.09, extra_noise=0.06, perfect=False, bias=0.0, n=4000, n_boot=200):
    """One draw. ``lag`` is how much further group B's assessments trail value."""
    rng = np.random.default_rng(seed)
    group = rng.integers(0, 2, n)
    sqft = rng.normal(1650 - 180 * group, 320, n).clip(600)
    age = rng.normal(48 + 14 * group, 18, n).clip(1)
    quality = rng.normal(-0.35 * group, 1.0, n)  # unobserved by the modeler
    value = np.log(1000) + 4.9 + 0.62 * np.log(sqft) - 0.004 * age + 0.11 * quality
    noise = {0: 0.07, 1: 0.07 + extra_noise}
    sale = value + rng.normal(0, 0.07 + extra_noise * group)
    assessed = value - 0.11 - lag * group + rng.normal(0, 0.05, n)

    train, cal, test = slice(0, n // 2), slice(n // 2, 3 * n // 4), slice(3 * n // 4, None)
    if perfect:
        pred = value.copy()
    else:
        X = np.column_stack([np.ones(n), np.log(sqft), age])
        beta, *_ = np.linalg.lstsq(X[train], sale[train], rcond=None)
        pred = X @ beta
    pred = pred - bias * group

    # Held-out rows only: the model was fitted on the training half's sales.
    held = slice(n // 2, None)
    g = group[held]
    rep = sensitivity_report(
        {"sale": (pred - sale)[held], "assessed": (pred - assessed)[held]}, g, n_boot=n_boot, seed=seed
    )
    audit = coverage_audit(sale[cal], pred[cal], sale[test], pred[test], group[test], noise_sd=noise)
    return {
        "truth": disparity((pred - value)[held], g),
        "sale": rep.estimates["sale"],
        "assessed": rep.estimates["assessed"],
        "range": rep.range,
        "bsr": benchmark_sensitivity_ratio(rep.estimates.values()),
        "bsr_withheld": np.isnan(rep.bsr),
        "direction": rep.direction,
        "cov": (audit.coverage[0], audit.coverage[1]),
        "model_sd": (audit.model_sd[0], audit.model_sd[1]),
    }


SCENARIOS = [
    ("baseline", {}),
    ("perfect model", {"perfect": True}),
    ("perfect, equal noise", {"perfect": True, "extra_noise": 0.0}),
    ("perfect, no extra lag", {"perfect": True, "lag": 0.0}),
    ("equal noise", {"extra_noise": 0.0}),
    *[(f"lag {x:.2f}", {"lag": x}) for x in (0.0, 0.03, 0.06, 0.15)],
    *[(f"bias {x:.2f}", {"bias": x}) for x in (0.03, 0.05, 0.10, 0.20)],
]


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--n-seeds", type=int, default=200)
    args = parser.parse_args()

    print(f"Medians over {args.n_seeds} draws. Disparities are B minus A, in log points.")
    print("Coverage target 90%. Direction counts are % of draws: positive/negative/conflict/inconclusive.\n")
    print(f"{'scenario':<22} {'truth':>7} {'sale':>7} {'assess':>7} {'range':>6} "
          f"{'raw BSR':>8} {'BSR n/a':>7}  {'direction':<13} {'cov A/B':<10} {'model sd A/B'}")
    for name, kwargs in SCENARIOS:
        rows = [run_one(SEED + i, **kwargs) for i in range(args.n_seeds)]
        med = lambda k: np.median([r[k] for r in rows], axis=0)
        count = Counter(r["direction"] for r in rows)
        share = "/".join(f"{100 * count[k] / len(rows):.0f}" for k in ("positive", "negative", "conflict", "inconclusive"))
        withheld = np.mean([r["bsr_withheld"] for r in rows])
        cov, sd = med("cov"), med("model_sd")
        print(f"{name:<22} {med('truth'):>+7.3f} {med('sale'):>+7.3f} {med('assessed'):>+7.3f} "
              f"{med('range'):>6.3f} {med('bsr'):>8.2f} {withheld:>7.0%}  {share:<13} "
              f"{100 * cov[0]:.0f}/{100 * cov[1]:.0f}{'':<5} {sd[0]:.3f}/{sd[1]:.3f}")


if __name__ == "__main__":
    main()
