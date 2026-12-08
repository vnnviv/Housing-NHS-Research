"""Tests for analysis/dti_sensitivity.py. Run from the repo root: python -m pytest tests"""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))

import cap_sensitivity as cs            # noqa: E402
import dti_sensitivity as ds            # noqa: E402


@pytest.fixture(scope="module")
def results():
    return {c["label"]: ds.run_city(c) for c in ds.CITIES}


def test_reproduces_preregistered_rows(results):
    """30% and 43% must match HELD-OUT-RESULT.md exactly."""
    want = {"Compton": {0.30: (210_062, "unreachable in every cell"),
                        0.43: (146_555, "mixed (50 of 360 cells)")},
            "Lynwood": {0.30: (222_420, "unreachable in every cell"),
                        0.43: (155_176, "mixed (16 of 360 cells)")}}
    for city, rows in want.items():
        got = {r["dti"]: r for r in results[city]["rows"]}
        for dti, (income, label) in rows.items():
            assert round(got[dti]["required"]) == income
            assert got[dti]["label"] == label


def test_breakeven_is_consistent(results):
    """At the break-even ratio, required income equals the cap."""
    for r in results.values():
        assert r["breakeven"] * r["cap"] / 12.0 == pytest.approx(r["piti"])
        for row in r["rows"]:
            assert (row["required"] <= r["cap"]) == (row["dti"] >= r["breakeven"])


def test_back_end_room(results):
    for r in results.values():
        for b in r["back_end"]:
            assert b["room"] == pytest.approx(b["dti"] - r["breakeven"])


def test_globals_restored():
    ds.run_city(ds.CITIES[0])
    assert cs.UNCERTAINTY_AXES == ds._AXES0
    assert cs.GRID == ds._GRID0
