"""How precise is the 25th-percentile home price behind the cap headline?

    python analysis/price_percentile_check.py

For Compton and Lynwood: a bootstrap interval for the 25th percentile, the income multiple at
its ends, the multiple at other percentiles, the result with the round-value filter off, and
the share of homes a household at the HUD low cap can carry. Sensitivity only. The held-out
test is used up and nothing here changes the preregistered comparison.
"""
import random
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cap_sensitivity as cs          # noqa: E402
import downpayment_scenarios as dps   # noqa: E402

DATA = Path(__file__).resolve().parent / "data"
CAP = cs.HEADLINE_CAP[1]
# Tax and insurance from Amendment 4, as in the committed reports.
CITIES = {"Compton": ("compton_sales_2025_2026.csv", 0.01602187, 111.50),
          "Lynwood": ("lynwood_2025_2026.csv", 0.013149, 91.82)}
RATIOS = (0.30, 0.43, 0.45, 0.50)


def percentile(values, p):
    return statistics.quantiles(values, n=100)[p - 1]


def bootstrap_interval(values, p=25, draws=5000, level=0.95, seed=0):
    rng = random.Random(seed)
    stats = sorted(percentile(rng.choices(values, k=len(values)), p) for _ in range(draws))
    tail = (1 - level) / 2
    return stats[int(tail * draws)], stats[int((1 - tail) * draws) - 1]


def multiple(price, ratio, tax, insurance):
    """Income the home requires, as a multiple of the HUD low cap."""
    p = cs.Params(rate=0.0740, tax_rate=tax, insurance_monthly=insurance, housing_dti=ratio)
    return cs.required_income(price, p) / CAP


def main():
    for city, (name, tax, ins) in CITIES.items():
        rows = dps.load_rows(DATA / name)
        kept = dps.clean_prices(rows)[0]
        unfiltered = [r[0] for r in rows if r[0] >= dps.MIN_PLAUSIBLE_SALE]
        lo, hi = bootstrap_interval(kept)
        print(f"\n{city}: {len(kept)} homes, 25th percentile ${percentile(kept, 25):,.0f} "
              f"(95% interval ${lo:,.0f} to ${hi:,.0f})")
        print("  ratio  multiple  interval        filter off  homes within reach at the cap")
        for r in RATIOS:
            m = [multiple(x, r, tax, ins) for x in (percentile(kept, 25), lo, hi, percentile(unfiltered, 25))]
            reach = sum(multiple(x, r, tax, ins) <= 1 for x in kept) / len(kept)
            print(f"  {r:.0%}    {m[0]:.2f}x     {m[1]:.2f} to {m[2]:.2f}    {m[3]:.2f}x       {reach:.1%}")
        for pct in (10, 20, 25, 30, 50):
            x = percentile(kept, pct)
            print(f"  percentile {pct}: ${x:,.0f}  " + "  ".join(f"{r:.0%} {multiple(x, r, tax, ins):.2f}x" for r in RATIOS))


if __name__ == "__main__":
    main()
