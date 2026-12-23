import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))
import downpayment_scenarios as dps       # noqa: E402
import price_percentile_check as check    # noqa: E402


def test_point_estimates_match_committed_headline():
    for city, expected in {"Compton": (1.58, 1.10), "Lynwood": (1.67, 1.16)}.items():
        name, tax, ins = check.CITIES[city]
        p25 = check.percentile(dps.clean_prices(dps.load_rows(check.DATA / name))[0], 25)
        assert tuple(round(check.multiple(p25, r, tax, ins), 2) for r in (0.30, 0.43)) == expected


def test_interval_is_reproducible_and_contains_the_estimate():
    values = list(range(1, 500))
    lo, hi = check.bootstrap_interval(values, draws=400)
    assert (lo, hi) == check.bootstrap_interval(values, draws=400)
    assert lo < check.percentile(values, 25) < hi


def test_interval_has_no_width_when_all_prices_match():
    assert check.bootstrap_interval([5.0] * 150, draws=50) == (5.0, 5.0)
