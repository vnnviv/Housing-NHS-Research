r"""
Sourced inputs: replace the analysis plan's placeholder ranges with observed values (Compton).

ANALYSIS-PLAN.md section 5 lists four placeholders that must be anchored to a named source
before the confirmatory run: property tax rate, homeowners insurance, closing costs, savings.
This script sources the first three from public data and shows how the Compton headline
moves. Savings cannot be sourced from public data (NHS question). Nothing in the existing
engine is changed: the new values are applied here through cap_sensitivity.Params only, and
adopting them is a plan amendment (docs/plan-amendment-4-DRAFT.md), not an edit.

Sources:
  Tax        LA County Auditor-Controller tax rates by Tax Rate Area (TRA), FY 2025-26 and
             2026-27, read 2026-12-03; TRA parcel counts from the 2026 Assessor roll on
             ArcGIS Online (the TRA lookup itself blocks scripted access, so its values are
             recorded here with the date read).
  Insurance  California Department of Insurance, SB 824 residential property data
             (2018-2023), earned premium / earned exposure, homeowners (HO) policies,
             "All Companies", by ZIP.
  Closing    Public HMDA 2024-25, total_loan_costs (Closing Disclosure section D) on
             owner-occupied first-lien single-family purchase loans in Compton tracts.
             Prepaid items and escrow (sections F and G) are not in HMDA; they are
             estimated from the sourced tax and insurance values.

EXPLORATORY for Compton, like every Compton result.

Stdlib only. Python 3.9+.

Usage (Windows CMD, from the repo root):
    python analysis\sourced_inputs.py --cache analysis\data\sourced_cache
"""

import argparse
import csv
import statistics
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

import cap_sensitivity as cs
import downpayment_scenarios as dps

# ---------------------------------------------------------------------------
# Property tax (recorded from the Auditor-Controller TRA lookup, read 2026-12-03)

TRA_RATES = {
    # TRA: {fiscal year: (total %, components)}. Same rate in every TRA checked.
    "2026-27": (1.602187, {"General levy": 1.0, "City of Compton": 0.439147,
                           "Unified schools": 0.124561, "Community college": 0.029979,
                           "Metro Water District": 0.0085}),
    "2025-26": (1.589108, {"General levy": 1.0, "City of Compton": 0.439147,
                           "Unified schools": 0.107951, "Community college": 0.035010,
                           "Metro Water District": 0.007}),
}
TRAS_CHECKED = {"02800": 12160, "02858": 2033, "11252": 914, "02805": 363, "03769": 357}
COMPTON_RESIDENTIAL_PARCELS = 17826      # 2026 roll, TaxRateArea_CITY contains COMPTON

# ---------------------------------------------------------------------------
# Insurance (CDI SB 824 data)

CDI_URL = ("https://www.insurance.ca.gov/01-consumers/200-wrr/upload/"
           "Residential-Property-Coverage-Amounts-Wildfire-Risk-and-Losses.xlsx")
COMPTON_ZIPS = ("90220", "90221", "90222")
_NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def cdi_premiums(path):
    """Earned premium and exposure by (year, policy type, ZIP, county), All Companies only.

    The workbook is a pivot table; the ZIP-level rows live in its pivot cache.
    """
    with zipfile.ZipFile(path) as z:
        defn = ET.fromstring(z.read("xl/pivotCache/pivotCacheDefinition1.xml"))
        fields = []
        for cf in defn.find(_NS + "cacheFields"):
            si = cf.find(_NS + "sharedItems")
            items = [x.get("v") for x in si] if si is not None and len(si) else None
            fields.append((cf.get("name"), items))
        names = [f[0] for f in fields]
        idx = {n: names.index(n) for n in
               ("Source", "Calendar Year", "Policy Type", "ZIP Code", "County",
                "Earned Prem", "Earned Exp")}
        acc = defaultdict(lambda: [0.0, 0.0])
        with z.open("xl/pivotCache/pivotCacheRecords1.xml") as fh:
            for _, el in ET.iterparse(fh):
                if el.tag != _NS + "r":
                    continue

                def val(name):
                    i = idx[name]
                    child, items = el[i], fields[i][1]
                    if child.tag == _NS + "x" and items is not None:
                        return items[int(child.get("v"))]
                    return child.get("v")

                if val("Source") == "All Companies":
                    key = ("20" + str(val("Calendar Year")), val("Policy Type"),
                           str(val("ZIP Code"))[:5], str(val("County")).upper())
                    try:
                        acc[key][0] += float(val("Earned Prem") or 0)
                        acc[key][1] += float(val("Earned Exp") or 0)
                    except ValueError:
                        pass
                el.clear()
    return dict(acc)


def average_premium(acc, year, test):
    prem = expo = 0.0
    for (y, ptype, zipc, county), (p, x) in acc.items():
        if y == year and ptype == "HO" and test(zipc, county):
            prem += p
            expo += x
    return (prem / expo if expo else None), expo


def cagr(first, last, years):
    return (last / first) ** (1.0 / years) - 1.0


def project(value, growth, years):
    return value * (1.0 + growth) ** years


# ---------------------------------------------------------------------------
# Closing costs (HMDA section D) and prepaids (estimated)

def hmda_loan_costs(rows):
    """Section D loan costs as a share of property value, by loan type."""
    out = defaultdict(list)
    for r in rows:
        try:
            cost, value = float(r["total_loan_costs"]), float(r["property_value"])
        except (KeyError, ValueError):
            continue
        if value > 0:
            kind = {"1": "Conventional", "2": "FHA"}.get(r["loan_type"], "Other")
            out[kind].append(cost / value)
    return out


def quartiles(xs):
    q = statistics.quantiles(sorted(xs), n=4)
    return q[0], q[1], q[2]


def prepaids(price, loan, tax_rate, insurance_annual, rate,
             cushion_months=2, interest_days=15):
    """Escrow and prepaid items at closing, as a share of price.

    Escrow cushion of up to one-sixth of annual disbursements (two months) is the RESPA
    limit (12 CFR 1024.17). Interest days is an assumption (mid-month closing). The first
    year's insurance premium is paid at closing.
    """
    tax_cushion = price * tax_rate * cushion_months / 12.0
    ins_cushion = insurance_annual * cushion_months / 12.0
    interest = loan * rate / 365.0 * interest_days
    return (tax_cushion + ins_cushion + insurance_annual + interest) / price


# ---------------------------------------------------------------------------
# Impact on the headline

def headline(price, p, cap=133_250):
    y = cs.required_income(price, p, 0.0)
    return y, y / cap


def build_report(tax_year, cdi, loan_costs, bench, rate):
    L = []
    add = L.append
    p0 = cs.Params(rate=rate)
    tax_total, comps = TRA_RATES[tax_year]
    tax = tax_total / 100.0

    add("# Sourced inputs: Compton (EXPLORATORY)")
    add("")
    add("Generated by `sourced_inputs.py`. Replaces three of the four placeholder ranges in "
        "`ANALYSIS-PLAN.md` section 5 with observed values and shows the effect. The engine "
        "and the plan are unchanged; adopting these values is Amendment 4, drafted in "
        "`docs/plan-amendment-4-DRAFT.md` for review. Savings remains a placeholder.")
    add("")

    # --- tax
    covered = sum(TRAS_CHECKED.values())
    add("## 1. Property tax: 1.60%, not 1.10%")
    add("")
    add(f"LA County Auditor-Controller, rates by Tax Rate Area, read 2026-12-03. The "
        f"{len(TRAS_CHECKED)} TRAs checked hold {covered:,} of Compton's "
        f"{COMPTON_RESIDENTIAL_PARCELS:,} residential parcels on the 2026 roll "
        f"({covered / COMPTON_RESIDENTIAL_PARCELS:.0%}); every one has the same rate.")
    add("")
    add("| Component | 2025-26 | 2026-27 |")
    add("|---|---|---|")
    for k in comps:
        add(f"| {k} | {TRA_RATES['2025-26'][1][k]:.6f}% | {TRA_RATES['2026-27'][1][k]:.6f}% |")
    add(f"| **Total** | **{TRA_RATES['2025-26'][0]:.6f}%** | **{TRA_RATES['2026-27'][0]:.6f}%** |")
    add("")
    add("The repo base (1.10%) and the plan's range (1.00% to 1.25%) both miss it. The "
        "difference is Compton's city levy of 0.439147%, listed as 'CITY-COMPTON TD #1' under "
        "Voted Indebtedness, Cities (pp. 94-99) in the county's 2025-26 Taxpayers' Guide; "
        "for comparison, Bell's is 0.187554% and Beverly Hills' 0.043230%. Fixed per-parcel "
        "charges on the bill (lighting, sewer, stormwater "
        "and similar direct assessments) are not ad valorem and are **not included**; they "
        "would raise the cost further.")
    add("")

    # --- insurance
    add("## 2. Homeowners insurance")
    add("")
    add("California Department of Insurance, SB 824 data, homeowners (HO) policies, all "
        "companies: earned premium divided by earned exposure (house-years).")
    add("")
    add("| Year | Compton (90220-90222) | LA County | California |")
    add("|---|---|---|---|")
    is_compton = lambda z, c: z in COMPTON_ZIPS
    is_la = lambda z, c: c.startswith("LOS ANGELES")
    years = sorted({k[0] for k in cdi})
    for y in years:
        a, b, c = (average_premium(cdi, y, f)[0] for f in (is_compton, is_la, lambda z, c: True))
        add(f"| {y} | {dps.money(a)} | {dps.money(b)} | {dps.money(c)} |")
    first, last = years[0], years[-1]
    span = int(last) - int(first)
    c0, c1 = average_premium(cdi, first, is_compton)[0], average_premium(cdi, last, is_compton)[0]
    l0, l1 = average_premium(cdi, first, is_la)[0], average_premium(cdi, last, is_la)[0]
    g_c, g_l = cagr(c0, c1, span), cagr(l0, l1, span)
    ahead = 2026 - int(last)
    ins_base = project(c1, g_c, ahead)
    ins_high = project(l1, g_l, ahead)
    add("")
    add(f"Compton premiums grew {g_c:.1%} a year from {first} to {last} (LA County "
        f"{g_l:.1%}). Projected to 2026 at those rates: Compton {dps.money(ins_base)} a year "
        f"({dps.money(ins_base / 12)} a month), LA County {dps.money(ins_high)} "
        f"({dps.money(ins_high / 12)} a month). **The projection is an extrapolation**, not "
        "an observation; 2024-26 rate filings are not in the data. These are averages over "
        "existing policies, whose coverage may be lower than a new buyer's.")
    add("")
    add(f"Anchored range: {dps.money(c1 / 12)} a month (Compton {last}, observed) to "
        f"{dps.money(ins_high / 12)} (LA County average, projected); base "
        f"{dps.money(ins_base / 12)} (Compton, projected). The repo base ($150) sits inside "
        "it, so the placeholder was conservative rather than wrong.")
    add("")

    # --- closing costs
    add("## 3. Closing costs")
    add("")
    add("Public HMDA 2024-25, `total_loan_costs` (Closing Disclosure section D: origination, "
        "services, title) as a share of property value, Compton purchase loans. FHA section D "
        "includes the 1.75% upfront MIP, which the engine models separately.")
    add("")
    add("| Loan type | n | p25 | Median | p75 |")
    add("|---|---|---|---|---|")
    for kind in ("Conventional", "FHA"):
        xs = loan_costs.get(kind, [])
        if len(xs) >= 20:
            q1, q2, q3 = quartiles(xs)
            add(f"| {kind} | {len(xs)} | {q1:.2%} | {q2:.2%} | {q3:.2%} |")
    conv = loan_costs.get("Conventional", [])
    q1, q2, q3 = quartiles(conv)
    price = bench["p25"]
    loan = price * (1 - p0.down)
    pre = prepaids(price, loan, tax, ins_base, rate)
    add("")
    add(f"Not in HMDA: escrow cushion and prepaid items (sections F and G). Estimated for the "
        f"25th-percentile home ({dps.money(price)}) from the sourced tax and insurance values: "
        f"two-month tax and insurance cushion (RESPA maximum), first-year premium, 15 days of "
        f"interest = **{pre:.2%} of price (estimate)**.")
    add("")
    add(f"All-in, conventional: {q1 + pre:.2%} (p25) / **{q2 + pre:.2%} (median)** / "
        f"{q3 + pre:.2%} (p75). The repo base of {dps.CLOSING_COST_RATE:.1%} is close to the "
        "median; the plan's 2.0% to 4.0% range is wider than the observed interquartile range. "
        "Seller credits and lender credits are not observed and would lower cash due.")
    add("")

    # --- impact
    add("## 4. Effect on the headline (25th-percentile home, HUD low cap $133,250, R = 0)")
    add("")
    add("Labels here are for this one cell at base assumptions, not the plan's grid labels "
        "(*every cell / mixed*).")
    add("")
    add("| Inputs | Ratio | Required income | Multiple of cap | This cell |")
    add("|---|---|---|---|---|")
    variants = [
        ("Repo base (tax 1.10%, insurance $150)", p0),
        (f"Sourced tax ({tax_total:.2f}%), insurance $150", replace(p0, tax_rate=tax)),
        (f"Sourced tax, insurance {dps.money(ins_base / 12)}",
         replace(p0, tax_rate=tax, insurance_monthly=ins_base / 12)),
        (f"Sourced tax, insurance {dps.money(ins_base / 12)}, closing {q2 + pre:.1%}",
         replace(p0, tax_rate=tax, insurance_monthly=ins_base / 12, closing_rate=q2 + pre)),
    ]
    for label, p in variants:
        for dti in (0.30, 0.43):
            y, m = headline(price, replace(p, housing_dti=dti))
            add(f"| {label} | {dti:.0%} | {dps.money(y)} | {m:.2f}x | "
                f"{'reachable' if m <= 1 else 'unreachable'} |")
    add("")
    add("Closing costs move cash need, not required income, so the last two rows differ "
        "only in the cash gap. The tax rate is the input that matters.")
    add("")
    add("## 5. Consequences")
    add("")
    add("- **The held-out city needs its own TRA lookup.** A city-specific levy like "
        "Compton's can move the result more than any other placeholder. Pull the TRA rates "
        "for the confirmatory city before running it.")
    add("- **`HMDA-VALIDATION.md` used a 1.1% tax rate** to back out implied front-end ratios "
        "for real Compton loans. At 1.60% those implied ratios rise. Rerun it under "
        "Amendment 4 before citing the validation.")
    add("- **Savings is still a placeholder.** Public data cannot source it; it is the NHS "
        "question.")
    add("")
    return "\n".join(L), {"tax": tax, "ins_base": ins_base, "ins_low": c1 / 12,
                          "ins_high": ins_high / 12, "closing_median": q2 + pre,
                          "closing_p25": q1 + pre, "closing_p75": q3 + pre}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default="analysis/data/sourced_cache")
    ap.add_argument("--rate", type=float, default=0.0740)
    ap.add_argument("--tax-year", default="2026-27", choices=sorted(TRA_RATES))
    ap.add_argument("--out", default="SOURCED-INPUTS.md")
    args = ap.parse_args()

    import hmda_validation as hv
    cache = Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)
    cdi_path = cache / "cdi_sb824.xlsx"
    if not cdi_path.exists():
        urllib.request.urlretrieve(CDI_URL, cdi_path)
    cdi = cdi_premiums(cdi_path)

    inside, _ = hv.city_tracts("Compton")
    rows = []
    for y in (2024, 2025):
        rows += hv.buyers(hv.fetch(y, cache), inside)
    loan_costs = hmda_loan_costs(rows)

    bench = dps.price_benchmark(dps.load_rows())
    report, _ = build_report(args.tax_year, cdi, loan_costs, bench, args.rate)
    out = Path(__file__).resolve().parent.parent / args.out
    out.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nWritten to {out}")


if __name__ == "__main__":
    main()
