# HMDA check at sourced tax and insurance: Compton (EXPLORATORY)

Same loans, filters and arithmetic as `HMDA-VALIDATION.md`; only the tax rate and insurance change. Setting A reproduces that file. Implied front-end ratio: each buyer's own loan terms, the engine's conventional mortgage-insurance card. Engine check: required income at a 30% ratio divided by actual income; it should track the last column if the engine's arithmetic reproduces real loans. Shares at or below each income cap do not depend on tax or insurance and are not repeated.

Tracts: 24 with their internal point inside Compton; 21 edge tracts excluded.

## 2024

289 owner-occupied, first-lien, single-family purchase originations in Compton tracts.

| Setting | Tax | Insurance | Implied front-end p25 / median / p75 | Share above 30% | Share above 43% | Engine check median | Median / 0.30 |
|---|---|---|---|---|---|---|---|
| A. Repo placeholders | 1.1000% | $150 | 0.35 / 0.41 / 0.45 | 86% | 39% | 1.36 | 1.36 |
| B. Amendment 4 draft base | 1.6022% | $112 | 0.37 / 0.43 / 0.48 | 89% | 49% | 1.42 | 1.43 |
| C. Sourced low end | 1.5891% | $88 | 0.37 / 0.43 / 0.47 | 89% | 47% | 1.41 | 1.42 |

## 2025

363 owner-occupied, first-lien, single-family purchase originations in Compton tracts.

| Setting | Tax | Insurance | Implied front-end p25 / median / p75 | Share above 30% | Share above 43% | Engine check median | Median / 0.30 |
|---|---|---|---|---|---|---|---|
| A. Repo placeholders | 1.1000% | $150 | 0.33 / 0.39 / 0.45 | 83% | 30% | 1.32 | 1.31 |
| B. Amendment 4 draft base | 1.6022% | $112 | 0.35 / 0.41 / 0.47 | 85% | 40% | 1.38 | 1.38 |
| C. Sourced low end | 1.5891% | $88 | 0.35 / 0.41 / 0.46 | 85% | 39% | 1.38 | 1.37 |

Source note (2026-12-03): HMDA 2024 and 2025 LA County purchase originations (CFPB Data Browser) and TIGERweb 2020 tracts, read on 2026-12-03. The machine that built this file could not reach either host, so the figures were computed in a browser with a line-for-line port of `hmda_validation_sourced.py`, applied to the same public files. The port reproduces every figure in `HMDA-VALIDATION.md` at setting A, and matches the Python functions to 12 digits on the test rows in `tests/test_hmda_validation_sourced.py`. Running `python analysis/hmda_validation_sourced.py` regenerates this file from the source data.
