# Property tax rates for the held-out city candidates

Read 2026-12-03. Prepared for the Amendment 4 rule that the held-out city uses its own tax rate
(`docs/plan-amendment-4-DRAFT.md`). **No candidate city was pulled.** Only tax rate area (TRA)
parcel counts were queried, not values, base years or sales, so nothing here reveals an outcome,
and it does not pick the city. The plan's rule still decides that: first candidate in
alphabetical order with at least 100 retained parcels (`ANALYSIS-PLAN.md`, held-out city
selection).

Sources:
- Parcel counts by TRA: 2026 Assessor roll on ArcGIS Online (`Assessor Parcel Data Roll 2026`),
  `TaxRateArea_CITY` contains the city name, `UseType` in SFR, CND, R-I. The same query gives
  Compton 17,640 residential parcels with TRA 02800 at 12,094, close to the 17,826 and 12,160 in
  `analysis/sourced_inputs.py` (that count used a slightly different residential definition).
- Rates: LA County Auditor-Controller TRA lookup (onlineapps.auditor.lacounty.gov/TRA), FY 2025-26
  and FY 2026-27, read through a browser because the lookup blocks scripted cloud access. The
  lookup returned Compton TRA 2800 at 1.602187% for 2026-27, matching `SOURCED-INPUTS.md`.

| Candidate | Residential parcels | TRAs checked | Share covered | 2025-26 | 2026-27 | City levy |
|---|---|---|---|---|---|---|
| Baldwin Park | 13,899 | 02088, 02087, 02150 | 94% | 1.176960% | 1.202704% | none |
| Bell Gardens | 3,541 | 06351, 06321, 06489 | 95% | 1.137477% | 1.132499% | none |
| Lynwood | 9,183 | 06089, 06071, 06529 | 98% | 1.357632% | 1.314895% | 0.125% |
| Pomona | 29,725 | 07790, 07741, 13304, 11190, 07795, 07792 | 80% | 1.251894% | 1.250794% | none |
| South Gate | 14,142 | 00664, 07224, 00668, 03319, 15186 | 93% | 1.175148% to 1.206499% | 1.173222% to 1.205071% | none |
| *Compton (reference)* | *17,640* | *5 TRAs* | *89%* | *1.589108%* | *1.602187%* | *0.439147%* |

Every TRA checked within a city has the same total rate, except South Gate. South Gate's
parcel-weighted rate over the five TRAs is 1.176897% (2026-27) and 1.178887% (2025-26); TRA 00664
alone (68% of parcels) is 1.173222% and 1.175148%.

2026-27 components (percent of value):

| Candidate | General levy | City | Unified schools | Community college | Metro Water |
|---|---|---|---|---|---|
| Baldwin Park | 1 | 0 | 0.134479 | 0.059725 | 0.0085 |
| Bell Gardens | 1 | 0 | 0.08058301 | 0.043416 | 0.0085 |
| Lynwood | 1 | 0.125 | 0.151416 | 0.029979 | 0.0085 |
| Pomona | 1 | 0 | 0.182569 | 0.059725 | 0.0085 |
| South Gate (TRA 00664) | 1 | 0 | 0.121306 | 0.043416 | 0.0085 |

Caveats:
- Compton's rate is the highest of the six; every candidate is 0.29 to 0.47 points lower. At the
  same price and income the held-out city will show a smaller barrier on the tax axis alone, so
  a label mismatch between the cities could come partly from tax, not only from prices. The
  tornado in each report shows how much of the gap tax explains.
- Pomona's six TRAs cover only 80% of its residential parcels (72 TRAs in all); the remaining 20%
  were not checked. All six checked share one rate.
- Fixed per-parcel charges (assessments that are not a percent of value) are not in these rates,
  as for Compton.
- Insurance and closing costs for the held-out city are not pulled here; Amendment 4 says to
  re-pull them with `analysis/sourced_inputs.py` for that city's ZIPs and tracts.
- Baldwin Park and Pomona are in the San Gabriel Valley and were dropped from the candidate list
  on 2026-12-03, before any candidate was pulled (`ANALYSIS-PLAN.md`). Their rows stay here for
  the record. The remaining order is Bell Gardens, Lynwood, South Gate.
