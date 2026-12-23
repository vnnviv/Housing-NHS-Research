"""Did Cook County's 2020 pandemic cut carry into the assessed values Paper 2 uses?

Compares the final (Board of Review) assessed value of the same home in back-to-back
tax years, by region. No sale price, no race and no sale after 2022 is read.
Usage: python analysis/pandemic_cut_check.py training_data.parquet
"""
import sys

import numpy as np
import pandas as pd

path = sys.argv[1]
cols = ["meta_sale_date", "meta_triad_name", "meta_nbhd_code", "meta_class",
        "meta_1yr_pri_board_tot", "meta_2yr_pri_board_tot"]
d = pd.read_parquet(path, columns=cols)
d["sale_year"] = pd.to_datetime(d.meta_sale_date).dt.year
d = d[d.sale_year.between(2018, 2022)]
a, b = d.meta_1yr_pri_board_tot, d.meta_2yr_pri_board_tot
d = d[(a > 0) & (b > 0)].copy()
d["change"] = np.log(d.meta_1yr_pri_board_tot / d.meta_2yr_pri_board_tot)
d["tax_years"] = (d.sale_year - 2).astype(str) + " to " + (d.sale_year - 1).astype(str)
g = d.groupby(["meta_triad_name", "tax_years"]).change
out = pd.DataFrame({"homes": g.size(), "median_change": g.median().round(3),
                    "share_unchanged": g.apply(lambda s: (s.abs() < 0.002).mean()).round(2),
                    "p10": g.quantile(.1).round(3), "p90": g.quantile(.9).round(3)})
print(out.to_string())
x = d[d.sale_year == 2021].groupby(["meta_triad_name", "meta_nbhd_code"]).change.agg(["size", "median"])
x = x[x["size"] >= 30]["median"]
print("\nNeighborhood medians, tax year 2019 to 2020 (30+ homes):")
print(x.groupby("meta_triad_name").describe(percentiles=[.05, .5, .95]).round(3).to_string())
