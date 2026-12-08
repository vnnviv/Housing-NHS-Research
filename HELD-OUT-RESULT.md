# Held-out city result: Lynwood (CONFIRMATORY)

Run 2026-12-03 under `ANALYSIS-PLAN.md` as committed on 2026-12-03 (Amendments 1 to 4), once.
Full report: `NHS-CAP-SENSITIVITY-LYNWOOD.md`. Compton rerun at the same Amendment 4 rules,
for the side-by-side: `NHS-CAP-SENSITIVITY-COMPTON-AMENDMENT4.md` (exploratory, as every Compton
result is).

## Candidate selection

| Order | City | Single-family parcels with a 2025-26 reset | Retained after filters | Outcome |
|---|---|---|---|---|
| 1 | Bell Gardens | 57 | at most 57 | below the 100 minimum; range only, no file written |
| 2 | Lynwood | 233 | 183 (4 below the $200,000 floor, 46 not a market value) | **held-out city** |

Baldwin Park and Pomona were dropped before any pull (San Gabriel Valley). South Gate was not pulled.

## Preregistered comparison

25th-percentile home, `R` = $0, base assumptions, HUD low = HCD moderate cap ($133,250).

| City | 25th-percentile price | Ratio | Required income | Multiple of cap | Label across the grid |
|---|---|---|---|---|---|
| Compton | $580,700 | 30% | $210,062 | 1.58x | unreachable in every cell |
| Lynwood | $635,000 | 30% | $222,420 | 1.67x | unreachable in every cell |
| Compton | $580,700 | 43% | $146,555 | 1.10x | mixed (50 of 360 cells) |
| Lynwood | $635,000 | 43% | $155,176 | 1.16x | mixed (16 of 360 cells) |

**Match at both ratios.** In both cities a household at the cap cannot reach the
25th-percentile home at base assumptions, and the labels are the same (unreachable at 30%,
mixed at 43%). Per Amendment 2, a confirmatory match requires the same label at both ratios; it
holds. Reachability at 43% is not affordability (Amendment 3).

**The result is DTI-dependent.** "Cannot reach" holds at front-end ratios of 30% and 43% only.
NHS reports that affordable programs qualify buyers at debt ratios up to 45% or 50% (2026-12-07).
A sensitivity run added afterwards (`DTI-SENSITIVITY.md`; not part of this test, which is used up)
finds the gap closes at a housing ratio of 47.3% in Compton and 50.1% in Lynwood. Read as back-end
ratios, 45% closes it in neither city, and 50% closes it only in Compton and only for a household
with at most $301 a month of other debt. State the ratio, and whether it is front-end or back-end,
with any reachability claim.

Without the round-value filter (Amendment 3 sensitivity): Lynwood 25th percentile $575,000,
1.51x at 30% and 1.06x at 43%; Compton $559,482, 1.52x and 1.06x. Same sign in both.

## Inputs

| Input | Compton | Lynwood | Source |
|---|---|---|---|
| Tax (base; range) | 1.602187%; 1.589108% to 1.602187% | 1.314895%; 1.314895% to 1.357632% | Auditor-Controller TRA rates, FY 2026-27 and 2025-26 (`docs/held-out-city-tax-rates.md`) |
| Insurance a month (base; range) | $111.50; $88 to $196 | $91.82; $75.14 to $196 | CDI SB 824 homeowners, All Companies; ZIPs 90220-90222 and 90262; 2023 projected to 2026 at each area's 2018-23 growth (8.2%, 6.9%); high end LA County projected |
| Rate | 7.40% | 7.40% | PMMS 2026-10-08, range 5.98% to 7.79% |
| Closing costs | engine 2.5% | engine 2.5% in this run; re-pulled 2026-12-08: 2.59% (1.81% to 3.30%) | HMDA 2024-25 section D plus estimated prepaids (`LYNWOOD-CLOSING-COSTS.md`); affects the cash gap only, not required income |
| Savings | placeholder | placeholder | NHS |

Lynwood CDI average homeowners premium: $646 (2018) to $902 (2023). The Compton values reproduce
`SOURCED-INPUTS.md` exactly.

## Limits

- Prices are Assessor base-year values for 2025-26 resets, not recorded sale prices, in both
  cities. The round-value filter is a heuristic.
- One held-out city, 183 parcels. A match supports the Compton finding; it does not establish
  it for LA County.
- Insurance projections are extrapolations from pre-2025-fire data.
- Closing costs were not re-pulled for Lynwood in this run, as Amendment 4 asks. They were
  re-pulled afterwards (2026-12-08, `LYNWOOD-CLOSING-COSTS.md`) as a cost-input update, not a
  second test: 2.59% all-in at the median versus the 2.5% placeholder. The ratios above do not
  move (closing costs are not in required income); cash need on the 25th-percentile home at 3%
  down rises by about $550.
- Data read 2026-12-03 through a browser on the owner's computer, because the county parcel
  service and the CDI site block cloud machines. The parcel rows are in
  `analysis/data/lynwood_2025_2026.csv`.
