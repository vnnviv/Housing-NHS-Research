# DRAFT: Analysis plan for Paper 2 (benchmark choice in AVM audits, Cook County)

**Status: DRAFT, 2026-12-23. Not in effect.** Some design choices are open again. Text marked
**PROPOSED** is a suggestion for Vivian and a mentor to accept, change or reject; section 14 lists every one.
On 2026-12-23 the assessed value moved to two tax years before the sale and the model verdicts became the headline
(section 13). Section 12 records the blinded trial runs, including a **problem found later that day:
the intervals do not allow for neighborhoods clustering together**. Section 11 lists what is left. Date and commit the final version
before computing any group difference on real sales. This plan is separate from `ANALYSIS-PLAN.md`, which governs the affordability work.

## 1. Question

When a valuation model is audited for group disparity, how often does the choice of
benchmark change the size or direction of the answer, and can the auditor tell?

Not claimed: that any benchmark is true value, that any gap is discrimination, or that proxy
labels distorting fairness metrics is a new idea. It is established (e.g. arXiv 1912.05511,
2003.07621). The candidate contribution is measuring how large the problem is on real sales
and models, and stating what an audit can resolve.

**PROPOSED, open: which claim the paper makes.** Two are possible, and they need different tests.

- **Race claim (proposed as the main question).** Is the gap between majority-Black (or
  majority-Hispanic) and majority-White tracts larger than similar clusters of neighborhoods would show
  anyway? Tested with turned maps (section 7). Reliable only for gaps of about 0.07 to 0.10.
- **Description (proposed to sit beside it).** How large is the gap between these tracts in these years?
  This can resolve about 0.01 but cannot tie the gap to race.

Passing the race test would show that the gap follows the racial map more closely than chance
clustering would. It would not show discrimination or a cause. If description is chosen as the main
question instead, turned maps become a check and every result is worded "for these neighborhoods".

## 2. What has already been seen

File: Cook County Assessor (CCAO) 2025 model training data, `training_data.parquet`, from the
public links in the `ccao-data/model-res-avm` README. Seen on 2026-12-22: column names,
missing-value rates, row counts by sale year and region, repeat-sale counts, and countywide
medians of sale price and assessed value. Later that day, sales were also counted by tract
racial majority and income quartile, without reading any price or value. **No group comparison was computed.**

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

This holds only in logs, on a common sample. **It is not a contribution by itself.** For sale
price against assessed value, the right-hand side is the group gap in the log assessment ratio,
which Avenancio-León and Howard (2022) already define and estimate. See section 13.

## 4. Estimands

1. **Headline: the audit verdict.** For each model, `D(b)` against sale price and against assessed
   value on every test sale, whether the verdict changes between them, and the unresolved range
   (section 9). The direction label (`positive`, `negative`, `conflict`, `inconclusive`) comes from
   `bsr.sensitivity_report`.
2. **Replication: the assessment gap.** The group gap in `log(assessed / sale)`, in log points, on
   the same sales. Avenancio-León and Howard (2022) define and estimate it, so it is an input to
   the headline, not a new finding (section 13).
3. **Secondary:** the same with the repeat-sale benchmark added, on resold homes only; income
   groups; and coverage and residual shift by group. BSR appears in an appendix only. **PROPOSED:** move repeat sales to the
   appendix too, because of the resale problem in section 12.

**Groups (decided 2026-12-22: race, then income).**

- **Primary:** two separate comparisons with one shared reference group, using tract shares from
  ACS table B03002: majority-Black versus majority-White tracts, and majority-Hispanic versus
  majority-White tracts. Black and White mean non-Hispanic. Majority means over 50%.
- **PROPOSED: income as a control, not a separate comparison.** Report each racial gap twice, without
  and with tract median household income, and show both even if the gap disappears. A gap that
  shrinks is described as "shared with income", since income may itself reflect past discrimination. This
  would replace the next bullet. Not built yet.
- **Never control for the sale price of the home itself.** Sale price is a noisy measure of value, so
  that control creates a gap when one group's homes are cheaper. In made-up homes with no gap in
  valuation it produced one of -0.07.
- **Secondary:** top versus bottom quartile of tracts by median household income, labeled
  secondary everywhere it appears. Income and race overlap (Spearman -0.58 between tract Black
  share and income), so the two sets of results are not independent.
- Tracts with no majority are left out of the primary comparison and reported as their own row.
- **Sensitivity:** continuous tract shares in one regression, and a 70% cutoff.
- **Why not quartiles of each share** (the first draft): most tracts in the lowest Hispanic
  quartile are majority-Black (199 of 324 in 2020-21), so "more versus less Hispanic" would
  largely compare Hispanic with Black neighborhoods. Changed 2026-12-22 on group composition
  alone, before any price or value was compared by group.
- The file links each sale to a tract and an ACS 5-year vintage: the sale year for 2016 to 2023,
  and 2023 for 2024 sales. Race joins on those same two fields, because tract boundaries changed
  in 2020. Data: `analysis/data/cook_tract_race.csv`, vintages 2020 to 2023, which cover the test
  periods. A tract seen in two years of a test period takes its average share.
- These are neighborhood measures and say nothing about an individual owner.

Sales available after the section 7 filters. "Repeat" means an earlier sale at least
two years before, as the plan requires. Counts are from `analysis/avm_audit.py`, updated 2026-12-23.

| Tract group | 2020-21 tracts | Sales | Repeat | 2023-24 tracts | Sales | Repeat |
|---|---|---|---|---|---|---|
| Majority Black | 341 | 21,266 | 2,864 | 340 | 18,034 | 3,511 |
| Majority Hispanic | 222 | 11,457 | 1,385 | 235 | 9,303 | 1,655 |
| Majority White | 540 | 47,088 | 6,123 | 517 | 30,845 | 6,437 |
| No majority | 195 | 11,991 | 1,555 | 207 | 9,029 | 1,761 |

Every sale matched a tract. The file starts in 2016, so repeat pairs span at most nine years.

**Smallest gap that matters (decided 2026-12-22):** 0.02 log points, about 2% of value. A
judgment, not a standard taken from the literature. Report results at 0.01 and 0.05 beside it.

## 5. Benchmarks

| Benchmark | Definition | Known problem |
|---|---|---|
| Sale price | Recorded price of the test sale | Models are trained on sales, so bias in sales is invisible to it |
| Assessed value | Final value from two tax years before the sale, rescaled to market value | After the 2021 to 2023 reassessments it comes from an AVM trained on sales |
| Repeat sale (secondary) | Same parcel's previous sale, moved forward with a price index | Resold homes are not typical; renovations; depends on the index |

These are not independent. The paper says so and shows results by reassessment era.

- **Two primary benchmarks (decided 2026-12-22, after the blinded trial).** Sale price and
  assessed value are compared on all test sales. Repeat sales are secondary because quick
  resales distort them (section 12). The secondary analysis compares all three benchmarks on the
  **same** resold homes.
- **Index (decided 2026-12-22):** one per region (City, North, South), cross-fitted in
  five folds of parcels so a home's own pairs never enter its index. (The first wording left out
  every test-period home, which would leave no pairs ending in the test period.) A tract-group index would absorb the difference being studied.
  This choice has a cost: if prices in one group's neighborhoods grew faster than the region,
  that growth appears as a gap between the repeat-sale and sale-price benchmarks. Always report
  the version with a separate index per tract group beside it. The distance between the two
  shows how much of the gap is neighborhood growth.
- **Assessed value (changed 2026-12-23)** is `meta_2yr_pri_board_tot`, the final value from two tax
  years before the sale. The one-year value was often not final when the home sold (section 13); it
  stays as a sensitivity. Checked: the two-year column equals the actual value from two years
  earlier in every one of 13,987 parcel-years that could be compared. It is the value **after appeals**, so it mixes the assessor's estimate
  with who appealed. The common 10% assessment level cancels in a log group difference.
- **The age of that value differs by region.** Regions are reassessed every three years on
  different schedules. Regions also differ in racial makeup, so report years since reassessment
  by group and repeat both estimands within region.
- **2020-21 uses 2018 and 2019 values, set before the countywide model** introduced with the 2021
  Chicago reassessment. 2023-24 uses 2021 and 2022 values: from that model for Chicago homes and
  for North homes sold in 2024, but not for South homes or North homes sold in 2023. The two test periods are therefore different settings, and a difference between them is not a
  failed replication by itself.
- **The 2020 pandemic cut is still inside some of these values (found 2026-12-23).** The Assessor
  lowered 2020 values using local unemployment
  ([county FAQ](https://www.cookcountyassessoril.gov/covid-19-faq)). In this file the median North home
  fell 0.108 log points from tax year 2019 to 2020, and 92% of North homes kept the same value in 2021.
  arXiv 2611.11783 reports that the South cut (median about 10%) also stayed through 2022. Chicago was
  reassessed in 2021.

  | Test sales | Value used | City | North | South |
  |---|---|---|---|---|
  | 2020-21 | Tax years 2018, 2019 | No cut | No cut | No cut |
  | 2023 | Tax year 2021 | Reassessed | **Cut** | **Cut** |
  | 2024 | Tax year 2022 | Reassessed | Reassessed | **Cut** |

  Regions differ in racial makeup, so a countywide gap in 2023-24 could come from the cut alone. The
  development period cannot reveal this, because its values predate the cut. The North figures are from
  `analysis/pandemic_cut_check.py`, which reads no group and no sale price. The South row rests on that
  paper: South was also reassessed in 2020, so this file cannot separate the two.
- **PROPOSED fix: compare within region.** For every result that uses assessed value, compare tracts
  only with tracts in the same region and sale year, then average. Show the countywide figure beside
  it, labeled as affected by the cut. As a check, add the cut back using the Assessor's own factors, if
  they can be obtained. The cut also varied inside regions (from about -0.12 to -0.08 across North
  neighborhoods), so this reduces the problem and does not remove it.
- **What that fix costs.** North has one majority-Black tract, so the Black-White comparison would rest on
  City and South alone, and North's majority-White tracts (13,339 of 30,845 such sales in 2023-24) would
  drop out of it. The detectable sizes in section 1 are countywide, so they must be recomputed.

  | Tracts (sales), 2023-24 | City | North | South |
  |---|---|---|---|
  | Majority Black | 258 (10,639) | 1 (56) | 81 (7,339) |
  | Majority Hispanic | 166 (5,652) | 21 (1,082) | 48 (2,569) |
  | Majority White | 217 (7,296) | 177 (13,339) | 125 (10,210) |

  These are counts only. No price or value was compared by group.
- **PROPOSED sensitivity: forced sales.** Foreclosure and other distressed sales can lower the sale price
  itself, and may be more common in some groups' neighborhoods. Repeat the main table without them if
  the file or a county source identifies them. Not checked yet.
- **Repeat pairs are at least two years apart (decided 2026-12-22)**, for both the benchmark and
  the index. One and three years are sensitivities. CCAO already drops repeat sales within 365
  days, multi-parcel sales and sales under $10,000.
- **Renovations cannot be reliably removed.** The file's flag marks only 972 of 413,289 rows
  (0.2%). Drop flagged homes, and as a sensitivity drop pairs whose price changed by more than
  35% a year in logs. Do not use that rule in the main result: it filters on price, so it could
  act differently by group.

## 6. Models

1. Linear regression on log price
2. LightGBM on the same features
3. CCAO's published model, if its predictions can be reproduced from the public code. If not by
   Feb 15, report two models. Do not substitute assessed values and call them model output.

No race variable enters any model.

**Secondary (added 2026-12-23, blind):** three more model types, `--more-models`: a short price
regression, the average of ten similar recent sales, and a random forest. They show whether the
verdicts are peculiar to two models. They share homes and benchmarks, so they are not more
evidence about how often verdicts change. The headline stays at two models.
**PROPOSED: drop all three.** They add tables without adding evidence.

## 7. Sample, splits, inference

- Drop CCAO-flagged outliers, multi-card and prorated parcels. Report counts at each step, and
  repeat the main table with flagged outliers kept, since a filter could differ by group.
- **Development:** train on 2016 to 2019, test on 2020 to 2021. Anything may be tried here;
  all of it is exploratory.
- **Confirmation:** freeze code, then train on 2016 to 2022 and test on 2023 to 2024. Run once.
- Intervals: bootstrap resampling whole tracts, 2,000 draws, 95%. Predictions are held fixed;
  as a check, refit the models on 50 tract resamples and compare widths.
- Two primary comparisons: use 97.5% intervals for the primary labels.
- **PROPOSED: turned maps as the main test for the race claim.** Resampling tracts ignores that
  neighboring tracts resemble each other. With a true gap of zero it raised a false alarm 43% to 46% of
  the time, against a 2.5% target (`docs/detection-simulation.md`). Instead, compare each gap with the
  gaps from 1,000 turned demographic maps (`map_test`, already built countywide). A gap stands out if it is
  larger than 97.5% of them. This still gave false alarms 5% to 6% of the time, so print that rate beside
  the result and do not call the test exact.
- **PROPOSED: larger-area intervals as a check only.** They gave false alarms 23% to 29% of the time.
- **PROPOSED:** tract intervals are used only for the description, and are labeled that way.
- Turned maps have not been built for the within-region comparison. Build that and measure its false alarms
  and detectable size on made-up groups before this plan is committed.

## 8. Controls with known answers

1. **Injected bias on real data:** shift predictions in focal tracts by 0, 2, 5, 10 and 20 log
   points. Estimates must move by exactly that amount; record where the label changes.
2. **Placebo groups:** shuffle tract labels 500 times. The share of non-`inconclusive` labels
   should be at or below the nominal error rate. **PROPOSED:** also use turned maps, since shuffling hides
   the clustering problem.
3. **Synthetic:** `examples/stress_test.py`.

## 9. What would count as a result

Fixed now, so that either answer is reportable. Revised 2026-12-23, before any real group result.

**For each model and group comparison** (two models, two comparisons), read the verdict an audit
would give using one benchmark alone: `positive`, `negative` or `none`. Then:

- **The verdict changes:** the two verdicts differ, and the benchmark gap is at least the smallest
  gap that matters, with an interval excluding zero.
- **Differs, gap unclear:** the verdicts differ but the gap does not meet that test. One interval
  excluding zero while another does not is weak evidence of a real difference.
- **Same:** the verdicts agree.

Also report the **unresolved range**: the disparities against sale price at which a model with
these errors would get no stated direction once both benchmarks must agree. Beside it, the same
range using sale price alone. The difference is what benchmark choice costs the audit.

Report the verdicts as counts out of four, never as a rate. The four share homes and benchmarks and are not
independent.

**PROPOSED wording if the race claim is chosen.** A verdict is `positive` or `negative` only if the
disparity stands out from turned maps, and "an interval excluding zero" above is read as "the gap stands
out from turned maps". Anything else is reported as **"not detected"**, with the size this audit could have
detected printed next to it. It is never reported as "no disparity". The 0.02 threshold stays as the
gap that matters. The race test would usually miss a gap that small, and the paper says so.

**For each group comparison:**

- **Benchmark choice matters:** the verdict changes for at least one model.
- **It does not matter much:** the gap's interval lies inside plus or minus the smallest gap that
  matters. (**PROPOSED:** use this outcome for the description only. The race test cannot support it.)
- **Otherwise:** undetermined, reported as such.

## 10. Not covered

One county. Homes that sold, which are not all homes. Tract-level groups. No second site unless
recorded sale prices for one are in hand by 2027-03-15.

## 11. Before this is committed

- [x] Settle the first design choices (2026-12-22)
- [ ] Vivian and a mentor: accept, change or reject each proposal in section 14
- [ ] Build the within-region comparison and its turned-map test, then rerun the detection simulation on
      made-up groups
- [ ] Build the racial gap with and without tract income
- [ ] Ask the Assessor's data team for the 2020 adjustment factors, in the same email as below
- [ ] Find out whether forced sales can be identified
- [ ] Have a mentor review the choices, before results if possible
- [ ] Read arXiv 2611.11783 and 2611.27009 (both use Cook County) and write one paragraph each
      on how this differs (so far: passages of the first, abstract of the second)
- [x] Search for prior statements of the identity in section 3 (section 13)
- [x] Decide whether to switch to the assessed value from two tax years before (section 13)
- [x] Decide the headline, given that the sale-versus-assessed gap is a published measure (section 13)
- [x] Confirm which year's assessment the prior-year column holds (section 5)
- [x] Confirm when final (Board of Review) values are published (section 13)
- [x] Read the terms of use for Cook County's data (section 13)
- [ ] Decide how to handle clustered neighborhoods in the headline (proposal in section 7)
- [ ] Email the Assessor's data team to confirm research use and publication of derived results

## 12. Blinded trial run (2026-12-22)

`analysis/avm_audit.py` was run on the 2020-21 development period with tract demographics
**shuffled across tracts**. No real group result was seen. The script refuses real labels until
the final plan is committed as `docs/paper2-analysis-plan.md`, and refuses to repeat the
confirmation run.

**Error rates are close to nominal.** Over 501 shuffles of the final design, the 97.5% interval
for the primary gap excluded zero 2.8% of the time (nominal 2.5%), and a direction was stated for
1.2% of model results. Rates for the three secondary gaps were 3.6%, 4.3% and 3.0%, so repeat-sale
intervals may be slightly too narrow.

**The repeat-sale benchmark is contaminated by flips.** These are countywide figures for 15,873
repeat pairs, after regional price growth:

| Years between sales | Pairs | Median change beyond the index | Share above +0.5 log points |
|---|---|---|---|
| 1 to 2 | 3,906 | +0.37 | 42% |
| 2 to 3 | 3,899 | -0.02 | 19% |
| 3 to 4 | 4,013 | -0.11 | 11% |
| 4 to 6 | 4,055 | -0.18 | 10% |

Homes resold within two years typically gained far more than the market. The likely reason is
renovation, which the file barely records. They also push the index up for everyone else. If
flips are more common in some groups' neighborhoods, this would look like a benchmark gap.

Two choices followed, both made before any real group result was seen: repeat pairs must be two
years apart, and repeat sales became secondary. The two-year rule keeps 11,967 of 15,873 pairs. It
reduces the problem but does not remove it: 19% of pairs two to three years apart still rose by
more than 0.5.

**Splitting model error from sale noise does not work on this file.** Estimated noise (0.53)
exceeds the models' whole error (0.33 to 0.37), which cannot be right. Trimming large price changes
swings the estimate to zero. Report coverage and shift only, and state that the cause of any
remaining gap is not identified.

**Precision is limited.** Approximate half-widths of the intervals with shuffled labels, Black
versus White tracts:

| Gap | Homes used | Half-width |
|---|---|---|
| Sale versus assessed (primary) | All test sales | 0.02 |
| Sale versus assessed | Resold homes | 0.03 |
| Sale versus repeat | Resold homes | 0.05 |

With a 0.02 threshold, "it does not matter much" is only barely reachable for the primary gap and
out of reach for repeat sales. Expect "undetermined" unless gaps are large.

**Not tested by shuffling:** nearby tracts resemble each other, and shuffling breaks that link, so
real intervals may be too narrow. Add a sensitivity that resamples larger areas (townships and
Chicago community areas).

**Settings fixed in the code, not discussed above:** LightGBM with fixed parameters and 1,000
trees; the assessor's features except the tax bill amount, which is computed from the assessed
value; neighborhood and school codes left out of the linear model; half of test parcels used to
calibrate coverage.

**Not built yet:** the assessor's own model. (Refitting, larger-area resampling and the check by
years since reassessment were built 2026-12-23; results below.)

### Rerun after the 2026-12-23 changes, still blinded

Development period, 91,802 test sales, 501 shuffles. Model fit is unchanged (R² .727 and .779).

| Share of shuffles | Rate |
|---|---|
| Assessment gap interval excludes zero (nominal 2.5%) | 3.2% |
| A direction is stated for a model | 1.0% |
| **A model's verdict changes** | **0.9%** |
| With repeat sales: the three gaps exclude zero | 3.8%, 4.3%, 3.8% |
| With repeat sales: a model's verdict changes | 3.7% |

- **False alarms on the headline are rare.** The repeat-sale rates again run above nominal, so
  those intervals are probably slightly too narrow.
- **Precision got a little worse.** Over 40 shuffles, the median half-width of the assessment gap
  is 0.021 (Black versus White) and 0.025 (Hispanic versus White), against 0.020 and 0.023 with the
  one-year value.
- **"It does not matter much" is now nearly out of reach.** It needs a half-width below 0.02, which
  happened in 5 of 40 and 0 of 40 shuffles. In this period the realistic outcomes are "matters" and
  "undetermined". The threshold was not changed to fit.

### Clustered neighborhoods: an open problem for the headline (2026-12-23, still blinded)

Shuffling makes every tract unrelated to its neighbors. Real demographic groups are clustered, and so
are assessment errors. `--placebo N --rotate` keeps neighbors together instead: it turns the
demographic map by 60 to 300 degrees, sometimes mirrored, and gives each tract whatever lands nearest.
Development period, 91,802 test sales. No unrotated result was computed or seen.

| Share of placebo maps | Shuffled (300) | Rotated (400) | Rotated, resampling larger areas |
|---|---|---|---|
| Assessment gap interval excludes zero (nominal 2.5%) | 3.5% | **68%** | 32% |
| A direction is stated for a model | 1.2% | 40% | 10% |
| **A model's verdict changes** | 0.4% | **28%** | 15% |

**What this means.** Compare almost any two clustered sets of Cook County neighborhoods and the
two benchmarks will often disagree. So a verdict change, on its own, would not show anything about race.
Earlier entries calling false alarms "rare" hold only for unclustered groups.

**What it does not mean.** These are not all false alarms. Areas really do differ in how far
assessments trail prices, so a rotated gap can be real. The test cannot separate that from intervals
that are too narrow. A gap between two real groups is still a gap. What changes is the claim about why.

**Size needed to stand out.** Rotated maps stay under these sizes 97.5% of the time:

| Quantity, log points | Black versus White | Hispanic versus White |
|---|---|---|
| Sale-versus-assessed gap | 0.056 | 0.080 |
| LightGBM disparity against sale price | 0.054 | 0.052 |
| LightGBM disparity against assessed value | 0.067 | 0.127 |
| Linear disparity against sale price | 0.076 | 0.122 |
| Linear disparity against assessed value | 0.107 | 0.202 |

All are well above the 0.02 threshold in section 4.

**Limits of the method.** The county is not round, so rotations repeat edge tracts and drop others. A
map is used only if each group keeps at least half its tracts. That rule was added after the first 400
rotations, when a few poor maps set the extremes (0.16 instead of 0.056 for the Black-White gap). It
left the rates almost unchanged (67% to 68%, and 24% to 28%). Rotation tests are standard for brain maps and are known to be
imperfect there.

**Proposed, not decided:** keep the headline and intervals, use larger-area intervals as the main
ones, and report beside each result the share of rotated maps that match it (`map_test`, already in
the audit output). State any verdict change as "for these neighborhoods", never "because of race".

**Added later on 2026-12-23, still blinded:** `docs/detection-simulation.md` tests the proposal above.
Against errors with a known zero gap, larger-area intervals still give false alarms 23% to 29% of the
time and turned maps 5% to 6%. So larger-area intervals should not be the main test for a claim about
race. Section 7 now proposes turned maps as the main test instead; that is not decided either.

**Refitting the models** (52 tract resamples in four runs, shuffled labels) widens the spread of the
disparity by about 0% to 5% for LightGBM and about 35% to 40% for the linear model. The linear figure is
unstable, from 0.9 to 1.9 times across runs. The gap between benchmarks does not involve the model.

**More models:** R² of log price is .64 (short regression), .71 (forest) and .75 (ten similar sales),
against .73 (linear) and .78 (LightGBM).

## 13. Prior work, value dates and data terms (checked 2026-12-22)

No group result was computed for these checks.

### The main comparison is a published measure

Avenancio-León and Howard, "The Assessment Gap" (*Quarterly Journal of Economics*, 2022), regress
the log assessment ratio, log assessed minus log market value, on race and on tract racial share.
The sale-versus-assessed gap is that quantity for neighborhood groups in one county. They also use the cancellation
idea: in the change in assessments after appeals, market prices "difference out".

Closest work on the audit side. None was found to state that the model cancels, but this was a
search of abstracts and selected passages, not a systematic review:

| Paper | Overlap |
|---|---|
| Mishra and Gorana, arXiv 2111.08723 | An urban-rural gap in speech-recognition audits disappears once labels are cleaned |
| Fogliato et al., arXiv 2003.13808 | How fairness metrics move with label bias; when the sign of a gap flips (classification) |
| arXiv 2003.07621 | Estimates group differences in the error of each of several health proxies |
| Mikhaeil et al., arXiv 2403.00639 | Label error correlated with predictors carries into prediction error |
| Ambrose et al., *Review of Finance* 2026 | **Benchmark choice changes the size of a racial gap in housing.** The appraisal discount for Black owners is 0.5 to 0.9 points against an AVM and 4.1 points against their preferred benchmark |
| arXiv 2611.11783 | Same county and data; mailed, certified and Board values give nearly the same reform effect |

**Added 2026-12-23, from a second search.** Three preprints are closer than anything above:

| Paper | Overlap |
|---|---|
| Juni et al., arXiv 2607.07852 | **A fairness verdict changes with the reference label.** Same predictions, expert versus machine labels: the age verdict goes from not significant to significant. One anatomy, one model architecture |
| Kulshreshtha et al., arXiv 2610.03825 | Holds the output fixed, swaps the reference, and reports a "reference-sensitivity band" beside the score. No demographic groups |
| Jafta et al., arXiv 2611.37270 | Fairness audits where outcomes cluster in space. In simulations, ignoring clustering flags 15.9% of fair systems. Says error rates cannot be learned from real data |

Also relevant: Fawkes et al., "The Fragility of Fairness" (NeurIPS 2024 Datasets and Benchmarks,
arXiv 2410.09600), sensitivity of fairness metrics to measurement bias over 14 datasets; and Smith et al., FAccT 2026
(arXiv 2605.15020), 26 million sales, which names sale price as a contested measure of value and
leaves the question open. Only passages of these were read. Read them in full before citing.

So "the verdict can change with the benchmark" is no longer new by itself. What none of the passages
read shows is both problems together on real data, with an audit rule that handles them.

**Consequence.** The algebra and the assessment gap cannot carry the paper, and "benchmarks can change the
answer in housing" has already been shown for appraisals. Given the published gap, some
disagreement between these two benchmarks is expected, not surprising. What may still be new is the
audit question: how often real valuation models get a different verdict, and a reporting rule that
states the smallest disparity an audit can resolve. **Decided
2026-12-23:** the verdicts are the headline and the assessment gap is a replication (sections 4
and 9). This still needs evidence beyond arithmetic, because D under assessed value is just D under
sale price minus the assessment gap. Two models in one county give only four verdicts.

### Many "prior-year" values were not final at the sale

Dates are from the Board of Review's annual reports and meeting records.

| Sale year | Value used before the change | Final about | Test sales before that date |
|---|---|---|---|
| 2020 | Tax year 2019 | early May 2020 | 11,842 of 45,305 (26%) |
| 2021 | Tax year 2020 | 14 June 2021 | 20,775 of 46,654 (45%) |
| 2023 | Tax year 2022 | 11 September 2023 | 25,380 of 35,391 (72%) |
| 2024 | Tax year 2023 | date not found | not computed |

Townships finish at different times and the first two dates are when the whole county was done, so
these are upper bounds. The problem is more than wording: an owner may cite a recent sale in an
appeal, so the sale could affect the value it is compared with.

**Change made 2026-12-23:** use `meta_2yr_pri_board_tot`, the final value from two tax years before. For
every test year that session had closed before the year began. It is missing or zero for under 0.4%
of test sales. Costs: the values are a year older,
and fewer confirmation sales are compared with values from the countywide model. The one-year value
stays as a sensitivity.

### Data terms

The county portal links to the [county website terms](https://www.cookcountyil.gov/terms-use). They
give the information "as is" with no warranty, ask users to respect the law and third parties'
rights, and say website content is copyrighted and that permission should be presumed necessary
before reproducing "images/graphics". They grant no open licence and state no ban on research use
or on publishing statistics. No licence was found on the Assessor's datasets. The Assessor's data
release page says it hopes the data is useful to academics.

So: publish code and derived tables, credit the Cook County Assessor's Office, do not redistribute
the file, and get written confirmation by email before submission. This is a reading of the pages,
not legal advice. The model code is AGPL-3.

## 14. Open proposals (added 2026-12-23)

Nothing here is decided. All of it was written before any real group result was computed or seen.

| # | Proposal | Section | Why | If rejected |
|---|---|---|---|---|
| 1 | Ask the race question, with description beside it | 1 | It is the question readers will assume, but only large gaps are detectable | Description becomes the main result, with no statement about race |
| 2 | Turned maps as the main test for the race claim | 7, 9 | Tract intervals gave 43% to 46% false alarms | Results can only describe these neighborhoods |
| 3 | Compare within region for assessed value | 5 | The 2020 cut differs by region and reaches the confirmation period | Countywide gaps in 2023-24 cannot be read without a warning |
| 4 | Income as a control, not a separate comparison | 4 | Income and race overlap (Spearman -0.58) | Income quartiles stay as a secondary result |
| 5 | Drop the three extra model types | 6 | They share homes and benchmarks, so they are not more evidence | They stay secondary |
| 6 | Move repeat sales to the appendix | 4 | Quick resales distort them | They stay secondary |
| 7 | Forced-sale sensitivity | 5 | Distressed sales can lower the benchmark itself | State it as a limit |

Proposals 1 and 2 go together. Proposals 5 and 6 are cuts that make room for 3 and 4.
