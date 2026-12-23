"""Tract race and ethnicity for Cook County, IL, from the Census bulk ACS files.

Streams table B03002 (Hispanic origin by race, ACS 5-year) from www2.census.gov,
which needs no API key, and keeps Cook County tracts. Output joins to the Cook
County Assessor sales file on (vintage, geoid). No housing data is read here.

Run: python analysis/cook_tract_race.py   (streams about 80 MB per vintage)
"""
import csv
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE = "https://www2.census.gov/programs-surveys/acs/summary_file"
# The 2020 file sits in a different folder from later years.
FOLDER = {2020: "prototype/5YRData"}
VINTAGES = (2020, 2021, 2022, 2023)
PREFIX = "1400000US17031"  # tract summary level, Illinois, Cook County
COLUMNS = {"population": "B03002_E001", "white_nh": "B03002_E003",
           "black_nh": "B03002_E004", "hispanic": "B03002_E012"}
OUT = Path(__file__).resolve().parent / "data" / "cook_tract_race.csv"


def url(vintage):
    folder = FOLDER.get(vintage, "table-based-SF/data/5YRData")
    return f"{BASE}/{vintage}/{folder}/acsdt5y{vintage}-b03002.dat"


def parse(lines, vintage):
    """Cook County tract rows, with shares left blank where nobody lives."""
    lines = iter(lines)
    header = next(lines).strip().split("|")
    at = {name: header.index(col) for name, col in COLUMNS.items()}
    rows = []
    for line in lines:
        if not line.startswith(PREFIX):
            continue
        cells = line.strip().split("|")
        row = {"vintage": vintage, "geoid": cells[0].split("US")[1]}
        row.update({name: int(cells[i]) for name, i in at.items()})
        for name in ("white_nh", "black_nh", "hispanic"):
            row[f"share_{name}"] = round(row[name] / row["population"], 4) if row["population"] else ""
        rows.append(row)
    if not rows:
        raise ValueError(f"no Cook County tracts found for {vintage}")
    return rows


def fetch(vintage):
    with urllib.request.urlopen(url(vintage), timeout=60) as r:
        return parse((b.decode("utf-8") for b in r), vintage)


def main():
    with ThreadPoolExecutor(len(VINTAGES)) as pool:
        rows = [row for part in pool.map(fetch, VINTAGES) for row in part]
    with OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} tract rows written to {OUT}")


if __name__ == "__main__":
    main()
