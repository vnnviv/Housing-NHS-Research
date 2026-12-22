"""Offline tests for analysis/cook_tract_race.py (no network)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))
import cook_tract_race as c  # noqa: E402

HEAD = "GEO_ID|B03002_E001|B03002_E003|B03002_E004|B03002_E012\n"


def test_parse_keeps_cook_tracts_only():
    rows = c.parse([HEAD, "1400000US17031010100|200|100|50|40\n",
                    "1400000US17043010100|9|9|0|0\n",   # another county
                    "1500000US170310101001|9|9|0|0\n",  # block group
                    "0500000US17031|9|9|0|0\n"], 2023)  # whole county
    assert [r["geoid"] for r in rows] == ["17031010100"]
    assert (rows[0]["share_black_nh"], rows[0]["share_hispanic"]) == (0.25, 0.2)


def test_parse_leaves_share_blank_for_empty_tract():
    assert c.parse([HEAD, "1400000US17031990000|0|0|0|0\n"], 2023)[0]["share_black_nh"] == ""


def test_parse_fails_loudly_when_nothing_matches():
    with pytest.raises(ValueError):
        c.parse([HEAD, "1400000US06037010100|9|9|0|0\n"], 2023)
