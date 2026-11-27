r"""
Literature alignment: put the Compton cap results in the terms of the closest prior work.

Separate from cap_sensitivity.py and assistance_sizing.py, and changes neither. It reuses
their financing math and adds four things the 2026-11-27 prior-work review asked for
(docs/prior-work-review.md):

  1. A Perkins-comparable scenario. Perkins, Rieger, Spader and Herbert (Cityscape 2020;
     JCHS working paper 2019) size assistance as down-payment shortfall plus the gap between
     the mortgage a home needs and the mortgage 31% of income supports, under FHA terms.
     Their assumptions are reproduced here so a reader can compare like with like.
  2. Why "most of the gap is income" is arithmetic. The income share of total assistance is
     tabulated against price-to-income, showing it is near-mechanical in a high-cost market.
  3. A replacement headline per cell: does the eligibility window exist (required income at
     or below the cap), required income as a multiple of the cap, a cap-based version of
     HUD's Homebuyer Affordability Index, and the gap in dollars, binned into Perkins'
     assistance bands and the program types those bands correspond to.
  4. A test of a stated claim: CalHFA's Dream For All LA County limit (about $168,000) with a
     Dream For All-sized contribution, against Compton prices.

EXPLORATORY, like every Compton result (ANALYSIS-PLAN.md). Placeholders in the base engine
(savings, closing costs, tax, insurance) carry through unchanged.

Stdlib only. Python 3.9+.

Usage (Windows CMD, from the repo root):
    python analysis\literature_alignment.py
    python analysis\literature_alignment.py --rate 0.0740 --rate-date 2026-10-08
"""

import argparse
from dataclasses import dataclass, replace
from pathlib import Path

import cap_sensitivity as cs
import downpayment_scenarios as dps


# ---------------------------------------------------------------------------
# 1. Perkins-comparable scenario

@dataclass(frozen=True)
class PerkinsParams:
    """Assumptions in Perkins et al. (JCHS 2019 working paper, pp. 17-18).

    Their property tax is a state-specific Tax Foundation (2015) effective rate. That value
    was not looked up for this run; the repo's 1.1% is used instead and labelled as a
    deviation in the report.
    """
    rate: float = 0.045            # 30-yr FRM average, Dec 2013 (Freddie Mac)
    term_months: int = 360
    down: float = 0.035            # FHA minimum
    closing_rate: float = 0.03     # financed into the loan
    front_end: float = 0.31        # FHA front-end ratio, no compensating factors
    tax_rate: float = dps.PROPERTY_TAX_RATE   # DEVIATION: Perkins used a state rate
    insurance_rate: float = 0.0035  # of property value, annual
    mi_rate: float = 0.0085         # of property value, annual (as Perkins state it)


def perkins_principal(price, q):
    """Loan the criterion home needs: price less down payment plus financed closing costs."""
    return price * (1.0 - q.down + q.closing_rate)


def perkins_supported_loan(price, income, q):
    """Loan that 31% of income carries after taxes, insurance and MI. (loan, feasible)."""
    budget = income * q.front_end / 12.0
    fixed = price * (q.tax_rate + q.insurance_rate + q.mi_rate) / 12.0
    if fixed > budget:
        return 0.0, False
    return (budget - fixed) / cs.payment_factor(q.rate, q.term_months), True


def perkins_assistance(price, income, assets, q):
    """Assistance as Perkins et al. size it: down shortfall + principal shortfall.

    Their sum is computed in two discrete parts (p. 27): (1) the down payment less assets
    left after paying down non-housing debt; (2) the mortgage the home needs less the
    mortgage 31% of income supports. Non-housing debt is not modeled here (no debt data),
    so assets are taken as already net of it.
    """
    cash = max(0.0, price * q.down - assets)
    loan, feasible = perkins_supported_loan(price, income, q)
    income_part = max(0.0, perkins_principal(price, q) - loan)
    return {"cash": cash, "income": income_part, "total": cash + income_part,
            "feasible": feasible}


# ---------------------------------------------------------------------------
# 2. Income share of the gap

def income_share(parts):
    """Income part as a share of total assistance; None when no assistance is needed."""
    return parts["income"] / parts["total"] if parts["total"] > 0 else None


# ---------------------------------------------------------------------------
# 3. Replacement headline

# Perkins et al. Table 5 bands (upper bounds in dollars). The first three are 3.5% down on
# $100k, $200k and $300k homes.
PERKINS_BANDS = [3_500, 7_000, 10_500, 25_000, 50_000, 75_000, 100_000, 150_000,
                 200_000, 250_000]

HOME_MEDIAN_ASSISTANCE = 19_000   # Perkins et al. p. 12, HOME activity reports since 2013

# Program-type classes, in the terms Perkins et al. use (pp. 12-13, 28, 40-41).
PROGRAM_CLASSES = [
    (0, "none needed"),
    (HOME_MEDIAN_ASSISTANCE, "within typical DPA (at or below HOME median $19,000)"),
    (25_000, "above typical DPA, below shared-equity range"),
    (100_000, "shared-equity range ($25,000-$100,000)"),
    (float("inf"), "beyond typical shared equity (over $100,000)"),
]


def perkins_band(total):
    """Label a dollar amount with its Perkins Table 5 band."""
    if total <= 0:
        return "none needed"
    lo = 0
    for hi in PERKINS_BANDS:
        if total <= hi:
            return f"${lo:,}-${hi:,}" if lo else f"under ${hi:,}"
        lo = hi
    return f"over ${PERKINS_BANDS[-1]:,}"


def program_class(total):
    for hi, label in PROGRAM_CLASSES:
        if total <= hi:
            return label
    return PROGRAM_CLASSES[-1][1]


def affordability_index(income, price, p):
    """Cap-based Homebuyer Affordability Index: income over the income the home requires.

    HUD's index divides area median income by the income needed for the median-priced home
    at 30% of income; above 1 is affordable. Here the numerator is a program cap, so the
    index answers "can the best-off eligible household afford this home".
    """
    return income / cs.required_income(price, p, 0.0)


def window_exists(income, price, p, reduction=0.0):
    """Eligibility window: a household at or below the cap that can also carry the loan."""
    return cs.required_income(price, p, reduction) <= income + 1e-9


def cell(price, cap, p):
    """Everything the replacement headline reports for one home, cap and ratio."""
    y = cs.required_income(price, p, 0.0)
    gap = cs.assistance_needed(price, cap, p)
    return {"required": y, "multiple": y / cap, "index": cap / y,
            "window": y <= cap + 1e-9, "gap": gap, "band": perkins_band(gap["total"]),
            "class": program_class(gap["total"]), "share": income_share(gap)}


def class_distribution(prices, cap, p):
    """Share of parcels whose gap at the cap income falls in each program class."""
    counts = {label: 0 for _, label in PROGRAM_CLASSES}
    for x in prices:
        counts[program_class(cs.assistance_needed(x, cap, p)["total"])] += 1
    return {k: v / len(prices) for k, v in counts.items()}


# ---------------------------------------------------------------------------
# 4. Dream For All test

DFA_LIMIT_LA = 168_000   # CalHFA press release 2026-01-16 ("about $168,000 in Los Angeles County")
DFA_SHARE, DFA_MAX = 0.20, 150_000   # as carried in downpayment_scenarios.DPA_PROGRAMS


def dfa_contribution(price):
    return min(price * DFA_SHARE, DFA_MAX)


def dfa_required_income(price, p):
    """Required income when a Dream For All-sized contribution is applied.

    Modeling choice (not CalHFA's rule): the contribution first covers the cash need beyond
    savings, and the remainder reduces the first mortgage dollar for dollar.
    """
    remainder = max(0.0, dfa_contribution(price) - cs.cash_gap(price, p))
    return cs.required_income(price, p, remainder)


# ---------------------------------------------------------------------------
# Report

def money(x):
    return dps.money(x)


def pct(x):
    return "n/a" if x is None else f"{x * 100:.0f}%"


HEADLINE_CAPS = [c for c in cs.CAPS if not c[0].startswith("MFI")]
RATIOS = (0.30, 0.43)


def build_report(bench, prices, rate, rate_date):
    p = cs.Params(rate=rate)
    pts = [("25th", bench["p25"]), ("Median", bench["p50"])]
    L = []
    add = L.append

    add("# Literature alignment: Compton (EXPLORATORY)")
    add("")
    add(f"Generated by `literature_alignment.py`. Engine base: rate {rate * 100:.2f}% (Freddie "
        f"Mac PMMS, {rate_date}), 3% down conventional, 700-719 credit band, "
        f"{money(p.savings)} savings (**placeholder**). Price proxy: {bench['n']} Compton "
        "single-family parcels, Assessor base-year values for 2025-26 resets, **not recorded "
        "sale prices**. Why this file exists and what it replaces: "
        "`docs/prior-work-review.md`. Nothing in the existing reports is changed.")
    add("")

    # --- A. replacement headline ------------------------------------------
    add("## A. Replacement headline: does the eligibility window exist?")
    add("")
    add("Replaces \"91-94% of the gap is income\" as the headline. For each home, cap and "
        "front-end ratio: whether a household at the cap can carry the loan (**window**), "
        "required income as a multiple of the cap, a cap-based Homebuyer Affordability Index "
        "(HUD's construction with the cap in place of median income; below 1.00 is "
        "unaffordable), and the assistance a cap-level household needs, in Perkins et al.'s "
        "bands.")
    add("")
    add("| Home | Ratio | Cap | Required income | Multiple | Index | Window | Gap at cap | "
        "Perkins band | Program type |")
    add("|---|---|---|---|---|---|---|---|---|---|")
    for label, price in pts:
        for dti in RATIOS:
            q = replace(p, housing_dti=dti)
            for name, cap, _ in HEADLINE_CAPS:
                c = cell(price, cap, q)
                add(f"| {label} ({money(price)}) | {dti * 100:.0f}% | {name} ({money(cap)}) | "
                    f"{money(c['required'])} | {c['multiple']:.2f}x | {c['index']:.2f} | "
                    f"{'yes' if c['window'] else '**no**'} | {money(c['gap']['total'])} | "
                    f"{c['band']} | {c['class']} |")
    add("")
    add("The CalHFA row uses a flat county limit, not a household-size schedule, so it is not "
        "comparable with the HUD rows. At 43% a 'yes' is reachability, not affordability: the "
        "household carries a severe housing cost burden (ANALYSIS-PLAN.md, Amendment 3).")
    add("")

    # --- B. program classes across the market --------------------------------
    add("## B. Where the gap falls across all retained sales")
    add("")
    add(f"Share of the {len(prices)} retained parcels by the assistance a household at the cap "
        "would need, grouped by the program type that size of gap corresponds to in Perkins "
        "et al. Typical down-payment assistance: HOME-funded median about $19,000 per buyer. "
        "Shared-equity programs: typically $25,000-$100,000.")
    add("")
    labels = [lab for _, lab in PROGRAM_CLASSES]
    add("| Cap | Ratio | " + " | ".join(labels) + " |")
    add("|---|---|" + "---|" * len(labels))
    for name, cap, _ in HEADLINE_CAPS:
        for dti in RATIOS:
            dist = class_distribution(prices, cap, replace(p, housing_dti=dti))
            add(f"| {name} ({money(cap)}) | {dti * 100:.0f}% | "
                + " | ".join(pct(dist[lab]) for lab in labels) + " |")
    add("")
    add("Read with the program-coverage table in `NHS-ASSISTANCE-SIZING.md` section 3: the "
        "best program usable in Compton (GSFA Platinum, 5.5% of price) sits inside the "
        "typical-DPA class.")
    add("")

    # --- C. Perkins-comparable ---------------------------------------------
    k = PerkinsParams()
    k_now = replace(k, rate=rate)
    add("## C. Perkins-comparable scenario")
    add("")
    add("Perkins et al.'s assumptions: FHA 3.5% down, 3% closing costs financed (loan = 99.5% "
        "of value), 31% front-end, 4.50% rate (December 2013), insurance 0.35% and mortgage "
        "insurance 0.85% of property value per year. **Deviations:** property tax uses the "
        "repo's 1.1% (Perkins used a state-specific 2015 Tax Foundation rate, not looked up); "
        "no non-housing debt or 43% back-end test, because there is no debt data here; "
        f"assets set to the same {money(p.savings)} placeholder. Same household at the HUD low "
        "cap ($133,250), same homes, three engines.")
    add("")
    add("| Home | Engine | Total assistance | Cash part | Income part | Income share |")
    add("|---|---|---|---|---|---|")
    cap = 133_250
    for label, price in pts:
        rows = [("Perkins assumptions, 4.50%", perkins_assistance(price, cap, p.savings, k)),
                (f"Perkins assumptions, {rate * 100:.2f}%",
                 perkins_assistance(price, cap, p.savings, k_now)),
                (f"This repo, 30%, {rate * 100:.2f}%", cs.assistance_needed(price, cap, p))]
        for eng, r in rows:
            add(f"| {label} ({money(price)}) | {eng} | {money(r['total'])} | "
                f"{money(r['cash'])} | {money(r['income'])} | {pct(income_share(r))} |")
    add("")
    add("The two methods share one structure: cash shortfall plus principal shortfall. The "
        "repo's engine is Perkins' decomposition with different terms, not a new one.")
    add("")

    # --- D. why the share is mechanical ---------------------------------------
    add("## D. Why \"most of the gap is income\" is arithmetic")
    add("")
    add(f"Income share of total assistance for a household at $133,250, repo engine, 30% "
        f"front-end, {money(p.savings)} savings, as the price rises. The cash part grows "
        "with 5.5% of price (down plus closing), the income part with the whole loan the "
        "budget cannot carry.")
    add("")
    add("| Price | Price / income | Cash part | Income part | Income share |")
    add("|---|---|---|---|---|")
    for mult in (2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 6.0):
        price = cap * mult
        r = cs.assistance_needed(price, cap, p)
        add(f"| {money(price)} | {mult:.1f} | {money(r['cash'])} | {money(r['income'])} | "
            f"{pct(income_share(r))} |")
    add("")
    add("The share depends only on price relative to income and the financing terms. Under "
        "these terms it passes 80% from a price-to-income of about 3.5; the 10th-percentile "
        f"Compton home ({money(bench['p10'])}) is {bench['p10'] / cap:.1f}x the $133,250 cap. "
        "That is consistent with Perkins et al.'s expensive-county "
        "results (price-to-income 5 or above: about a third of potential buyers need over "
        "$100,000). The share is a property of the decomposition plus the price level; do not "
        "lead with it.")
    add("")

    # --- E. Dream For All ---------------------------------------------------
    add("## E. Test of a stated claim: Dream For All at the LA County limit")
    add("")
    add(f"CalHFA says it reviewed estimated affordability at the reduced Dream For All limits "
        f"(FY2024-25 report). LA County limit about {money(DFA_LIMIT_LA)} (CalHFA press release, "
        f"2026-01-16). Contribution sized as in `downpayment_scenarios.py` (20% of price, max "
        f"{money(DFA_MAX)}); **modeling choice**: it covers the cash gap first and reduces the "
        "first mortgage with the rest. Program status (application window) is as carried in "
        "the repo and was not re-verified.")
    add("")
    add("| Home | Ratio | Contribution | Required income with it | Multiple of DFA limit | Window |")
    add("|---|---|---|---|---|---|")
    for label, price in pts:
        for dti in RATIOS:
            q = replace(p, housing_dti=dti)
            y = dfa_required_income(price, q)
            add(f"| {label} ({money(price)}) | {dti * 100:.0f}% | {money(dfa_contribution(price))} | "
                f"{money(y)} | {y / DFA_LIMIT_LA:.2f}x | "
                f"{'yes' if y <= DFA_LIMIT_LA else '**no**'} |")
    add("")
    add("This is one city at its lower price points, against a statewide, median-based "
        "review. A 'yes' here does not contradict CalHFA, and a 'no' does not refute it; it "
        "says where the statewide statement does and does not hold for Compton.")
    add("")

    add("## F. What this does not change")
    add("")
    add("- Every placeholder in the base engine (savings, closing costs, tax, insurance).")
    add("- The held-out city is still not run; see `docs/prior-work-review.md` for why.")
    add("- Exploratory status: Compton data was seen before the analysis plan.")
    add("")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rate", type=float, default=0.0740)
    ap.add_argument("--rate-date", default="2026-10-08")
    ap.add_argument("--out", default="LITERATURE-ALIGNMENT.md")
    args = ap.parse_args()

    rows = dps.load_rows()
    bench = dps.price_benchmark(rows)
    prices = dps.clean_prices(rows)[0]
    report = build_report(bench, prices, args.rate, args.rate_date)
    out_path = Path(__file__).resolve().parent.parent / args.out
    out_path.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nWritten to {out_path}")


if __name__ == "__main__":
    main()
