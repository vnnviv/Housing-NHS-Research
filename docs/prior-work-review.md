# Prior-work review and changes for a Cityscape Data Shop submission

Written 2026-11-27. Companion to `analysis/literature_alignment.py` and its output
`LITERATURE-ALIGNMENT.md`. Existing analyses and reports are unchanged. This file says what
the closest prior work already did, what is left that is this project's own, and what was
changed in response. It supersedes the novelty discussion in `docs/novelty-search.md` only
where it says so.

## Venue: Cityscape Data Shop (verified 2026-11-27 on huduser.gov)

| Issue | Proposal due | Notification | Draft | Final |
|---|---|---|---|---|
| July | Nov 30 | 1st week Dec | Jan 11 | Feb 28 |
| **November (target)** | **Apr 30** | **1st week May** | **Jun 1** | **Jun 30** |
| March (fallback) | Jul 31 | 1st week Aug | Sep 1 | Sep 30 |

Proposal: a Word document of two paragraphs or less that (1) states the objectives, (2)
describes the data method, highlighting a new or uncommon technique or an overlooked source
or application of data, (3) summarizes results and implications, (4) states the principal
conclusions. Subject line "Data Shop Submission for [Publication Month]" to
datashop@hud.gov. Final article about 3,000 words excluding abstract, exhibits and references.

**Consequence for framing.** Data Shop publishes data methods. The submission is a methods
note on using Prop 13 base-year resets as a transaction-price proxy for program-cap
analysis, with Compton as the worked example. It is not a paper whose headline is a Compton
finding.

## Perkins et al. is the parent method

Perkins, Rieger, Spader and Herbert, "The Potential for Shared Equity and Other Forms of
Down Payment Assistance to Expand Access to Homeownership," *Cityscape* 22(1), 2020,
pp. 147-185. Read in full as the October 2019 JCHS working paper. The published version was
not read; check that the numbers below did not change.

| | Perkins et al. | This repo |
|---|---|---|
| Unit | Potential homeowners in the 2014 SIPP (51.2M weighted) | A household at a named program's income cap |
| Price | ACS county 25th/50th percentile of owned homes, 2013 | Assessor 2025-26 reset values, round-value filtered, HMDA-checked |
| Geography | County | City (Compton), sub-county |
| Terms | FHA 3.5% down, 31%/43%, 4.5%, 3% closing financed, insurance 0.35% and MI 0.85% of value | 3% conventional (FHA as alternative), 30% and 43% front-end, 7.40%, 2.5% closing, rate-card MI |
| Assistance | Down shortfall + (needed mortgage minus mortgage 31% of income supports) | Cash gap + principal reduction. **Same decomposition** |
| Uncertainty | Point estimates; 2016 ACS values as sensitivity | Grid, flip points, tornado, held-out city (planned) |

The decomposition is theirs. `LITERATURE-ALIGNMENT.md` section C runs their assumptions on
the same Compton homes so the comparison is like for like. Deviations, stated there too:
property tax is the repo's 1.1% rather than their state-specific 2015 Tax Foundation rate
(not looked up), and there is no debt data, so no back-end test.

### The 91-94% result is mostly arithmetic

At a fixed income, the cash part of the gap grows with about 5.5% of price and the income
part with the whole loan the budget cannot carry. `LITERATURE-ALIGNMENT.md` section D
tabulates it: for a $133,250 household the income share is 57% at a price-to-income of 3.0,
84% at 3.5 and 90% at 4.5. The 10th-percentile Compton home ($515,000) is already 3.9x
that cap. Perkins et al.'s
expensive-county results (price-to-income 5 or above: 23% of potential buyers need over
$250,000 for the median home and about a third need over $100,000) imply the same thing.

**Change:** the income share is no longer a headline. It stays in the older reports, which
are unchanged, and is described here as a property of the decomposition.

### Reconciliation with the wealth-constraint literature (draft paragraph)

> A long literature finds that wealth constraints bind more often than income constraints
> (Linneman and Wachter 1989; Barakova et al. 2003; Wilson and Callis 2013, where 1.8% of
> renter families were constrained by income alone, 24.8% by savings alone and 73.6% by
> both). Our result that most of the assistance a household needs closes an income gap does
> not contradict it. Those studies count *who is constrained* across the renter population,
> nationally or by state, against modestly priced homes. We measure *how many dollars* close
> the gap for a household at a program's income cap in a high-cost market. In dollar terms,
> a binding income constraint in such a market dwarfs a binding wealth constraint, because
> the first scales with the loan and the second with the down payment. Perkins et al. (2020)
> show the same scaling by county price-to-income ratio.

Barakova et al. figures (62% / 3% / 10%) and Wilson and Callis figures are as quoted in
Perkins et al.; read the originals before citing.

## What is this project's own

1. **The data technique.** Base-year resets as a transaction-price proxy, cleaned with the
   round-value filter (`market_price()`), validated against HMDA property values (proxy 2-4%
   low after filtering; engine reproduces real loans' implied ratios, 1.36 vs 1.36 in 2024).
   Perkins et al. used ACS values for all owned homes and had to check recent movers
   separately. This is the Data Shop contribution.
2. **Program design as the unit.** Whether an eligibility window exists for a named cap,
   against sub-county prices. CalHFA's December 2025 board handout builds a window at county
   level (excluding renters above program limits and below the 10th-percentile FHA buyer
   income); this tests it against actual sales below the county level.
3. **A direct test of a stated claim.** CalHFA says it reviewed affordability at the reduced
   Dream For All limits. `LITERATURE-ALIGNMENT.md` section E checks that for Compton.

## Replacement headline

From `LITERATURE-ALIGNMENT.md` sections A and B (Compton, exploratory, placeholders intact):

- **HUD low = HCD moderate ($133,250), 25th-percentile home ($580,700).** No window at 30%
  (1.52x, index 0.66, gap about $203,000, beyond typical shared equity) or at 43% (1.06x,
  index 0.95, gap about $45,000, in the shared-equity range).
- **Across all 621 retained sales at that cap.** At 30%, 93% need over $100,000. At 43%,
  50% need over $100,000 and 31% fall in the $25,000-$100,000 shared-equity range.
- **Best usable program** (GSFA Platinum, 5.5% of price) sits in the typical-DPA class.
  The gap at the cap is shared-equity scale or beyond, which ties the finding to Dream For
  All, itself a shared-appreciation loan.
- **Dream For All at its LA limit (~$168,000) with a 20%-of-price contribution.** The window
  exists at the 25th percentile at 30% (0.99x, barely) and at 43%, and closes at the median at
  30% (1.09x). The contribution model (cash gap first, remainder to principal) is a modeling
  choice, not CalHFA's rule.

## CalHFA limits: resolved

- **$214,000** is the Los Angeles County limit in "2026 Government & Conventional Income
  Limits For All CalHFA's First Mortgage and Subordinate Mortgages," effective 06.30.2026,
  which excludes Dream For All. Read directly from calhfa.ca.gov on 2026-11-27. This closes
  `STATUS.md` next step 3.
- **Dream For All, LA County: about $168,000** (CalHFA press release, 2026-01-16). The
  FY2024-25 report describes the Dream For All limits as about 120% of AMI.

## HMDA income caveat (corrects an earlier note)

HMDA income is the income the lender relied on, and it **does** include co-applicants
(`HMDA-VALIDATION.md`: 42% of buyers at or below $133,250 had a co-applicant). An earlier
note said it might leave co-borrower income out; that was wrong. What it does leave out:
income of household members not on the loan; gifts, down-payment assistance and other cash
at closing, which HMDA does not report; and household size, so comparing with 4-person caps
is rough. So "about three in ten buyers had reported incomes at or below the cap" is not
evidence that cap-level households can buy: some of them had help that HMDA does not show,
or are smaller households facing lower caps. How they made it work is a question for NHS
Lending and Counseling, not for HMDA.

## Changes made, and not made

| Recommendation | Status |
|---|---|
| Frame as a Data Shop methods note | This file. Proposal not drafted yet |
| Name Perkins as the base method; run a comparable scenario | Done, `LITERATURE-ALIGNMENT.md` section C |
| Replace the 91-94% headline | Done, sections A and B; old reports left as they were |
| HUD Homebuyer Affordability Index | Done, cap-based version in section A |
| Reconcile with wealth-constraint literature | Draft paragraph above |
| Second city | **Not run.** See below |
| Attribute the $214k limit | Done, above |
| HMDA income caveat | Done, above (with a correction) |

**Why the held-out city was not run.** `ANALYSIS-PLAN.md` is still marked DRAFT, and its
order of work (section 10) is: commit the plan, source the placeholder ranges (tax,
insurance, savings, closing costs), then pull the held-out city and run it once. The ranges
are not sourced. Running the city now spends the only confirmatory test on placeholder
ranges, and it cannot be re-run cleanly. Practical note: the ArcGIS Online roll layer used
by `prop13_gap.py` is reachable from cloud machines (checked 2026-11-27), so `pull_city.py`
could be pointed at it instead of the county GIS service once the plan is ready.

**Not verified in this pass.** Current FHA annual MIP (the repo carries 0.55%) and current
California homeowners insurance levels. Both are inputs to the current-terms scenario;
source them before the confirmatory run.

## Not read

Full CalHFA reports (FY2024-25 report, Lessons Learned, December 2025 board handout: seen
in excerpt); Wilson and Callis (2013); Herbert and Tsen, *Cityscape* 9(2), 2007; Theodos et
al. (2017); Barakova et al. (2003); the published *Cityscape* version of Perkins et al.

## Sources

- HUD, Call for Papers: Cityscape Data Shop. https://www.huduser.gov/PORTAL/node/8492
- Perkins, Rieger, Spader, Herbert (2019 working paper). https://www.jchs.harvard.edu/sites/default/files/media/imp/harvard_jchs_housing_tenure_symposium_perkins_2019.pdf
- Linneman and Wachter (1989), abstract. https://econpapers.repec.org/RePEc:bla:reesec:v:17:y:1989:i:4:p:389-402
- CalHFA board handout, 2025-12-11. https://calhfa.ca.gov/about/events/board-meetings/books/2025/20251211/202501211-handout-3.pdf
- CalHFA Dream For All Annual Report FY2024-25. https://cloud.calhfa.ca.gov/about/press/reports/DFA-Report-2026-01.pdf
- CalHFA press release, 2026-01-16. https://calhfa.ca.gov/about/press/press-releases/2026/pr2026-01-16.htm
- CalHFA 2026 income limits (first and subordinate mortgages). https://calhfa.ca.gov/homeownership/limits/income/income.pdf
- HUD Homebuyer Affordability Index. https://www.huduser.gov/Portal/node/11434
