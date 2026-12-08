"""Tests for analysis/lynwood_closing_costs.py (committed rows; no network).

Run from the repo root:  python -m pytest tests
"""

import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))

import cap_sensitivity as cs            # noqa: E402
import lynwood_closing_costs as lcc     # noqa: E402


def test_committed_rows_and_buyer_filter():
    rows, lc = lcc.lynwood_loan_costs()
    assert len(rows) == 145
    assert len(lc["Conventional"]) == 70
    assert len(lc["FHA"]) == 68


def test_conventional_quartiles():
    _, lc = lcc.lynwood_loan_costs()
    (q1, q2, q3), pre, (a1, a2, a3) = lcc.all_in(lc)
    assert (q1, q2, q3) == pytest.approx((0.010896, 0.018703, 0.025823), abs=5e-6)
    assert pre == pytest.approx(0.007166, abs=5e-6)
    assert a2 == pytest.approx(0.025869, abs=5e-6)


def test_closing_costs_do_not_move_required_income():
    _, lc = lcc.lynwood_loan_costs()
    _, _, (a1, a2, a3) = lcc.all_in(lc)
    base = cs.Params(rate=lcc.RATE, tax_rate=lcc.TAX, insurance_monthly=lcc.INSURANCE_MONTHLY)
    for dti, multiple in ((0.30, 1.67), (0.43, 1.16)):
        for c in (0.025, a1, a2, a3):
            y = cs.required_income(lcc.PRICE_P25,
                                   replace(base, closing_rate=c, housing_dti=dti), 0.0)
            assert round(y / lcc.CAP, 2) == multiple
