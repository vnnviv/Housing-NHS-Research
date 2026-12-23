# Benchmark sensitivity

Diagnostics for disparity estimates that depend on a benchmark nobody can observe.

---

## The problem

There is no observable "true" value of a home. Every candidate benchmark is contested:

- **Sale price as truth:** sale prices themselves embed discrimination, so you measure deviation from an already-biased yardstick.
- **Appraised value as truth:** same problem, and appraisal bias is often the thing under investigation.
- **A model's own residuals:** now you are comparing someone else's model to yours, and any disparity may be your misspecification.

Each of those choices is individually defensible. Papers make all of them. The question this repository asks is what happens when you make all of them **on the same data**.

## What to report

For a disparity `D(b)` measured against each benchmark `b` in a class `B`:

1. **Every `D(b)`, with an interval.** Cluster by neighborhood.
2. **The range**, `max D(b) - min D(b)`, in the units of the disparity.
3. **The envelope**, the union of the intervals.
4. **The direction**, only if every interval is on the same side of zero. Otherwise `conflict` or `inconclusive`.

Include only reference standards that are not transformations of one another (see `FINDINGS.md`, 2026-09-08), and use log errors. The mean of `pred / sale - 1` is pushed upward by noise in `sale`, so unequal noise alone creates a disparity.

**In logs, the difference between two benchmarks does not depend on the model.** The prediction cancels, leaving the group gap in `log(b2 / b1)`. The range is therefore a limit on what an audit with those benchmarks can resolve, not a score for a model. This is simple algebra: for sale price and assessed value it is the published gap in log assessment ratios (Avenancio-León and Howard, 2022).

### Why the ratio is not the headline

The Benchmark Sensitivity Ratio, `max |D(b)| / min |D(b)|`, gave this package its name. It is still computed, as a secondary figure, but it is not a robustness measure:

- It diverges as any estimate nears zero, so a perfect model scores worse than a biased one.
- It rises and falls as real bias grows, and equals 1 when two benchmarks give equal and opposite answers.

With intervals available it is withheld whenever an estimate cannot be told apart from zero.

## Coverage auditing

Split conformal prediction gives intervals with a guaranteed *marginal* coverage rate. The audit checks the rate within each subgroup.

**A coverage gap does not show that the model failed.** A group whose sale prices are noisier is undercovered even by a perfect model. The audit is also not benchmark-free: its reference is sale price.

- Sale prices alone separate a systematic **shift** from **scatter**.
- Splitting scatter into **model error** and **sale noise** needs an outside noise estimate. `repeat_sales_noise_sd` gets one from homes that sold twice. Pass it as `noise_sd` and compare `model_sd` across groups, not coverage.

## Controls with known answers

`examples/stress_test.py`, medians over 200 draws. Disparities are group B minus group A in log points; "truth" is measured against true value, which only a simulation can see.

| Scenario | Truth | Sale | Assessed | Range | Raw BSR | Usual direction label | Coverage A / B | Model error sd A / B |
|---|---|---|---|---|---|---|---|---|
| Baseline | +0.031 | +0.032 | +0.121 | 0.089 | 3.80 | positive (100%) | 94 / 86 | 0.110 / 0.110 |
| Perfect model | 0.000 | +0.001 | +0.090 | 0.089 | 26.99 | inconclusive (93%) | 99 / 82 | 0.003 / 0.000 |
| Equal sale noise | +0.031 | +0.032 | +0.121 | 0.090 | 3.83 | positive (100%) | 90 / 90 | 0.110 / 0.110 |
| No extra assessment lag | +0.031 | +0.032 | +0.031 | 0.003 | 1.12 | positive (100%) | 94 / 86 | 0.110 / 0.110 |
| 5% bias injected | -0.019 | -0.018 | +0.071 | 0.089 | 3.93 | conflict (76%) | 95 / 85 | 0.110 / 0.110 |
| 20% bias injected | -0.169 | -0.168 | -0.079 | 0.089 | 2.13 | negative (100%) | 99 / 81 | 0.110 / 0.110 |

- **The size of the range is an input, not a result.** It equals the 0.09 assessment lag typed into the simulation. Whether real benchmarks disagree this much can only be learned from real data.
- The baseline model has a real disparity of about 3% against true value, because it cannot see quality, which differs by group. Earlier versions said the true disparity was zero. That is true of the process that generates values, not of the fitted model.
- The model error figures use the true noise level. On real data it has to be estimated.

## Usage

```python
import numpy as np
from bsr import coverage_audit, repeat_sales_noise_sd, sensitivity_report

report = sensitivity_report(
    {
        "sale price":     np.log(pred) - np.log(sale_price),
        "assessed value": np.log(pred) - np.log(assessed),
    },
    group, focal=1, reference=0,
    cluster=tract, n_boot=2000,
)
print(report)
report.range, report.envelope, report.direction

noise = {g: repeat_sales_noise_sd(log_change[pair_group == g], years[pair_group == g]) for g in (0, 1)}
audit = coverage_audit(
    log_sale_cal, log_pred_cal,       # calibration split
    log_sale_test, log_pred_test,     # evaluation split
    group_test, alpha=0.10, noise_sd=noise,
)
print(audit)
audit.shift, audit.model_sd
```

Intervals hold the predictions fixed, so they leave out uncertainty from refitting the model.

## Install

```bash
git clone https://github.com/vnnviv/Housing-NHS-Research.git
cd Housing-NHS-Research/benchmark-sensitivity
pip install -e .
python examples/synthetic_demo.py
python examples/stress_test.py
pytest
```

Requires Python 3.9+ and NumPy. `pytest` for the test suite.

## Applying this to real data

See the draft plan, [`docs/paper2-analysis-plan-DRAFT.md`](../docs/paper2-analysis-plan-DRAFT.md).

## Background

- Simonsohn, Simmons & Nelson: specification curve analysis, the general form of reporting every defensible estimate.
- Manski, *Identification for Prediction and Decision*; Molinari, *Econometrics with Partial Identification*: reporting the range of estimates consistent with any benchmark in a class.
- The conformal equalized-coverage literature (2024–), on subgroup coverage guarantees and their cost.

## Status

Early. The API is not stable. Version 0.2.0 removed `SensitivityReport.robust`; use `direction`. The synthetic results are reproducible; on real parcel data the package has been run only with placebo group labels ([`analysis/avm_audit.py`](../analysis/avm_audit.py)).

## License

MIT. See [LICENSE](../LICENSE).
