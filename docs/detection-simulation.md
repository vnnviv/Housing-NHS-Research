# What size of disparity could the audit detect? (2026-12-23)

**Made-up groups only.** No gap between the real tract groups was computed or seen. Development
period, 2020-21: 91,802 test sales in 1,298 tracts. Code: `analysis/detection_simulation.py`.
Full output: `docs/detection-simulation-results.json`. All sizes are in log points (0.05 is about 5%).

## Answer

- **The audit finds a Black-White gap reliably only when it is about 0.07 to 0.10.** "Reliably" means
  80% of the time, without treating ordinary neighborhood differences as a finding.
- **A 0.02 gap, the plan's threshold, would usually be missed.** It is found 6% to 16% of the time for
  LightGBM against sale price and for the sale-versus-assessed gap.
- **The plan's intervals raise far too many false alarms.** Resampling larger areas helps but does not
  fix it. Comparison with turned maps comes close.
- **More sales in Cook County would not help. More counties would.**

## 1. Real model errors, made-up maps

The demographic map is turned so that it no longer matches the real neighborhoods, and a gap of
known size is added. 1,000 maps set the size needed to stand out. A second 1,000 measure power.

| Quantity | Black v White: stands out | Found 80% | Hispanic v White: stands out | Found 80% |
|---|---|---|---|---|
| Sale versus assessed | 0.056 | 0.083 | 0.081 | 0.128 |
| LightGBM against sale price | 0.053 | 0.069 | 0.052 | 0.079 |
| LightGBM against assessed value | 0.065 | 0.102 | 0.130 | 0.198 |
| LightGBM, both benchmarks must agree | | 0.102 | | 0.198 |
| Linear against sale price | 0.074 | 0.113 | 0.122 | 0.178 |
| Linear against assessed value | 0.106 | 0.156 | 0.206 | 0.309 |

Asking both benchmarks to agree raises LightGBM's detectable gap from 0.069 to 0.102 (Black versus
White) and from 0.079 to 0.198 (Hispanic versus White). That is the price of not knowing which
benchmark is right.

## 2. Made-up errors with a known answer

Here the errors are also made up, from a spatial model fitted without any group. The true gap is zero,
so every detection is a false alarm. The target is 2.5%. Ranges cover two quantities and both
group comparisons, over 16 made-up maps with 300 sets of errors each.

| Method | False alarms | Gap found 80% |
|---|---|---|
| Resampling tracts (the draft plan) | 43% to 46% | not meaningful |
| Resampling larger areas | 23% to 29% | not meaningful |
| Comparison with turned maps | 5% to 6% | 0.075 to 0.100 |

Turned maps still run at about twice the target, so state their error rate instead of calling
them exact. These sizes are a little larger than most of those in part 1, so quote the two parts as a range.

## 3. What would improve it

From the same spatial model, for LightGBM against sale price, Black versus White:

| Change | Gap found 80% |
|---|---|
| Now | 0.093 |
| Unlimited sales in the same tracts | 0.092 |
| Three counties like this one | 0.053 |
| Eight counties like this one | 0.033 |
| A statement about these tracts only | 0.009 |

The county figures assume each county is as informative as Cook, which has unusually many tracts
in each group. Expect less from real ones.

The last row answers a different question. If the paper only describes these neighborhoods in these
years, neighborhood differences are part of the answer and not noise. The audit can then resolve
gaps near 0.01. It cannot say the gap is larger than any similar set of neighborhoods would show, so it
cannot tie the gap to race. **Choose between the two before the plan is committed.**

## Suggested changes to the plan (not made)

1. State which of the two questions the paper asks.
2. If it is about race, use turned maps as the main test and larger-area intervals as a check.
3. Keep 0.02 as the gap that matters, and report the chance of detecting it.
4. Report "not detected" with the detectable size beside it, never as "no disparity".

## Limits

- One county and one period. The confirmation period was not touched.
- Turned maps resemble one another, so 1,000 of them hold much less than 1,000 independent answers.
- The spatial model is too kind. On real errors, tract intervals excluded zero for 68% of turned maps
  and larger-area intervals for 32% (draft plan, section 12), against 43% to 45% and 23% here for the same gap.
- Predictions are held fixed. Refitting widened the spread by up to 5% for LightGBM and 35% to 40% for
  the linear model, so the linear sizes are too small.
- The "these tracts only" row treats sales in a tract as independent of each other.
