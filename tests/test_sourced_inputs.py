"""Tests for analysis/sourced_inputs.py (pure functions only; no network).

Run from the repo root:  python -m pytest tests
"""

import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))

import cap_sensitivity as cs            # noqa: E402
import sourced_inputs as si             # noqa: E402


def test_tra_components_sum_to_total():
    for year, (total, comps) in si.TRA_RATES.items():
        assert sum(comps.values()) == pytest.approx(total, abs=1e-6), year


def test_tras_checked_cover_most_parcels():
    assert sum(si.TRAS_CHECKED.values()) / si.COMPTON_RESIDENTIAL_PARCELS > 0.85


def test_cagr_and_projection_roundtrip():
    g = si.cagr(715.0, 1058.0, 5)
    assert si.project(715.0, g, 5) == pytest.approx(1058.0)
    assert 0.08 < g < 0.085


def test_average_premium_weights_by_exposure():
    acc = {("2023", "HO", "90220", "LOS ANGELES"): [1000.0, 1.0],
           ("2023", "HO", "90221", "LOS ANGELES"): [3000.0, 3.0],
           ("2023", "RT", "90220", "LOS ANGELES"): [99.0, 1.0]}   # renters excluded
    avg, expo = si.average_premium(acc, "2023", lambda z, c: True)
    assert avg == pytest.approx(1000.0) and expo == 4.0


def test_hmda_loan_costs_skips_bad_rows():
    rows = [{"total_loan_costs": "6000", "property_value": "600000", "loan_type": "1"},
            {"total_loan_costs": "Exempt", "property_value": "600000", "loan_type": "1"},
            {"total_loan_costs": "24000", "property_value": "600000", "loan_type": "2"}]
    out = si.hmda_loan_costs(rows)
    assert out["Conventional"] == [pytest.approx(0.01)]
    assert out["FHA"] == [pytest.approx(0.04)]


def test_prepaids_closed_form():
    # two months of tax and insurance, a year of insurance, 15 days of interest
    price, loan = 600_000.0, 582_000.0
    expected = (600_000 * 0.016 * 2 / 12 + 1200 * 2 / 12 + 1200
                + 582_000 * 0.074 / 365 * 15) / price
    assert si.prepaids(price, loan, 0.016, 1200.0, 0.074) == pytest.approx(expected)


def test_higher_tax_raises_required_income_by_closed_form():
    p = cs.Params()
    price = 580_700.0
    y0 = cs.required_income(price, p, 0.0)
    y1 = cs.required_income(price, replace(p, tax_rate=p.tax_rate + 0.005), 0.0)
    # 0.5% of price a year, carried at the 30% ratio
    assert y1 - y0 == pytest.approx(price * 0.005 / 0.30, rel=1e-9)


def test_closing_cost_does_not_move_required_income():
    p = cs.Params()
    a = cs.required_income(580_700.0, p, 0.0)
    b = cs.required_income(580_700.0, replace(p, closing_rate=0.04), 0.0)
    assert a == pytest.approx(b)
