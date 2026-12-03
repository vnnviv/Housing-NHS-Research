"""HMDA check of the engine, rerun at the sourced tax and insurance values.

    python analysis/hmda_validation_sourced.py --city Compton --years 2024 2025 --cache hmda_cache

`HMDA-VALIDATION.md` backed out each buyer's implied front-end ratio with a 1.10% tax rate and
$150 a month insurance, the old placeholders. `SOURCED-INPUTS.md` found Compton's rate is
1.602187% (FY 2026-27) and insurance about $88 to $112 a month. This script reruns the same
arithmetic, unchanged, at three settings so the old and new numbers sit side by side:

  A  repo placeholders        1.10%      $150   (reproduces HMDA-VALIDATION.md)
  B  Amendment 4 draft base   1.602187%  $112   (FY 2026-27 rate, 2026 projected premium)
  C  sourced low end          1.589108%  $88    (FY 2025-26 rate, 2023 observed premium)

The FY 2024-25 Compton rate was not read; the 2024 loans are run at the same three settings.
`hmda_validation.py` itself is not modified, so it still runs unchanged on the held-out city.
Writes HMDA-VALIDATION-SOURCED.md. Needs network access to ffiec.cfpb.gov and
tigerweb.geo.census.gov. EXPLORATORY for Compton.
"""
import argparse
import sys
from dataclasses import replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cap_sensitivity as cs     # noqa: E402
import hmda_validation as hv     # noqa: E402

SETTINGS = [
    ("A", "Repo placeholders", 0.011, 150.0),
    ("B", "Amendment 4 draft base", 0.01602187, 112.0),
    ("C", "Sourced low end", 0.01589108, 88.0),
]


def front_end_ratios(rows, tax_rate, insurance):
    out = (hv.implied_front_end(r, tax_rate=tax_rate, insurance=insurance) for r in rows)
    return [x for x in out if x is not None]


def engine_ratios(rows, tax_rate, insurance):
    """Same engine check as hmda_validation.section, at the given tax and insurance."""
    base = cs.Params(tax_rate=tax_rate, insurance_monthly=insurance)
    ratios = []
    for r in rows:
        i, v, rate, l = (hv.num(r[k]) for k in
                         ("income", "property_value", "interest_rate", "loan_to_value_ratio"))
        if i and v and rate and l:
            p = replace(base, rate=rate / 100, down=max(0.0, 1 - l / 100))
            ratios.append(cs.required_income(v, p, 0.0) / (i * 1000))
    return ratios


def summarize(rows, tax_rate, insurance):
    fe = front_end_ratios(rows, tax_rate, insurance)
    eng = engine_ratios(rows, tax_rate, insurance)
    if min(len(fe), len(eng)) < 100:
        return None
    return {
        "n": len(fe),
        "fe": (hv.pct(fe, 25), hv.pct(fe, 50), hv.pct(fe, 75)),
        "above_30": sum(1 for x in fe if x > 0.30) / len(fe),
        "above_43": sum(1 for x in fe if x > 0.43) / len(fe),
        "engine": hv.pct(eng, 50),
        "fe_over_30": hv.pct(fe, 50) / 0.30,
    }


def section(year, rows, label):
    out = [f"## {year}", "",
           f"{len(rows)} owner-occupied, first-lien, single-family purchase originations in "
           f"{label} tracts.", ""]
    stats = [(k, name, tax, ins, summarize(rows, tax, ins)) for k, name, tax, ins in SETTINGS]
    if any(s is None for *_, s in stats):
        return out + ["Fewer than 100 usable loans; percentiles suppressed.", ""]
    out.append("| Setting | Tax | Insurance | Implied front-end p25 / median / p75 | "
               "Share above 30% | Share above 43% | Engine check median | Median / 0.30 |")
    out.append("|---|---|---|---|---|---|---|---|")
    for k, name, tax, ins, s in stats:
        p25, p50, p75 = s["fe"]
        out.append(f"| {k}. {name} | {tax:.4%} | ${ins:,.0f} | {p25:.2f} / {p50:.2f} / {p75:.2f} | "
                   f"{s['above_30']:.0%} | {s['above_43']:.0%} | {s['engine']:.2f} | "
                   f"{s['fe_over_30']:.2f} |")
    out.append("")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--city", default="Compton")
    ap.add_argument("--years", type=int, nargs="+", default=[2024, 2025])
    ap.add_argument("--cache", default="hmda_cache")
    ap.add_argument("--out", default="HMDA-VALIDATION-SOURCED.md")
    args = ap.parse_args()
    inside, edge = hv.city_tracts(args.city)
    lines = [f"# HMDA check at sourced tax and insurance: {args.city} (EXPLORATORY)", "",
             "Same loans, filters and arithmetic as `HMDA-VALIDATION.md`; only the tax rate and "
             "insurance change. Setting A reproduces that file. Implied front-end ratio: each "
             "buyer's own loan terms, the engine's conventional mortgage-insurance card. Engine "
             "check: required income at a 30% ratio divided by actual income; it should track the "
             "last column if the engine's arithmetic reproduces real loans. Shares at or below "
             "each income cap do not depend on tax or insurance and are not repeated.", "",
             f"Tracts: {len(inside)} with their internal point inside {args.city}; {len(edge)} "
             "edge tracts excluded.", ""]
    for y in args.years:
        lines += section(y, hv.buyers(hv.fetch(y, args.cache), inside), args.city)
    Path(args.out).write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote", args.out)


if __name__ == "__main__":
    main()
