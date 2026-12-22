# DRAFT: Analysis plan for Paper 2 (benchmark choice in AVM audits, Cook County)

**Status: DRAFT, 2026-12-22. Not in effect.** Items marked **[DECIDE]** are open. Date and
commit the final version before computing any group difference on real sales. This plan is
separate from `ANALYSIS-PLAN.md`, which governs the affordability work.

## 1. Question

When a valuation model is audited for group disparity, how often does the choice of
benchmark change the size or direction of the answer, and can the auditor tell?

Not claimed: that any benchmark is true value, that any gap is discrimination, or that proxy
labels distorting fairness metrics is a new idea. It is established (e.g. arXiv 1912.05511,
2003.07621). The candidate contribution is measuring how large the problem is on real sales
and models, and stating what an audit can resolve.

## 2. What has already been seen

File: Cook County Assessor (CCAO) 2025 model training data, `training_data.parquet`, from the
public links in the `ccao-data/model-res-avm` README. Seen on 2026-12-22: column names,
missing-value rates, row counts by sale year and region, repeat-sale counts, and countywide
medians of sale price and assessed value. **No group comparison was computed.**

- 409,034 parcel-sales, 384,706 after dropping sales CCAO flags as outliers; 2016 to 2024
- 64,710 parcels with two or more such sales; 1,339 census tracts
- Countywide median assessed value is about a tenth of median sale price, consistent with
  assessment at 10% of market value. Confirm the ratio by property class before use.

The file holds buyer and seller names and street addresses. Drop those columns on load. Never
commit the file.

## 3. An identity that shapes the design

With log errors, `D(b) = mean_B[log p - log b] - mean_A[log p - log b]`. For two benchmarks on
the same homes,

    D(b1) - D(b2) = mean_B[log(b2/b1)] - mean_A[log(b2/b1)]

The prediction `p` cancels. So:

- The gap between benchmarks is the same for every model. Adding models does **not** replicate
  it, and it must not be presented as a finding about models.
- It acts as a resolution limit. If one model's estimates under two benchmarks straddle zero,
  its disparity is smaller than the gap and the class cannot settle the direction.
- What differs by model is whether its disparity is large enough to clear that limit.

This holds only in logs, on a common sample. It is simple algebra; check whether it has been
stated before in this setting before calling it a contribution.

## 4. Estimands

1. **Primary A:** the group gap in `log(b2/b1)` for each benchmark pair, in log points.
2. **Primary B:** for each model, `D(b)` under each benchmark and the direction label
   (`positive`, `negative`, `conflict`, `inconclusive`) from `bsr.sensitivity_report`.
3. **Secondary:** for each group, residual shift, repeat-sales noise sd, and model error sd
   from `bsr.coverage_audit`. BSR appears in an appendix only.

**Groups (decided 2026-12-22: race, then income).**

- **Primary:** tract share Black and tract share Hispanic (ACS table B03002), as two separate
  analyses. Each compares sales in the top and bottom quartile of tracts.
- **Secondary:** tract median household income, same quartile design, labeled secondary
  everywhere it appears.
- Quartiles are cut over tracts, separately in the development and confirmation test periods.
- The file already links each sale to a tract and an ACS 5-year vintage: the sale year for 2016
  to 2023, and 2023 for 2024 sales. Join race on those same two fields, because tract
  boundaries changed in 2020 and a single vintage would mismatch part of the sample.
- The file has ACS income but no race. These are neighborhood measures and say nothing about an
  individual owner.

**[DECIDE] Smallest gap that matters.** Recommended: 0.02 log points (about 2% of value).

## 5. Benchmarks

| Benchmark | Definition | Known problem |
|---|---|---|
| Sale price | Recorded price of the test sale | Models are trained on sales, so bias in sales is invisible to it |
| Assessed value | Value in force **before** the sale, rescaled to market value | After the 2021 to 2023 reassessments it comes from an AVM trained on sales |
| Repeat sale | Same parcel's previous sale, moved forward with a price index | Resold homes are not typical; renovations; depends on the index |

These are not independent. The paper says so and shows results by reassessment era.

- All benchmarks are compared on the **same homes** (those with all three). Report sale price
  and assessed value on the full sample too, to show what the restriction changes.
- **[DECIDE] Index.** Recommended: one index per region (City, North, South), estimated without
  test-period homes' own pairs. A tract-group index would absorb the difference being studied.
- Exclude repeat pairs less than one year apart and those with a recorded renovation between.

## 6. Models

1. Linear regression on log price
2. LightGBM on the same features
3. CCAO's published model, if its predictions can be reproduced from the public code. If not by
   Feb 15, report two models. Do not substitute assessed values and call them model output.

No race variable enters any model.

## 7. Sample, splits, inference

- Drop CCAO-flagged outliers, multi-card and prorated parcels. Report counts at each step, and
  repeat the main table with flagged outliers kept, since a filter could differ by group.
- **Development:** train on 2016 to 2019, test on 2020 to 2021. Anything may be tried here;
  all of it is exploratory.
- **Confirmation:** freeze code, then train on 2016 to 2022 and test on 2023 to 2024. Run once.
- Intervals: bootstrap resampling whole tracts, 2,000 draws, 95%. Predictions are held fixed;
  as a check, refit the models on 50 tract resamples and compare widths.
- Two primary group variables: use 97.5% intervals for the primary labels.

## 8. Controls with known answers

1. **Injected bias on real data:** shift predictions in focal tracts by 0, 2, 5, 10 and 20 log
   points. Estimates must move by exactly that amount; record where the label changes.
2. **Placebo groups:** shuffle tract labels 500 times. The share of non-`inconclusive` labels
   should be at or below the nominal error rate.
3. **Synthetic:** `examples/stress_test.py`.

## 9. What would count as a result

Fixed now, so that either answer is reportable:

- **Benchmark choice matters:** some pair's gap is at least the smallest gap that matters, with
  an interval excluding zero, and at least one model's label is `conflict` or `inconclusive`
  although a single-benchmark audit would have stated a direction.
- **It does not matter much:** every pair's interval lies inside plus or minus that threshold.
- **Otherwise:** undetermined, reported as such.

## 10. Not covered

One county. Homes that sold, which are not all homes. Tract-level groups. No second site unless
recorded sale prices for one are in hand by 2027-03-15.

## 11. Before this is committed

- [ ] Settle the **[DECIDE]** items, ideally with a mentor
- [ ] Read arXiv 2611.11783 and 2611.27009 (both use Cook County) and write one paragraph each
      on how this differs
- [ ] Search for prior statements of the identity in section 3
- [ ] Confirm which year's assessment each value column holds and when it took effect
- [ ] Confirm the data licence and terms
