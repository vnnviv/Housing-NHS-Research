# Housing Measurement Research

Code and notes on how measurement choices manufacture findings in housing policy and valuation. When a rule is indexed to a number that has drifted from what it claims to measure, the rule reproduces the drift as a finding, with no biased intent anywhere.

The Compton scenario analysis was built working with Neighborhood Housing Services of LA County (NHS). 

---

## benchmark-sensitivity/

Two diagnostics for disparity estimates that depend on a benchmark nobody can observe. Full argument and usage: [module README](benchmark-sensitivity/README.md).

**Benchmark sensitivity** reports a disparity under each defensible benchmark, with intervals, the range between them, and a direction only when all of them agree. The Benchmark Sensitivity Ratio (BSR) is now a secondary figure, because it blows up when any estimate is near zero.

**Conformal coverage auditing** checks whether calibrated prediction intervals contain actual sale prices equally often in each subgroup, and splits a gap into shift, model error and sale noise. A gap alone does not show the model failed.

All published results so far are synthetic, and the size of the disagreement between benchmarks is an assumption of the simulation. Earlier claims here said otherwise and were corrected on 2026-12-22; see [`FINDINGS.md`](FINDINGS.md). Draft plan for real data: [`docs/paper2-analysis-plan-DRAFT.md`](docs/paper2-analysis-plan-DRAFT.md). Code: `analysis/avm_audit.py`, run on real Cook County sales with fake group labels only; it refuses real ones until the plan is final.

```bash
cd benchmark-sensitivity
pip install -e .
python examples/synthetic_demo.py
pytest
```

## Down-payment scenario analysis (repository root)

A separate affordability analysis for Compton, CA. It is scenario modeling, not a disparity estimate, and makes no claim about algorithmic bias.

- **Data:** `analysis/data/compton_sales_2025_2026.csv`, 760 rows from the LA County Assessor roll, pulled 2026-09-18. These are base-year assessed values for 2025-26 transfers, **not recorded sale prices**. They serve as a price proxy after dropping 14 transfers under $200,000 and 125 whose values are neither a whole-$100 price nor a 2%-indexed one (partial or blended reassessments; see `FINDINGS.md`, 2026-11-05).
- **Code:** `analysis/downpayment_scenarios.py` (scenario model, with `NHS-Downpayment-Scenarios.xlsx`) and `analysis/assistance_sizing.py` (how much assistance a household needs, split into a cash part and an income part). Tests are in `tests/`.
- **Results:** [`NHS-ASSISTANCE-SIZING.md`](NHS-ASSISTANCE-SIZING.md).
- **Cap sensitivity (exploratory):** `analysis/cap_sensitivity.py` inverts the sizing model to ask what income a recent Compton sale requires, compares it with named program caps, and reports flip points and a tornado. Governing plan: [`ANALYSIS-PLAN.md`](ANALYSIS-PLAN.md). Output: [`NHS-CAP-SENSITIVITY.md`](NHS-CAP-SENSITIVITY.md). Tests: `tests/test_cap_sensitivity.py`. Held-out city: `analysis/pull_city.py` (run locally), `analysis/acs_renter_income.py` (needs a Census key), figures via `analysis/make_figures.py`. Literature check: [`docs/novelty-search.md`](docs/novelty-search.md). Real-buyer check with public HMDA loans: `analysis/hmda_validation.py` and [`HMDA-VALIDATION.md`](HMDA-VALIDATION.md); rerun at the sourced tax and insurance values in [`HMDA-VALIDATION-SOURCED.md`](HMDA-VALIDATION-SOURCED.md). Held-out candidates' tax rates: [`docs/held-out-city-tax-rates.md`](docs/held-out-city-tax-rates.md). **Held-out result (Lynwood, confirmatory):** [`HELD-OUT-RESULT.md`](HELD-OUT-RESULT.md).
- **Literature alignment (exploratory):** `analysis/literature_alignment.py` restates the cap results in the terms of the closest prior work (Perkins et al., *Cityscape* 2020): a Perkins-comparable scenario, eligibility-window headline with a cap-based HUD affordability index, gaps binned by program type, and a Dream For All check. Output: [`LITERATURE-ALIGNMENT.md`](LITERATURE-ALIGNMENT.md). Rationale: [`docs/prior-work-review.md`](docs/prior-work-review.md). Tests: `tests/test_literature_alignment.py`.
- **Sourced inputs (exploratory):** `analysis/sourced_inputs.py` replaces the plan's placeholder tax, insurance and closing-cost ranges with public-data values (county TRA rates, CDI ZIP premiums, HMDA loan costs) and shows the effect. Output: [`SOURCED-INPUTS.md`](SOURCED-INPUTS.md). Plan change: [`docs/plan-amendment-4-DRAFT.md`](docs/plan-amendment-4-DRAFT.md) (adopted 2026-12-03; the file keeps its old name). Reading notes: [`docs/reading-notes-dec-2026.md`](docs/reading-notes-dec-2026.md).
- **Lynwood closing costs (sensitivity note):** `analysis/lynwood_closing_costs.py` re-pulls the held-out city's closing costs from HMDA, as Amendment 4 asks, after the held-out run. Ratios do not move; only the cash gap does. Output: [`LYNWOOD-CLOSING-COSTS.md`](LYNWOOD-CLOSING-COSTS.md).
- **Debt-ratio sensitivity (45% and 50%):** `analysis/dti_sensitivity.py` reruns the Compton and Lynwood headline at the 45% and 50% debt ratios NHS reports affordable programs use, as a front-end upper bound and as a back-end limit, and finds the housing ratio at which the gap closes. Sensitivity only; the held-out test is used up. Output: [`DTI-SENSITIVITY.md`](DTI-SENSITIVITY.md).
- **Precision of the 25th-percentile price (sensitivity):** `analysis/price_percentile_check.py` gives sampling intervals, other percentiles, the result with the round-value filter off, and the share of homes within reach. Discussed in [`docs/research-review-2026-12-23.md`](docs/research-review-2026-12-23.md).

## Prop 13 roll versus market by tract (repository root, exploratory)

`analysis/prop13_gap.py` measures how far 2026 roll values sit below market in San Gabriel Valley and South LA tracts, against HMDA property values and against same-tract resets per sqft, and by base-year cohort. Output: [`Q5-PROP13-GAP.md`](Q5-PROP13-GAP.md) and `analysis/data/q5_tracts.csv`. Tests: `tests/test_prop13_gap.py`. Descriptive only; it shows why assessed value cannot serve as a valuation benchmark here.

## Setup and tests

```bash
pip install -r requirements.txt
python -m pytest tests
cd benchmark-sensitivity && python -m pytest
```

GitHub runs both suites on every push (`.github/workflows/tests.yml`).

## Notes

- [`STATUS.md`](STATUS.md): current state, limitations, next steps, data sources.
- [`FINDINGS.md`](FINDINGS.md): dated log of results and corrections.
- [`sources/`](sources/): HUD income limit methodology (FY23, FY25, FY26) and the CFPB AVM quality control guide, as markdown.

## Status

Early-stage. The synthetic demonstration is reproducible under seed `20260905`. The benchmark-sensitivity and coverage modules have been run on real Cook County sales only with placebo group labels, so no real disparity has been estimated. The scenario analysis does not feed them. The Q5 roll analysis uses real parcel data but is descriptive. No empirical claim about algorithmic bias in any real housing market is made or implied.

## License

MIT. See [LICENSE](LICENSE). Please cite if it informs published work.
