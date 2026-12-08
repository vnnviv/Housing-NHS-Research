r"""
Debt-ratio sensitivity: Compton and Lynwood at 30%, 43%, 45% and 50%.

SENSITIVITY ONLY. The held-out test (Lynwood, 2026-12-03) is used up. Nothing here is a
new confirmatory result, and the preregistered headline in HELD-OUT-RESULT.md is unchanged.

Why: NHS of LA County (Lori Gay, email 2026-12-07) says affordable programs qualify buyers
at debt ratios "up to 45 or 50", not 30%. Fannie Mae's Selling Guide B3-6-02 (04/02/2025)
caps the total debt-to-income ratio at 45% for manual underwriting (with credit score and
reserve requirements) and 50% through Desktop Underwriter; the total includes the housing
payment plus other monthly debts. That is a BACK-END ratio.

The engine only knows a FRONT-END ratio (housing payment over income). Two readings:

  A. Upper bound: treat 45% / 50% as front-end, i.e. the household has no other debt at all.
     This is the most generous case the engine can run.
  B. Back-end: the household's housing ratio is 45% / 50% minus its other debts. The table
     reports the most other debt (share of income, and dollars a month at the cap) a
     household at the cap could carry and still qualify. This needs no assumption about
     what other debt NHS clients carry; it shows how much room there is.

The break-even front-end ratio is the housing ratio at which a household earning exactly the
cap can carry the 25th-percentile home. It does not depend on which DTI is assumed.

Inputs reproduce the Amendment 4 runs (NHS-CAP-SENSITIVITY-COMPTON-AMENDMENT4.md and
NHS-CAP-SENSITIVITY-LYNWOOD.md): rate 7.40%, 3% down, conventional, 700-719 credit band,
R = 0, HUD low = HCD moderate cap ($133,250), city tax and insurance as sourced.

Usage, from the repo root:
    python analysis/dti_sensitivity.py
"""

import copy
from dataclasses import replace
from pathlib import Path

import cap_sensitivity as cs
import downpayment_scenarios as dps

ROOT = Path(__file__).resolve().parent.parent
RATIOS = (0.30, 0.43, 0.45, 0.50)
BACK_END = (0.45, 0.50)

# Same flags as the Amendment 4 runs (HELD-OUT-RESULT.md, Inputs table).
CITIES = [
    {"label": "Compton", "csv": ROOT / "analysis" / "data" / "compton_sales_2025_2026.csv",
     "tax": 0.01602187, "tax_range": (0.01589108, 0.01602187),
     "insurance": 111.50, "insurance_range": (88.0, 196.0)},
    {"label": "Lynwood", "csv": ROOT / "analysis" / "data" / "lynwood_2025_2026.csv",
     "tax": 0.01314895, "tax_range": (0.01314895, 0.01357632),
     "insurance": 91.82, "insurance_range": (75.14, 196.0)},
]

_AXES0 = copy.deepcopy(cs.UNCERTAINTY_AXES)
_GRID0 = copy.deepcopy(cs.GRID)


def _reset_globals():
    cs.UNCERTAINTY_AXES.clear()
    cs.UNCERTAINTY_AXES.update(copy.deepcopy(_AXES0))
    cs.GRID.clear()
    cs.GRID.update(copy.deepcopy(_GRID0))


def breakeven_ratio(price, p, cap, reduction=0.0):
    """Front-end ratio at which a household earning exactly cap carries the home."""
    loan = cs.loan_after_reduction(price, p, reduction)
    return cs.monthly_payment(price, loan, p) * 12.0 / cap


def grid_breakeven(price, p, cap):
    """(min, max) break-even front-end ratio across the 360-cell grid."""
    vals = []
    for cell in cs.grid_cells():
        q = replace(p, rate=cell["rate"], mi_scale=cell["mi_scale"],
                    tax_rate=cell["tax_rate"], insurance_monthly=cell["insurance_monthly"])
        vals.append(breakeven_ratio(price * cell["price_mult"], q, cap))
    return min(vals), max(vals)


def run_city(city):
    _reset_globals()
    over = cs.set_sourced_inputs(city["tax"], city["tax_range"],
                                 city["insurance"], city["insurance_range"])
    rows = dps.load_rows(city["csv"])
    bench = dps.price_benchmark(rows)
    price = bench["p25"]
    p = cs.Params(rate=0.0740, **over)
    name, cap = cs.HEADLINE_CAP
    short = [c for c in cs.CAPS if c[0] == name]
    out = {"label": city["label"], "n": bench["n"], "price": price, "cap": cap, "rows": []}
    for dti in RATIOS:
        y = cs.required_income(price, replace(p, housing_dti=dti), 0.0)
        g = cs.grid_summary(price, p, 0.0, dti, short)
        out["rows"].append({"dti": dti, "required": y, "ratio": y / cap,
                            "label": g["labels"][name]})
    f = breakeven_ratio(price, p, cap)
    out["breakeven"] = f
    out["breakeven_grid"] = grid_breakeven(price, p, cap)
    out["piti"] = f * cap / 12.0
    out["back_end"] = [{"dti": d, "room": d - f, "room_dollars": (d - f) * cap / 12.0}
                       for d in BACK_END]
    _reset_globals()
    return out


def pct(x, nd=0):
    return f"{x * 100:.{nd}f}%"


def build_report(results):
    L = []
    add = L.append
    add("# Debt-ratio sensitivity: 45% and 50% (SENSITIVITY ONLY)")
    add("")
    add("**Sensitivity, not a new test.** The held-out test (Lynwood) was run once on 2026-12-03 "
        "and is used up. The preregistered comparison in `HELD-OUT-RESULT.md` stays at 30% and 43%. "
        "This file adds 45% and 50% because NHS of LA County reports that affordable programs "
        "qualify buyers at debt ratios up to 45% or 50% (email from Lori Gay, 2026-12-07). "
        "Not a finding about NHS clients.")
    add("")
    add("Generated by `analysis/dti_sensitivity.py`. 25th-percentile home, no principal reduction "
        "(`R` = $0), HUD low = HCD moderate cap ($133,250, 4 persons). Rate 7.40% (PMMS "
        "2026-10-08), 3% down, conventional, 700-719 credit band, each city's sourced tax and "
        "insurance (Amendment 4). Same inputs as `NHS-CAP-SENSITIVITY-COMPTON-AMENDMENT4.md` and "
        "`NHS-CAP-SENSITIVITY-LYNWOOD.md`; the 30% and 43% rows reproduce them.")
    add("")
    add("## The ratio problem, stated first")
    add("")
    add("The engine uses a **front-end** ratio: housing payment (principal, interest, tax, "
        "insurance, mortgage insurance) over income. The 45% and 50% figures are almost certainly "
        "**back-end** ratios: housing payment plus all other monthly debts, over income. Fannie "
        "Mae's Selling Guide B3-6-02 (04/02/2025) sets the maximum total DTI at 36% for manual "
        "underwriting, up to 45% with credit score and reserve requirements, and 50% through "
        "Desktop Underwriter, where total obligations include the housing payment and other "
        "debts (verified 2026-12-08). Lori's email says \"debt ratios\" without saying which; "
        "reading them as back-end is **an assumption**, though the standard one.")
    add("")
    add("So the table below has two readings:")
    add("")
    add("- **A. As front-end (upper bound).** Treats 45% and 50% as the housing ratio, which "
        "means the household has no car loan, student loan or card balance at all. This is the "
        "most generous case the engine can run.")
    add("- **B. As back-end.** The household's housing ratio is 45% or 50% minus its other debts. "
        "Section 2 shows how much other debt a household at the cap could carry and still qualify.")
    add("")
    add("## 1. Required income at each ratio (reading A)")
    add("")
    add("| City | 25th-percentile price | Ratio | Required income | Multiple of cap | Across the grid |")
    add("|---|---|---|---|---|---|")
    for r in results:
        for row in r["rows"]:
            tag = " (preregistered)" if row["dti"] in (0.30, 0.43) else " (sensitivity)"
            add(f"| {r['label']} | {dps.money(r['price'])} | {pct(row['dti'])}{tag} | "
                f"{dps.money(row['required'])} | {row['ratio']:.2f}x | {row['label']} |")
    add("")
    add("A multiple at or below 1.00x means a household earning exactly the cap can carry the "
        "25th-percentile home at base assumptions. The grid is the same 360 cells as the "
        "Amendment 4 reports (rate, price, mortgage insurance, tax, insurance).")
    add("")
    add("## 2. Where the gap closes, and how much other debt it allows (reading B)")
    add("")
    add("| City | Monthly housing payment | Break-even front-end ratio (base) | Across the grid | "
        "Other debt allowed at 45% back-end | Other debt allowed at 50% back-end |")
    add("|---|---|---|---|---|---|")
    for r in results:
        lo, hi = r["breakeven_grid"]
        cells = []
        for b in r["back_end"]:
            if b["room"] < 0:
                cells.append(f"none: housing alone exceeds {pct(b['dti'])}")
            else:
                cells.append(f"{pct(b['room'], 1)} of income ({dps.money(b['room_dollars'])}/mo)")
        add(f"| {r['label']} | {dps.money(r['piti'])} | {pct(r['breakeven'], 1)} | "
            f"{pct(lo, 1)} to {pct(hi, 1)} | {cells[0]} | {cells[1]} |")
    add("")
    add("The break-even ratio is the housing ratio at which a household earning exactly $133,250 "
        "carries the 25th-percentile home. It does not depend on which DTI is assumed. Under a "
        "back-end limit, the household qualifies only if its other monthly debts fit in the room "
        "shown; any car or student loan payment larger than that puts it back above the cap.")
    add("")
    add("## 3. How to read this")
    add("")
    add("- The \"unreachable in every cell\" label holds at a 30% ratio only. At 43%, 45% and 50% "
        "the label is mixed in both cities.")
    for r in results:
        b45, b50 = r["back_end"]
        gap50 = r["rows"][-1]["required"] - r["cap"]
        if gap50 > 0:
            at50 = (f"even at 50% treated as front-end it needs {dps.money(gap50)} a year "
                    f"more than the cap")
        else:
            at50 = (f"treated as front-end, 50% puts required income {dps.money(-gap50)} a year "
                    f"below the cap")
        if b50["room"] < 0:
            be = "as a back-end ratio, neither 45% nor 50% closes it for any household"
        elif b45["room"] < 0:
            be = (f"as a back-end ratio, 45% does not close it; 50% closes it only for a "
                  f"household with no more than {dps.money(b50['room_dollars'])} a month "
                  f"of other debt")
        else:
            be = (f"as a back-end ratio, it closes at 45% with up to "
                  f"{dps.money(b45['room_dollars'])} a month of other debt and at 50% with up "
                  f"to {dps.money(b50['room_dollars'])}")
        add(f"- **{r['label']}:** the gap closes at a {pct(r['breakeven'], 1)} housing ratio; "
            f"{at50}; {be}.")
    add("- So the gap does not close cleanly at the ratios NHS cites. It closes only at "
        "the top of the range and only for a household with almost no other debt. The "
        "accurate statement is \"out of reach at 30%, and at the margin at 45% to 50% "
        "depending on other debts\", not \"unreachable\".")
    add("- Every statement about reachability is DTI-dependent and should name the ratio and say "
        "whether it is front-end or back-end.")
    add("- Reachable is not affordable (Amendment 3). Paying 45% to 50% of gross income on debt "
        "leaves a 4-person household at $133,250 little room for anything else, and the model "
        "does not price that risk.")
    add("- For context, HMDA buyers in Compton with income at or below the cap already carry "
        "total DTIs mostly in the 45% to 60% range (`HMDA-VALIDATION.md`, DTI bins), and the "
        "median implied front-end ratio is 0.41 to 0.43 at sourced inputs "
        "(`HMDA-VALIDATION-SOURCED.md`). Lori's 45% to 50% is consistent with what buyers carry.")
    add("- 50% is not a ceiling for every loan type. In 2024, 33 of the 93 Compton buyers at or "
        "below the cap reported a total DTI of 50% to 60%, and 37 of the 93 loans were FHA "
        "(`HMDA-VALIDATION.md`). FHA's automated-underwriting limits above 50% were not read "
        "for this file, so no ratio above 50% is run here.")
    add("- Down-payment assistance is not modeled here (out of scope). At `R` = $0 it does not "
        "enter required income; cash needs are assumed met, as in every report.")
    add("")
    add("## Verified vs estimated")
    add("")
    add("| Item | Status |")
    add("|---|---|")
    add("| Programs qualify at 45% to 50% | Practitioner statement (NHS, 2026-12-07); not a written program rule we have read |")
    add("| 45% / 50% are back-end ratios | Assumption; consistent with Fannie Mae B3-6-02 (verified 2026-12-08) |")
    add("| Fannie Mae max total DTI 45% manual (with conditions), 50% DU | Verified, Selling Guide B3-6-02 (04/02/2025) |")
    add("| Prices | Assessor base-year values for 2025-26 resets, not recorded sale prices |")
    add("| Rate, tax, insurance | Sourced (PMMS; Auditor-Controller TRA; CDI projected to 2026) |")
    add("| Mortgage insurance | Repo rate card, 700-719 band |")
    add("")
    return "\n".join(L)


def main():
    results = [run_city(c) for c in CITIES]
    report = build_report(results)
    out = ROOT / "DTI-SENSITIVITY.md"
    out.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nWritten to {out}")


if __name__ == "__main__":
    main()
