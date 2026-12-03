# DRAFT: Amendment 4 to ANALYSIS-PLAN.md

**Status: draft, not in effect.** Prepared 2026-12-03 from `SOURCED-INPUTS.md`. It takes
effect only when you review it, date it, and copy it into the Amendments section of
`ANALYSIS-PLAN.md`. Until then the plan's section 5 placeholders stand. Edit freely; the
wording below is a proposal.

Two decisions are yours and are left open on purpose:

- **[DECIDE A]** Whether to date and commit the plan itself at the same time (its header
  still says DRAFT). Section 10 puts "commit this plan" first.
- **[DECIDED B, 2026-12-03]** Insurance base is the projected 2026 value ($112), not the 2023
  observation. All CDI data predates the January 2025 Eaton and Palisades fires, after which
  California approved emergency rate increases (State Farm 17%, May 2025). A pre-fire 2023
  figure would understate what a 2026 buyer pays.

---

**Amendment 4, [DATE] (before any held-out city was pulled).**

- Reason: section 5 requires placeholder ranges to be anchored to a named source before the
  confirmatory run. Three of four now are (`analysis/sourced_inputs.py`,
  `SOURCED-INPUTS.md`). The values were taken from public sources, not chosen from results.
- **Property tax.** Base 1.602187% (Compton, FY 2026-27), range 1.589108% to 1.602187%
  (FY 2025-26 to 2026-27). Source: LA County Auditor-Controller TRA rates, read 2026-12-03,
  for the five TRAs holding 89% of Compton's residential parcels; all identical. The old
  range (1.00% to 1.25%) did not contain the true value. Fixed per-parcel charges remain
  unmodeled and push the barrier up.
- **Homeowners insurance.** Base $112 a month (Compton ZIPs 90220-90222, CDI SB 824 average
  premium for 2023, $1,058 a year, projected to 2026 at the observed 2018-23 growth of 8.2%
  a year), range $88 (2023 observed) to $196 (LA County average projected to 2026).
  Post-fire check (estimate): 2023 premium trended to 2025 and raised by State Farm's 17%
  emergency increase gives about $121 a month, inside the range. That increase is one
  insurer's, so it is a check, not the base. The fire affects Compton and every held-out
  candidate the same way (statewide filings, no candidate near a burn area), so it should not
  drive a label mismatch between cities.
- **Closing costs.** Base 2.45%, range 1.78% to 3.49%: HMDA 2024-25 Compton conventional
  purchase loans, section D loan costs (p25, median, p75), plus an estimated 0.83% for escrow
  cushion and prepaids. Closing costs affect the cash gap only, not required income.
- **Savings.** Still a placeholder. Not sourceable from public data; to be asked of NHS.
- **Held-out city rule added.** Before the confirmatory run, look up the TRA rates covering
  most of the city's residential parcels (roll field `TaxRateArea`, Auditor-Controller TRA
  lookup) and use that city's rate. Insurance and closing costs are re-pulled for that
  city's ZIPs and tracts with the same script.
  Rates for all five candidates were read 2026-12-03 (`docs/held-out-city-tax-rates.md`); none
  has a city levy as large as Compton's (1.13% to 1.31% for 2026-27).
- **Validation rerun.** `HMDA-VALIDATION.md` backed out implied ratios with a 1.1% tax rate.
  Rerun at the sourced values in `HMDA-VALIDATION-SOURCED.md`: the buyers' median implied
  front-end ratio rises from 0.41 to 0.43 (2024) and 0.39 to 0.41 (2025); the share above 43%
  rises from 39% to 49% and 30% to 40%. The 43% headline ratio stays "near observed buyers"
  (Amendment 2). The engine check still tracks the buyers' ratios (1.42 vs 1.43, 1.38 vs 1.38).
- Effect on Compton (exploratory): at the 25th-percentile home and HUD low cap, required
  income rises from $201,882 to $210,062 at 30% (1.52x to 1.58x the cap) and from $140,848 to
  $146,555 at 43% (1.06x to 1.10x). No headline label changes at base.
- This amendment uses Compton data, so it is post hoc for Compton. It was made before the
  held-out city was pulled, so it does not bias the confirmatory test.
