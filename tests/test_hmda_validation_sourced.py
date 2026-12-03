"""Tests for analysis/hmda_validation_sourced.py (no network)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))
import hmda_validation as hv              # noqa: E402
import hmda_validation_sourced as hvs     # noqa: E402

TAX_B, INS_B = 0.01602187, 112.0


def row(income, loan, rate, value, term, ltv):
    return {"income": str(income), "loan_amount": str(loan), "interest_rate": str(rate),
            "property_value": str(value), "loan_term": str(term),
            "loan_to_value_ratio": str(ltv)}


ROWS = [row(130, 605000, 6.25, 625000, 360, 96.5), row(177, 495000, 6.99, 625000, 360, 80),
        row(123, 485000, 5.374, 605000, 180, 80), row(47, 105000, 6.2, 145000, 360, 71.48)]


def test_setting_a_is_the_original_placeholders():
    k, _, tax, ins = hvs.SETTINGS[0]
    assert k == "A" and tax == 0.011 and ins == 150.0
    assert hvs.front_end_ratios(ROWS, tax, ins) == [hv.implied_front_end(r) for r in ROWS]


def test_front_end_matches_independent_port():
    # Values from an independent re-implementation of the same arithmetic.
    expected = [0.4772941346227403, 0.2872132891329735, 0.49488410456498244, 0.24221872905470934]
    assert hvs.front_end_ratios(ROWS, TAX_B, INS_B) == pytest.approx(expected, rel=1e-12)


def test_engine_ratio_matches_independent_port():
    expected = [1.5869522725861616, 0.9648875856310051, 1.1803994625626681, 0.8003380358949729]
    assert hvs.engine_ratios(ROWS, TAX_B, INS_B) == pytest.approx(expected, rel=1e-12)


def test_higher_tax_raises_every_ratio():
    lo = hvs.front_end_ratios(ROWS, 0.011, INS_B)
    hi = hvs.front_end_ratios(ROWS, TAX_B, INS_B)
    assert all(h > l for h, l in zip(hi, lo))


def test_missing_fields_are_skipped():
    bad = row("NA", 500000, 6.5, 600000, 360, 83.3)
    assert hvs.front_end_ratios([bad], TAX_B, INS_B) == []
    assert hvs.engine_ratios([bad], TAX_B, INS_B) == []


def test_small_samples_are_suppressed():
    assert hvs.summarize(ROWS, TAX_B, INS_B) is None
    assert "suppressed" in "\n".join(hvs.section(2025, ROWS, "Test"))


def test_section_reports_all_settings():
    rows = ROWS * 30
    text = "\n".join(hvs.section(2025, rows, "Test"))
    for k, name, _, _ in hvs.SETTINGS:
        assert f"| {k}. {name} |" in text
