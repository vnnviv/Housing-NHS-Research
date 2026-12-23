# Findings

Dated log of results and corrections, newest first. Until 2026-12-22, BSR and coverage results are all from synthetic data; since then the code has also run on real sales with placebo group labels.

---

## 2026-12-23 (latest): Clustered neighborhoods break the blinded check, and closer prior work

- **The audit's error rates are not under control for clustered groups.** Fake labels that keep neighbors together (the demographic map, rotated) give a verdict change in **28%** of model results over 400 maps, against 0.4% when labels are shuffled. The benchmark gap excludes zero 68% of the time, against 3.5%. Resampling larger areas lowers these to 15% and 32%, which is not enough.
- **Reading.** Most clustered areas differ in how far assessments trail prices. A verdict change alone would say nothing specific to race. Some rotated gaps are real differences between areas, not errors.
- **This corrects the entry below**, which called false verdict changes rare.
- **Size needed to stand out from rotated maps:** 0.056 (Black versus White) and 0.080 (Hispanic versus White) log points for the benchmark gap.
- **Closer prior work found.** arXiv 2607.07852 already shows a fairness verdict changing with the reference label; 2610.03825 reports a reference-sensitivity band; 2611.37270 treats spatial clustering in fairness audits by simulation.
- **Added to the code, blind:** larger-area intervals, rotated maps, years since reassessment, refitting, three secondary models.
- **No real group result has been seen.** Details: `docs/paper2-analysis-plan-DRAFT.md`, sections 12 and 13.

---

## 2026-12-23: Assessed-value and headline changes, blinded rerun

- **Assessed value now comes from two tax years before the sale**, which was always final by then. The column was checked against actual values in 13,987 parcel-years; all match. The one-year value is a sensitivity.
- **The headline is now each model's verdict under each benchmark.** The sale-versus-assessed gap is reported as a replication of Avenancio-León and Howard (2022).
- **Blinded rerun, 501 shuffles, 91,802 sales** (shuffling ignores clustering; see the entry above). A verdict changed falsely in 0.9% of model results. The gap interval excluded zero 3.2% of the time (nominal 2.5%). **No real group result has been seen.**
- **Cost.** Intervals are slightly wider than the 0.02 threshold, so "it does not matter much" is nearly out of reach in 2020-21.
- **Limit.** Two models and two comparisons give four verdicts, which cannot support a claim about how often verdicts change in general.

---

## 2026-12-22 (latest): Prior work, value dates and data terms for the Cook County audit

- **The main comparison is a published measure.** The sale-versus-assessed gap between groups is the gap in log assessment ratios, defined and estimated by Avenancio-León and Howard (2022). It is a replication here, not a contribution. Ambrose et al. (2026) already show a racial appraisal gap changing from under 1 point to 4.1 points with the benchmark. No paper was found stating that the model cancels in an audit, but the search was not systematic and the algebra is simple.
- **Many prior-year assessed values were not final when the home sold.** Up to 26% of 2020 test sales, 45% of 2021 and 72% of 2023 came before the Board of Review finished that tax year. Fixed 2026-12-23 (entry above).
- **No open data licence was found.** The county's terms are an "as is" disclaimer. They neither grant a licence nor ban research use. Plan: publish code and derived tables only, and get confirmation by email.
- No group result was computed. Details: `docs/paper2-analysis-plan-DRAFT.md`, section 13.

---

## 2026-12-22 (later): Blinded trial of the Cook County audit code

- `analysis/avm_audit.py` ran on 91,959 real 2020-21 sales with group labels shuffled. **No real group result has been seen**; the script refuses real labels until the plan is final.
- Over 501 shuffles of the final design, the 97.5% interval for the primary gap excluded zero 2.8% of the time (nominal 2.5%).
- **Repeat sales are contaminated by quick resales.** Countywide, homes resold within two years rose a median 0.37 log points beyond the regional index; 42% rose by more than 0.5. Probably renovations, which the file barely records.
- **The model-error versus sale-noise split fails on this file.** Estimated noise (0.53) exceeds total model error (0.33 to 0.37). `bsr.coverage_audit` now reports NaN in that case instead of zero model error.
- **Design changes, made blind.** Sale price versus assessed value is now the main comparison, on every test sale. Repeat sales are secondary, with at least two years between sales. Details: `docs/paper2-analysis-plan-DRAFT.md`, section 12.

---

## 2026-12-22: Corrections to the BSR and coverage claims (synthetic)

Controls with known answers (`benchmark-sensitivity/examples/stress_test.py`, 200 draws, log errors) contradict three earlier claims.

- **Withdrawn: the 3.05 to 4.95 factor as a finding.** It follows from the extra 0.09 assessment lag typed into the simulation. Raw BSR is 1.12 with no extra lag, 1.93 at 0.03, 2.85 at 0.06, 3.80 at 0.09 and 5.71 at 0.15. The simulation shows how the tool behaves, not how much real benchmarks disagree.
- **Withdrawn: a high BSR means a fragile finding.** A perfect model has a median raw BSR of 27. As real bias grows the ratio goes 3.80, 16.92, 3.93, 3.13, 2.13. The range, intervals and a direction label replace it as the headline; the BSR is withheld when an estimate cannot be told apart from zero.
- **Withdrawn: undercoverage means the model fails for that group** (2026-09-08 entry). A perfect model gives 99% and 82% coverage, only because group B's sales are noisier. With equal noise an imperfect model gives 90% and 90%. The audit now separates shift, model error and sale noise, and needs an outside noise estimate to do the last split. It is not benchmark-free, since it uses sale price.
- **Clarified: "zero disparity by construction".** True of the process that generates values. The fitted model has a disparity of about +0.031 against true value, because it cannot see quality.
- **New: in logs, the gap between two benchmarks does not depend on the model.** The prediction cancels. The range stayed at 0.089 to 0.090 across every model and bias level with the default lag. It is a resolution limit for the audit, not a property of a model, so testing more models does not replicate it. Checked later the same day: for sale versus assessed value it is a published measure (entry above).
- **Change of scale.** Current examples use log errors on held-out homes, so figures differ slightly from earlier entries.
- **Real data.** Cook County's public model file was checked for counts, missing values and countywide medians only. Draft plan: `docs/paper2-analysis-plan-DRAFT.md`.

---

## 2026-12-08: Debt-ratio sensitivity at 45% and 50% (SENSITIVITY ONLY)

- **Why.** NHS (Lori Gay, email 2026-12-07): affordable programs qualify buyers at debt ratios up to 45% or 50%, not 30%. Fannie Mae Selling Guide B3-6-02 (04/02/2025, read 2026-12-08) caps total DTI, housing plus other debts, at 45% for manual underwriting with credit and reserve conditions and 50% through DU. So 45% and 50% are taken to be back-end ratios. That is an assumption; the email does not say.
- **Reading A, as front-end (no other debt, upper bound).** Compton 25th-percentile home: 1.05x the cap at 45%, 0.95x at 50%. Lynwood: 1.11x at 45%, 1.00x at 50% ($202 a year above the cap). Labels mixed in every case.
- **Break-even housing ratio** (household at exactly $133,250): Compton 47.3% (grid 38.5% to 57.2%), Lynwood 50.1% (40.7% to 61.2%).
- **Reading B, as back-end.** At 45% neither city closes. At 50% Compton closes only with at most $301 a month of other debt; Lynwood does not close.
- **Framing.** "Unreachable" is a 30% statement. The accurate line is: out of reach at 30%; at 45% to 50% a household at the cap is at the margin, and whether it qualifies turns on its other debts. Reachable is not affordable.
- The held-out test is used up; this is a sensitivity, and the preregistered comparison stays at 30% and 43%. DPA not modeled. `DTI-SENSITIVITY.md`, `analysis/dti_sensitivity.py`, `tests/test_dti_sensitivity.py`.

---

## 2026-12-03 (held-out run): Lynwood confirms the Compton headline (CONFIRMATORY)

- **Match at both ratios.** At the 25th-percentile home and HUD low cap, Lynwood needs $222,420 at 30% (1.67x, unreachable in every cell) and $155,176 at 43% (1.16x, mixed). Compton under the same Amendment 4 rules: 1.58x unreachable and 1.10x mixed. Same labels, so the preregistered test passes. `HELD-OUT-RESULT.md`, full report `NHS-CAP-SENSITIVITY-LYNWOOD.md`.
- **Selection.** Bell Gardens had 57 single-family 2025-26 resets (< 100), so the rule moved to Lynwood: 233 pulled, 183 retained.
- **Inputs.** Lynwood tax 1.314895% (2026-27); insurance $91.82 a month (CDI ZIP 90262, 2023 $902 a year projected at 6.9%). Closing costs not re-pulled for Lynwood (cash gap only).
- **Sensitivity.** Without the round-value filter: Lynwood 1.51x / 1.06x, Compton 1.52x / 1.06x.
- `cap_sensitivity.py` now states sourced inputs in the report header when the Amendment 4 flags are used.

---

## 2026-12-03 (plan committed): Analysis plan dated with Amendment 4

- `ANALYSIS-PLAN.md` is committed as of 2026-12-03 with Amendment 4 (sourced tax, insurance, closing costs; held-out city uses its own tax rate). No held-out city has been pulled.
- `cap_sensitivity.py` gains `--tax-rate`, `--tax-range`, `--insurance`, `--insurance-range`. Defaults unchanged: rerunning with no flags reproduces `NHS-CAP-SENSITIVITY.md` byte for byte.
- Savings is still a placeholder. It does not enter required income at R = 0, so it does not affect the headline label.

---

## 2026-12-03 (later): HMDA check rerun at sourced inputs; held-out candidate tax rates (Compton, exploratory)

- **HMDA check rerun** (`analysis/hmda_validation_sourced.py`, `HMDA-VALIDATION-SOURCED.md`). At the Amendment 4 draft base (1.602187%, $112), Compton buyers' median implied front-end ratio is 0.43 in 2024 (was 0.41) and 0.41 in 2025 (was 0.39). Share above 43%: 49% and 40% (was 39% and 30%). Results at the sourced low end (1.589108%, $88) differ by 0.01 or less.
- **What it changes.** Amendment 2's 43% ratio is now at the 2024 median and just above the 2025 median, so it is still "near observed buyers", not a conservative choice. The engine check still matches the buyers' ratios (1.42 vs 1.43; 1.38 vs 1.38). `HMDA-VALIDATION.md` is unchanged; cite the sourced version.
- **Held-out candidates' tax rates** (`docs/held-out-city-tax-rates.md`). 2026-27: Baldwin Park 1.20%, Bell Gardens 1.13%, Lynwood 1.31%, Pomona 1.25%, South Gate 1.17% to 1.21%. Compton's 1.60% is the highest. Only parcel counts by TRA were queried; no candidate was pulled.
- **Candidates narrowed.** Baldwin Park and Pomona (San Gabriel Valley, overlaps Paper 2) dropped before any pull. Order now Bell Gardens, Lynwood, South Gate.
- **Not done.** The held-out city is still not pulled or chosen. Amendment 4 is still a draft.

---

## 2026-12-03: Placeholder inputs sourced; unread literature read (Compton, exploratory)

- **Property tax is 1.60%, not 1.10%.** Every TRA checked (89% of Compton's residential parcels) has a 2026-27 rate of 1.602187%, including a 0.439147% City of Compton voted levy. The plan's range (1.00% to 1.25%) missed it. At the 25th-percentile home and HUD low cap, required income rises to $210,062 at 30% (1.58x) and $146,555 at 43% (1.10x). New `analysis/sourced_inputs.py`, output `SOURCED-INPUTS.md`.
- **Insurance.** CDI SB 824 data: Compton homeowners premiums averaged $1,058 a year in 2023 ($88 a month), up 8.2% a year since 2018; LA County $1,797. The $150 placeholder was conservative.
- **Closing costs.** HMDA section D loan costs on Compton conventional purchases: median 1.62% of value; with estimated escrow and prepaids about 2.45%, matching the 2.5% base.
- **Not adopted.** These values change the plan, so they are drafted as Amendment 4 (`docs/plan-amendment-4-DRAFT.md`) for review and dating. Savings remains a placeholder (NHS).
- **New rules proposed.** The held-out city needs its own TRA lookup. `HMDA-VALIDATION.md` must be rerun at the sourced tax rate.
- **Reading done** (`docs/reading-notes-dec-2026.md`). Published Perkins et al. matches the working paper. Barakova et al.'s income effect is not significant in any year (1989-98 recent movers). Theodos et al.: shared-equity buyers got subsidies averaging 39% of value, so the $25,000-$100,000 band understates shared equity in high-cost markets. CalHFA's eligibility floor is the 10th-percentile FHA borrower income, not a price-based test.

---

## 2026-11-27: Prior-work review and literature alignment (Compton, exploratory)

- **Perkins et al. (*Cityscape* 2020) is the parent method.** Their assistance sizing is down-payment shortfall plus principal shortfall, the same decomposition as `assistance_sizing.py`. New `analysis/literature_alignment.py` runs their assumptions on the Compton homes (`LITERATURE-ALIGNMENT.md` section C). Rationale and the full comparison: `docs/prior-work-review.md`.
- **The 91% to 94% income share is retired as a headline.** For a $133,250 household it is 57% at price-to-income 3.0, 84% at 3.5, 90% at 4.5 (section D): a property of the decomposition at high prices, not a discovery. The older reports are unchanged.
- **Replacement headline (sections A and B).** At the HUD low cap, no eligibility window at the 25th-percentile home at 30% (1.52x, cap-based affordability index 0.66) or 43% (1.06x, 0.95). Across 621 sales at that cap, 93% need over $100,000 at 30%; at 43%, 50% need over $100,000 and 31% fall in the $25,000-$100,000 shared-equity range.
- **Dream For All check (section E).** At about $168,000 with a 20%-of-price contribution, the window exists at the 25th percentile (0.99x at 30%) and closes at the median at 30% (1.09x). The contribution model is a modeling choice.
- **Resolved.** $214,000 is CalHFA's 2026 LA County limit for first and subordinate mortgages excluding Dream For All, effective 2026-06-30 (read on calhfa.ca.gov). Closes `STATUS.md` next step 3.
- **Corrected.** HMDA income includes co-applicants; what it omits is non-borrower household income, gifts and assistance at closing, and household size.
- **Not done.** The held-out city was not run: the plan is still DRAFT and its placeholder ranges are unsourced (`ANALYSIS-PLAN.md` section 10).

---

## 2026-11-05: Q5, Prop 13 roll versus market by tract (SGV vs South LA, exploratory)

- New `analysis/prop13_gap.py`, output `Q5-PROP13-GAP.md` and `analysis/data/q5_tracts.csv`. Uses LA County's 2026 roll on ArcGIS Online (reachable from anywhere, unlike the GIS service in `pull_city.py`), TIGERweb 2020 tracts, HMDA 2024-25, and the county's ACS B03002 layer joined spatially. 221,709 SFR parcels; 93 SGV and 222 South LA study tracts.
- **Go.** South LA's roll sits further below market than SGV's on all three measures. SGV minus South LA: +0.13 against HMDA values (0.54 vs 0.41), +0.05 against same-tract resets per sqft (0.44 vs 0.39). The 2.5x spread between those two is the benchmark problem in miniature.
- **Not tenure.** SGV owners have held longer (median base year 2003 vs 2006), which by itself would push SGV further from market. Within every base-year cohort except 2020-23, South LA sits further below market; widest in 2008-12 (0.61 vs 0.40). The gap is mainly appreciation since purchase. This revises the "map of tenure" hypothesis in `PAPER2-CONTEXT-DELTA`.
- **For Paper 2.** Assessed value as a benchmark would manufacture a 5 to 13 point "undervaluation" of South LA with no valuation content, and matching on base year would not remove it.
- **Open.** Renovated resales could inflate South LA's market reference; `EffectiveYearBuilt` could test it. ACS year of the county layer is unverified. Regions were set in code before outcomes, but not preregistered.

---

## 2026-11-05: Round-value filter on the Assessor price proxy (Compton, exploratory)

- **Why.** The proxy ran below HMDA property values, more at the low end (p25 about 8% low, median about 3%). Most of that gap came from contaminated rows, not from the benchmark itself.
- **Filter.** A full change of ownership enrolls the purchase price, which is almost always a whole $100. On a later roll it is that price times 1.02. Values that fit neither pattern are mostly partial-interest transfers or blended base years. New `market_price()` and `clean_prices()` in `downpayment_scenarios.py`; every script now uses them, and indexed values are converted back to the sale price. Tests in `tests/test_market_filter.py`.
- **Counts (Compton, 760 reset parcels).** 14 below $200,000, 125 more with non-market values, 621 kept. The 125 dropped values sat about 16% (median) to 28% (p25) below HMDA.
- **New benchmark.** p10 $515,000 (was $470,766), p25 $580,700 (was $559,482), median $640,000 (was $633,926). Against HMDA 2024-25 (p25 $605,000, median $655,000), the proxy is now about 4% low at p25 and 2% low at the median.
- **The residual 2% to 4% is not explained, and public data cannot explain it.** Candidates: HMDA's value is often the appraisal, which tends to sit at or above contract price; HMDA covers only financed owner-occupants, while resets include cash and investor purchases. Timing goes the wrong way: Assessor sales are later and prices rose, so timing would push the proxy up. Separating the candidates needs parcel-to-loan matches, and public HMDA has no address.
- **Headline moves against cap-level households.** At a 43% ratio the 25th-percentile home needs $140,848, 1.06x the $133,250 cap (was 1.02x), and the grid is reachable in 143 of 540 cells (was 215). At 30% it needs $201,882, 1.52x (was 1.46x), still unreachable everywhere.
- **Unchanged.** At the median home, 91% to 94% of assistance needed is still an income gap, and the best usable program still covers 8% to 13%.
- **Correction carried in code.** The downpayment report text said California is a non-disclosure state. It is not; sale prices are recorded. The sentence now says only that sale prices are not in the parcel layer used here.
- **Limits.** The filter is a heuristic: some genuine sales have odd prices, and some partial transfers land on round numbers. Report it as a filter with a sensitivity check (with and without), not as a classification.

---

## 2026-10-28: HMDA check changes the headline (Compton, exploratory)

- Pulled public HMDA purchase originations for LA County (2024: 43,089; 2025: 42,498) and kept owner-occupied, first-lien, single-family loans in 24 Compton tracts (2024: 289; 2025: 363). Tracts are Census 2020 tracts whose internal point lies inside the city; 21 boundary-touching tracts are excluded.
- Real buyers: median income $150,000 (2024) and $153,500 (2025); median property value $655,000 in both years; median rate 6.50% and 6.28%. 32% (2024) and 28% (2025) of buyers had income at or below the $133,250 cap, and those buyers bought at a median value of $605,000, mostly with LTV near 95 and about 40% FHA or VA.
- **The 30% front-end ratio drove the old headline.** The median buyer's implied front-end ratio was 0.41 (2024) and 0.39 (2025), and most buyers at or below the cap had a total DTI of 44% or more. At 43% the 25th-percentile home needs $135,854, 1.02x the cap, and the label is mixed. At 30% it is $194,725, 1.46x, unreachable in every cell. The earlier sentence "unreachable in every cell" was a statement about a 30% ratio, not about Compton.
- The Assessor price proxy ran below HMDA property values: p25 $559,482 vs $605,000, median $633,926 vs $655,000 (about 3% to 8% low). That sits inside the 0.95 to 1.10 multiplier range and supports its upper half. *Corrected 2026-11-05: most of this gap was non-market rows; after the round-value filter the proxy is about 2% to 4% low.*
- The engine's arithmetic reproduces real loans: required income over actual income at each buyer's own terms has median 1.36 (2024) and 1.32 (2025), against 1.36 and 1.31 predicted from their ratios. This checks consistency of the formulas, not the tax and insurance assumptions.
- Limits: HMDA shows only people who bought (survivorship). Income is combined applicant income and household size is unknown, so the 4-person caps are a rough match. Half the buyers at or below the cap had a co-applicant. 2025 rates were lower than the 7.40% base. HMDA has no down payment assistance or seller-credit field.
- Consequence: the headline and the confirmatory test now use two ratios (Amendment 2). The claim that survives is narrower and more defensible: whether a cap-level household can buy depends mainly on how much of their income lenders let them spend on housing, and reaching a home at 43% means a heavy cost burden.

---

## 2026-10-27: Sourced rate range, headline line, held-out pipeline

- Rate range replaced with Freddie Mac PMMS history: 5.98% to 7.79% (weekly, 2023-01-05 to 2026-10-22; FRED MORTGAGE30US). Base 7.40% unchanged; latest reading 7.32%. Amendment 1 in `ANALYSIS-PLAN.md`.
- Compton headline (exploratory, unchanged): 25th-percentile home $559,482 needs $194,725 with no principal reduction, 1.46x the $133,250 cap, unreachable in every grid cell. The rate swing in the tornado is now $26,248 (was $29,135 on the placeholder range); price proxy $28,309 is now the largest swing, but its range is still a placeholder, so the ranking is not a finding.
- New: `pull_city.py` (run locally; the Assessor service blocks cloud IPs), `acs_renter_income.py` (needs a Census API key; gives bounds, never a point share), `make_figures.py`, `docs/novelty-search.md`. The held-out city is not yet pulled, so nothing is confirmed.
- Literature check: the income / asset barrier split already exists (Perkins et al., Cityscape 2020; JCHS). Only the combination is arguably new. Direct SSRN, NBER, JHE and Lewis Center searches are still to do.

---

## 2026-10-26: Income-cap sensitivity (Compton, exploratory)

- New `analysis/cap_sensitivity.py` and `ANALYSIS-PLAN.md`. The engine is pure (no module globals) and is tested against closed-form amortization values and against `assistance_sizing.py`. Compton results are exploratory: the data was seen before the plan existed. A held-out city is the confirmatory step.
- Base assumptions (7.40%, 3% down, 30% front-end ratio, 4-person caps): the 25th-percentile home ($559,482) requires $194,725 of income with no principal reduction, 1.46x the HUD low / HCD moderate cap of $133,250. With $100,000 of principal reduction it requires $149,120, 1.12x. Cash needs are assumed met and reported separately.
- The answer does not flip inside the placeholder ranges for the $133,250 cap. Rate would have to fall to 2.77% (others at base) to flip it. For the CalHFA flat $214,000 limit, required income stays below the cap across the 6% to 8% range and would cross it at 8.67%, above the tested range.
- Rate and the price-proxy multiplier give similar swings ($29,135 and $28,309 of required income). Both ranges are placeholders, so the ranking is not a finding.
- Limits: placeholder ranges, front-end ratio only (no debts), Assessor reset values as the price proxy, no count of households by income band. Direction-of-bias table in the output file.

---

## 2026-10-14: Assistance sizing (Compton scenarios)

- New `analysis/assistance_sizing.py`. Assistance needed = max(0, price + closing costs - first loan - savings), with the first loan capped by the housing-ratio budget.
- Median home $633,926, 3% down, 7.40%, $10,000 savings (placeholder): lower income $264,236, area median $355,046, very low $444,593. 91% to 94% of that is an income gap. The best usable program (GSFA Platinum, 5.5% of price) covers 8% to 13%.
- A $35,000 program opens at most about 1 in 20 of the 746 sales. Lower income range at the median across three assumption bundles: $181,647 to $274,236 (scenarios, not confidence intervals).
- Credit band doesn't change the amount here, since the first loan always ends at or below 80% of price. Credit's effect on the interest rate isn't modeled.
- Each extra $1 of price adds about $1.16 of assistance. Price is an Assessor-value proxy, so the benchmark problem applies.
- Limits: placeholder savings, closing costs and program amounts; one city; one household size. Details in `NHS-ASSISTANCE-SIZING.md`. No change to BSR or coverage results, and no disparity claim.

---

## 2026-10-05: Benchmark inventory for real data

- Candidates: recorded sale price, assessed value, appraised value, repeat-sales index, condition-controlled model. None run on real records yet.
- For recent sales the assessed value is close to the sale price (Prop 13 resets at transfer), and appraisals are reported to land at or above contract price in over 90% of GSE purchases (Fannie Mae; figure not checked against the original). The real-data class may hold fewer than two independent standards. If so, the BSR is undefined there and the coverage audit carries the analysis.
- Next: decide which candidates are independent enough, before any real-data run.

---

## 2026-10-02: Housekeeping

- READMEs now lead with the two-benchmark result (sale price vs assessed value, factor 3.05 to 4.95 across 50 draws). 7.97 is described as the original four-estimate output.
- `compton_sales_2025_2026.csv` holds Assessor assessed values, not recorded sale prices. The scenario analysis uses it as a price proxy and the BSR modules don't.
- "Not run on real parcel records" applies to the BSR and coverage modules only.

---

## 2026-09-08: Multi-seed robustness, and a limitation

*Interpretation corrected on 2026-12-22, above. The numbers stand.*

- 50 seeds: BSR median 5.57 (IQR 5.22 to 6.39, range 4.00 to 9.38), sign flips in 50 of 50, median smallest |estimate| 0.026. The original seed's 7.97 sits inside the range.
- Coverage: group 0 median 94.5%, group 1 median 85.7% (below 88% in 48 of 50 seeds). The gap never falls below 4.8 points. Under-coverage means the model fails for that group. Over-coverage means wider, less precise intervals. Both are calibration failures.
- Limitation: `own model as truth` is the reciprocal of `sale price as truth` (`sale / pred - 1` vs `pred / sale - 1`), so the 100% sign flip is arithmetic. `log-space vs sale price` is the same comparison in log form (r = 0.994). Only two of the four choices ever set the ratio.
- BSR median by benchmark set: all four 5.57 (sign flips 100%); without `own model as truth` 4.54 (3.51 to 6.25, never); sale price vs assessed value only 3.76 (3.05 to 4.95, never).
- Revised claim: across 50 negative-control draws, two independently defensible reference standards gave disparity estimates differing by a factor of 3.05 to 4.95 on data with no disparity by construction.
- Planned: report three axes separately. Benchmark (BSR defined here only: sale price, assessed value, planned repeat-sales), functional form (level vs log) and direction (which quantity is the numerator).
- The demonstration is a negative control: zero disparity by construction, and the question is whether standard measurement choices produce one anyway.
- The per-seed CSV isn't tracked. Regenerate it with `--output-csv`.

---

## Related work

Notes on other fields that face the same problem (biostatistics, econometrics, accounting, metrology, psychometrics) are in [`docs/related-work.md`](docs/related-work.md).

## Reproducing

```bash
cd benchmark-sensitivity
pip install -e .
python examples/synthetic_demo.py                      # single seed
python examples/multi_seed.py --n-seeds 50             # distribution
python examples/multi_seed.py --n-seeds 50 --output-csv multi_seed_results.csv
pytest
```

The scenario analysis runs from the repo root: `python analysis/assistance_sizing.py` and `python -m pytest tests`.
