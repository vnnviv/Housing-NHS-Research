"""Tests for analysis/literature_alignment.py.

Run from the repo root:  python -m pytest tests
"""

import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))

import cap_sensitivity as cs            # noqa: E402
import literature_alignment as la       # noqa: E402

PRICE = 600_000.0
P = cs.Params()
K = la.PerkinsParams()


# --- Perkins-comparable scenario ------------------------------------------

def test_perkins_principal_is_99_5_percent():
    # 3.5% down, 3% closing financed -> 99.5% of value (Perkins et al. p. 18)
    assert la.perkins_principal(PRICE, K) == pytest.approx(0.995 * PRICE)


def test_perkins_supported_loan_closed_form():
    income = 150_000.0
    budget = income * 0.31 / 12
    fixed = PRICE * (K.tax_rate + 0.0035 + 0.0085) / 12
    expected = (budget - fixed) / cs.payment_factor(0.045, 360)
    loan, ok = la.perkins_supported_loan(PRICE, income, K)
    assert ok and loan == pytest.approx(expected)


def test_perkins_is_additive_and_cash_zero_when_assets_cover_down():
    r = la.perkins_assistance(PRICE, 120_000, assets=PRICE * K.down, q=K)
    assert r["cash"] == 0
    assert r["total"] == pytest.approx(r["cash"] + r["income"])


def test_perkins_no_income_part_when_income_carries_the_loan():
    # income at which the supported loan equals the principal exactly
    fixed = PRICE * (K.tax_rate + K.insurance_rate + K.mi_rate) / 12
    pay = la.perkins_principal(PRICE, K) * cs.payment_factor(K.rate, K.term_months)
    income = (pay + fixed) * 12 / K.front_end
    r = la.perkins_assistance(PRICE, income + 1, assets=0, q=K)
    assert r["income"] == 0


def test_perkins_infeasible_when_fixed_costs_exceed_budget():
    loan, ok = la.perkins_supported_loan(PRICE, 10_000, K)
    assert not ok and loan == 0


# --- bands and program classes ---------------------------------------------

@pytest.mark.parametrize("amount,label", [
    (0, "none needed"), (3_500, "under $3,500"), (3_501, "$3,500-$7,000"),
    (25_000, "$10,500-$25,000"), (99_999, "$75,000-$100,000"),
    (250_001, "over $250,000")])
def test_perkins_band_edges(amount, label):
    assert la.perkins_band(amount) == label


@pytest.mark.parametrize("amount,label", [
    (0, "none needed"),
    (19_000, "within typical DPA (at or below HOME median $19,000)"),
    (19_001, "above typical DPA, below shared-equity range"),
    (100_000, "shared-equity range ($25,000-$100,000)"),
    (100_001, "beyond typical shared equity (over $100,000)")])
def test_program_class_edges(amount, label):
    assert la.program_class(amount) == label


# --- replacement headline ---------------------------------------------------

def test_index_is_reciprocal_of_multiple():
    c = la.cell(PRICE, 133_250, P)
    assert c["index"] == pytest.approx(1 / c["multiple"])
    assert la.affordability_index(133_250, PRICE, P) == pytest.approx(c["index"])


@pytest.mark.parametrize("cap", [83_300, 133_250, 214_000, 400_000])
def test_window_agrees_with_income_part(cap):
    # the window exists exactly when a cap-level household needs no principal reduction
    c = la.cell(PRICE, cap, P)
    assert c["window"] == (c["gap"]["income"] < 1.0)
    assert la.window_exists(cap, PRICE, P) == c["window"]


def test_window_agrees_with_reach_share():
    prices = [450_000, 550_000, 650_000, 750_000]
    cap = 160_000
    share = sum(la.window_exists(cap, x, P) for x in prices) / len(prices)
    assert share == pytest.approx(cs.reach_share(prices, cap, P))


def test_class_distribution_sums_to_one():
    prices = [400_000 + 25_000 * i for i in range(20)]
    dist = la.class_distribution(prices, 133_250, P)
    assert sum(dist.values()) == pytest.approx(1.0)


def test_income_share_rises_with_price():
    shares = [la.income_share(cs.assistance_needed(x, 133_250, P))
              for x in (450_000, 550_000, 650_000, 750_000)]
    assert all(a < b for a, b in zip(shares, shares[1:]))


def test_income_share_none_when_nothing_needed():
    assert la.income_share({"income": 0, "cash": 0, "total": 0}) is None


# --- Dream For All test -----------------------------------------------------

def test_dfa_contribution_capped():
    assert la.dfa_contribution(500_000) == 100_000
    assert la.dfa_contribution(900_000) == 150_000


def test_dfa_lowers_required_income():
    assert la.dfa_required_income(PRICE, P) < cs.required_income(PRICE, P, 0.0)


def test_dfa_remainder_after_cash_gap():
    # contribution net of the cash gap enters as principal reduction
    remainder = la.dfa_contribution(PRICE) - cs.cash_gap(PRICE, P)
    assert la.dfa_required_income(PRICE, P) == pytest.approx(
        cs.required_income(PRICE, P, remainder))


def test_report_builds_without_touching_engine_defaults():
    import downpayment_scenarios as dps
    before = (dps.RATE_ANNUAL, dps.HOUSING_DTI)
    rows = dps.load_rows()
    text = la.build_report(dps.price_benchmark(rows), dps.clean_prices(rows)[0], 0.074, "x")
    assert "## A. Replacement headline" in text and "EXPLORATORY" in text
    assert (dps.RATE_ANNUAL, dps.HOUSING_DTI) == before
