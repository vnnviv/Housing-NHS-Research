"""Paper 2: does the choice of benchmark change an AVM fairness audit?

The headline is each model's verdict under each benchmark. The gap between sale price
and assessed value is the published "assessment gap" (Avenancio-Leon and Howard, 2022),
so it is reported as a replication.

Implements docs/paper2-analysis-plan-DRAFT.md on Cook County Assessor sales.

BLINDING. By default tract demographics are shuffled across tracts, so every group
result printed is a placebo. Real labels need --real-labels, which refuses to run
until the final plan exists at docs/paper2-analysis-plan.md with a line starting
"**Status: COMMITTED". The confirmation period also needs --out and will not
overwrite an earlier result.

Get the data (about 200 MB; keep it out of the repository):
  curl -o train2025.parquet https://ccao-data-public-us-east-1.s3.amazonaws.com/\
models/inputs/res/2025/training_data.parquet

Run:
  python analysis/avm_audit.py train2025.parquet                 # blinded
  python analysis/avm_audit.py train2025.parquet --placebo 500   # error-rate check
  python analysis/avm_audit.py train2025.parquet --placebo 500 --rotate   # same, keeping neighbors together
  python analysis/avm_audit.py train2025.parquet --refits 50     # does refitting widen the intervals?
  python analysis/avm_audit.py train2025.parquet --more-models   # secondary: five model types

Needs pandas, pyarrow and lightgbm, plus scikit-learn for --more-models (see requirements.txt). To run several copies at once, set
OMP_NUM_THREADS=1 first, or they will slow each other down badly.
"""
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "benchmark-sensitivity"))
from bsr import coverage_audit, sensitivity_report  # noqa: E402

FINAL_PLAN = ROOT / "docs" / "paper2-analysis-plan.md"
RACE = ROOT / "analysis" / "data" / "cook_tract_race.csv"

PERIODS = {"development": (range(2016, 2020), (2020, 2021)),
           "confirmation": (range(2016, 2023), (2023, 2024))}
THRESHOLD = 0.02          # smallest gap that matters, log points
LEVEL = 0.975             # two primary comparisons
FOLDS = 5
MAX_ANNUAL = 0.35         # sensitivity only
MIN_YEARS = 2             # between repeat sales; quicker resales are often flips
BENCHMARKS = ["sale", "assessed"]              # primary, on every test sale
ONE_YEAR = ["sale", "assessed_1yr"]            # sensitivity: often not final when the home sold
WITH_REPEAT = ["sale", "assessed", "repeat"]   # secondary, on resold homes only
PRIMARY = [("black", "white"), ("hispanic", "white")]
SECONDARY = [("low_income", "high_income")]

# Names and addresses are never read.
KEYS = ["meta_pin", "meta_sale_document_num", "meta_sale_date", "meta_sale_price",
        "meta_1yr_pri_board_tot", "meta_2yr_pri_board_tot", "meta_triad_name", "meta_township_code", "meta_nbhd_code",
        "ind_pin_is_multicard", "ind_pin_is_prorated", "sv_is_outlier", "char_recent_renovation",
        "loc_census_acs5_tract_geoid", "loc_census_acs5_data_year", "loc_chicago_community_area_name",
        "acs5_median_income_household_past_year"]
FEATURE_PREFIXES = ("char_", "ind_land", "ind_bldg", "loc_longitude", "loc_latitude", "loc_env_",
                    "loc_access_", "loc_school_", "prox_", "shp_", "acs5_", "other_", "ccao_",
                    "time_sale_")
# The tax bill is computed from the assessed value, which is one of the benchmarks.
NOT_FEATURES = {"other_tax_bill_amount_total"}
# One reassessment year per region; each repeats every three years.
REASSESSED = {"City": 2018, "North": 2019, "South": 2020}


# --- data --------------------------------------------------------------------

def feature_names(columns):
    out = [c for c in columns if c.startswith(FEATURE_PREFIXES) and c not in NOT_FEATURES]
    return out + ["meta_township_code", "meta_nbhd_code"]


def load(path):
    import pyarrow.parquet as pq
    names = pq.ParquetFile(path).schema_arrow.names
    return pd.read_parquet(path, columns=list(dict.fromkeys(KEYS + feature_names(names))))


def prepare(raw, keep_outliers=False):
    """Apply section 7 filters. Returns the sales and the row count after each step."""
    d = raw.drop_duplicates(["meta_pin", "meta_sale_document_num"])
    counts = {"rows": len(raw), "distinct sales": len(d)}

    def flag(name):
        return d[name].astype("boolean").fillna(False).astype(bool)

    if not keep_outliers:
        d = d[~flag("sv_is_outlier")]
        counts["not flagged as outlier"] = len(d)
    d = d[~flag("ind_pin_is_multicard")]
    counts["single card"] = len(d)
    d = d[~flag("ind_pin_is_prorated")]
    counts["not prorated"] = len(d)
    d = d[(d.meta_sale_price > 0) & (d.meta_2yr_pri_board_tot > 0)
          & d.loc_census_acs5_tract_geoid.notna()].copy()
    counts["price, prior value and tract present"] = len(d)

    d["date"] = pd.to_datetime(d.meta_sale_date)
    d["year"] = d.date.dt.year
    d["quarter"] = (d.year - 2016) * 4 + d.date.dt.quarter - 1
    d["region"] = d.meta_triad_name.astype(str)
    d["tract"] = d.loc_census_acs5_tract_geoid.astype(str)
    # Chicago community area, or township outside the city.
    community = d.loc_chicago_community_area_name.astype(object)
    d["area"] = community.where(community.notna(), "township " + d.meta_township_code.astype(str)).astype(str)
    d["value_age"] = (d.year - 2 - d.region.map(REASSESSED)) % 3
    d["vintage"] = d.loc_census_acs5_data_year.astype(float).astype(int)
    d["log_sale"] = np.log(d.meta_sale_price.astype(float))
    # Assessments are 10% of market value; a common factor cancels between groups.
    # Two tax years back: the Board of Review often finishes a year's values after the
    # next year's sales have begun (plan, section 13).
    d["log_assessed"] = np.log(d.meta_2yr_pri_board_tot.astype(float) * 10)
    one_year = d.meta_1yr_pri_board_tot.astype(float)
    d["log_assessed_1yr"] = np.log(one_year.where(one_year > 0) * 10)
    d = d.sort_values(["meta_pin", "date"]).reset_index(drop=True)

    prior = d.groupby("meta_pin")[["log_sale", "quarter", "date"]].shift()
    d["prior_log_sale"], d["prior_quarter"] = prior.log_sale, prior.quarter
    d["years_between"] = (d.date - prior.date).dt.days / 365.25
    renovated = d.char_recent_renovation.astype("boolean").fillna(False).astype(bool)
    d["can_pair"] = d.years_between.notna() & ~renovated
    return d, counts


# --- groups ------------------------------------------------------------------

def tract_table(test, race):
    """One row per tract in the test period: mean shares and mean income."""
    m = test[["tract", "vintage", "acs5_median_income_household_past_year"]].merge(
        race, left_on=["vintage", "tract"], right_on=["vintage", "geoid"], how="left", validate="m:1")
    if m.population.isna().any():
        raise ValueError(f"{int(m.population.isna().sum())} sales have no race data")
    # Average over tract-years, not sales, so a busy year does not dominate.
    m = m.drop_duplicates(["tract", "vintage"])
    t = m.groupby("tract").agg(black=("share_black_nh", "mean"), hispanic=("share_hispanic", "mean"),
                               white=("share_white_nh", "mean"),
                               income=("acs5_median_income_household_past_year", "mean"))
    return t


def label_tracts(table, cutoff=0.5):
    """Race majority and income quartile per tract. Unlabeled tracts are 'none'."""
    race = pd.Series("none", index=table.index)
    for g in ("black", "hispanic", "white"):
        race[table[g] > cutoff] = g
    q = pd.qcut(table.income.rank(method="first"), 4, labels=False)
    income = pd.Series("none", index=table.index)
    income[q == 0], income[q == 3] = "low_income", "high_income"
    return pd.DataFrame({"race": race, "income": income})


def shuffle_tracts(table, rng):
    """Placebo: hand each tract another tract's whole demographic row."""
    out = table.iloc[rng.permutation(len(table))].copy()
    out.index = table.index
    return out


def tract_centers(test):
    """Average sale location per tract, in roughly equal units east and north."""
    c = test.groupby("tract")[["loc_longitude", "loc_latitude"]].mean().astype(float)
    return c.assign(loc_longitude=c.loc_longitude * np.cos(np.radians(c.loc_latitude.mean())))


def rotate_tracts(table, centers, rng):
    """Placebo that keeps neighbors together.

    Turns the demographic map by 60 to 300 degrees, half the time mirrored, and gives each tract
    the demographics that land nearest to it. Shuffling makes neighboring tracts unrelated, which
    real ones are not, so it cannot show whether intervals clustered by tract are too narrow.
    """
    xy = centers.loc[table.index].to_numpy()
    xy = xy - xy.mean(axis=0)
    angle = rng.uniform(np.pi / 3, 5 * np.pi / 3)
    turn = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]])
    if rng.random() < 0.5:
        turn = turn * [-1, 1]
    source = xy @ turn.T
    nearest = ((xy[:, None, :] - source[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
    out = table.iloc[nearest].copy()
    out.index = table.index
    return out


def usable_rotation(table, centers, rng, min_size=0.5, tries=1000):
    """A rotated map in which every racial group keeps at least ``min_size`` of its tracts.

    The county is not round, so some rotations push most of a group off the map. A few such maps
    dominate the extremes (plan, section 12). Dropping poor rotations is standard for brain maps.
    """
    def sizes(t):
        return label_tracts(t).race.value_counts().reindex(["black", "hispanic", "white"], fill_value=0)

    floor = min_size * sizes(table)
    for _ in range(tries):
        out = rotate_tracts(table, centers, rng)
        if (sizes(out) >= floor).all():
            return out
    raise ValueError("no rotation keeps every group large enough")


# --- repeat-sale benchmark ---------------------------------------------------

def fit_index(change, q_from, q_to, n_quarters):
    """Repeat-sales log price index (Bailey-Muth-Nourse), quarter 0 of the data = 0.

    Quarters with no sale in any pair come back as NaN.
    """
    n = len(change)
    x = np.zeros((n, n_quarters))
    x[np.arange(n), q_to] += 1
    x[np.arange(n), q_from] -= 1
    seen = np.abs(x).sum(axis=0) > 0
    out = np.full(n_quarters, np.nan)
    if n:
        # Minimum-norm solution: only differences are identified, and only they are used.
        out[seen] = np.linalg.lstsq(x[:, seen], np.asarray(change), rcond=None)[0]
    return out


def repeat_benchmark(d, segment, folds, min_years=MIN_YEARS):
    """Prior price moved to the sale quarter by the segment's index.

    Pairs closer together than ``min_years`` get no benchmark and stay out of the index.
    Cross-fitted: a home's own pairs never enter the index applied to it.
    """
    use_pair = d.can_pair & (d.years_between >= min_years)
    pairs = d[use_pair]
    seg = np.asarray(segment)[use_pair.to_numpy()]
    fold = pairs.meta_pin.map(folds).to_numpy()
    q0, q1 = pairs.prior_quarter.to_numpy().astype(int), pairs.quarter.to_numpy().astype(int)
    change = (pairs.log_sale - pairs.prior_log_sale).to_numpy()
    n_q = int(d.quarter.max()) + 1
    growth = np.full(len(pairs), np.nan)
    for s in pd.unique(seg):
        for k in range(FOLDS):
            fit, use = (seg == s) & (fold != k), (seg == s) & (fold == k)
            if fit.any() and use.any():
                idx = fit_index(change[fit], q0[fit], q1[fit], n_q)
                growth[use] = idx[q1[use]] - idx[q0[use]]
    return pd.Series(pairs.prior_log_sale.to_numpy() + growth, index=pairs.index).reindex(d.index)


def parcel_folds(d, seed=0):
    pins = np.sort(d.meta_pin.unique())
    return dict(zip(pins, np.random.default_rng(seed).permutation(len(pins)) % FOLDS))


# --- models ------------------------------------------------------------------

def _split_types(x):
    """Numeric columns, and string or categorical ones."""
    cat = [c for c in x if not pd.api.types.is_numeric_dtype(x[c]) and not pd.api.types.is_bool_dtype(x[c])]
    return [c for c in x if c not in cat], cat


def predict_linear(train, test, features):
    """Least squares on log price. Neighborhood codes are left out: too many levels."""
    features = [f for f in features if f != "meta_nbhd_code" and not f.startswith("loc_school_")]
    num, cat = _split_types(train[features])

    def numeric(d):
        return d[num].astype(float).to_numpy().copy()

    a, b = numeric(train), numeric(test)
    has_data = np.isfinite(a).any(axis=0)  # some features start after the training years
    num, a, b = [c for c, k in zip(num, has_data) if k], a[:, has_data], b[:, has_data]
    median = np.nanmedian(np.where(np.isfinite(a), a, np.nan), axis=0)
    a, b = (np.where(np.isfinite(m), m, median) for m in (a, b))
    size = [i for i, c in enumerate(num) if c in ("char_bldg_sf", "char_land_sf")]
    for m in (a, b):
        m[:, size] = np.log(np.clip(m[:, size], 1, None))
    mean, sd = a.mean(axis=0), a.std(axis=0)
    keep = sd > 0
    blocks = [[np.ones((len(m), 1)), (m[:, keep] - mean[keep]) / sd[keep]] for m in (a, b)]
    for c in cat:
        s, t = (v[c].astype(object).where(v[c].notna(), "missing").astype(str) for v in (train, test))
        for level in sorted(s.unique())[1:]:
            blocks[0].append((s == level).to_numpy(float)[:, None])
            blocks[1].append((t == level).to_numpy(float)[:, None])
    xa, xb = (np.hstack(m) for m in blocks)
    # A small ridge penalty only to keep collinear columns stable.
    gram = xa.T @ xa + 1e-3 * np.eye(xa.shape[1])
    return xb @ np.linalg.solve(gram, xa.T @ train.log_sale.to_numpy())


def predict_lightgbm(train, test, features, rounds=1000):
    import lightgbm as lgb
    a, b = train[features].copy(), test[features].copy()
    num, cat = _split_types(a)
    for c in num:
        a[c], b[c] = a[c].astype(float), b[c].astype(float)
    for c in cat:
        a[c], b[c] = (x[c].astype(object).where(x[c].notna(), None) for x in (a, b))
        levels = pd.CategoricalDtype(sorted(a[c].dropna().unique()))
        for x in (a, b):  # unseen levels become missing
            text = x[c].astype(object)
            x[c] = text.where(text.isin(levels.categories), None).astype(levels)
    params = {"objective": "regression", "learning_rate": 0.05, "num_leaves": 127,
              "min_data_in_leaf": 50, "feature_fraction": 0.5, "bagging_fraction": 0.8,
              "bagging_freq": 1, "cat_smooth": 50, "seed": 0, "deterministic": True,
              "force_row_wise": True, "verbose": -1}
    model = lgb.train(params, lgb.Dataset(a, train.log_sale.to_numpy()), num_boost_round=rounds)
    return model.predict(b)


def predict_hedonic(train, test, features):
    """A short textbook price regression: size, age, rooms, class, township and date."""
    short = ["char_bldg_sf", "char_land_sf", "char_yrblt", "char_beds", "char_fbath", "char_class",
             "meta_township_code", "time_sale_day"]
    return predict_linear(train, test, [f for f in short if f in features])


def predict_comparables(train, test, features, k=10, years=2):
    """Mean log price of the k most similar recent sales, by place, size and age."""
    from sklearn.neighbors import NearestNeighbors
    recent = train[train.date > train.date.max() - pd.Timedelta(days=365.25 * years)]

    def coordinates(d):
        lat = d.loc_latitude.astype(float)
        # One unit: about 1 km, 20% in floor area, or 20 years in age.
        x = np.column_stack([d.loc_longitude.astype(float) * 82.5, lat * 111,
                             np.log(d.char_bldg_sf.astype(float).clip(lower=1)) / 0.2,
                             d.char_yrblt.astype(float) / 20])
        return x

    a, b = coordinates(recent), coordinates(test)
    middle = np.nanmedian(a, axis=0)
    a, b = (np.where(np.isfinite(m), m, middle) for m in (a, b))
    near = NearestNeighbors(n_neighbors=min(k, len(a))).fit(a).kneighbors(b, return_distance=False)
    return recent.log_sale.to_numpy()[near].mean(axis=1)


def predict_forest(train, test, features, trees=100):
    """Random forest on the same features as LightGBM, categories as integer codes."""
    from sklearn.ensemble import RandomForestRegressor
    num, cat = _split_types(train[features])
    a, b = (d[num].astype(float) for d in (train, test))
    middle = a.median().fillna(0)
    a, b = a.fillna(middle), b.fillna(middle)
    codes = {}
    for c in cat:
        levels = pd.Index(sorted(train[c].dropna().astype(str).unique()))
        codes[c] = [levels.get_indexer(d[c].astype(object).where(d[c].notna(), "missing").astype(str))
                    for d in (train, test)]
    xa, xb = (np.column_stack([m.to_numpy()] + [codes[c][i] for c in cat]) for i, m in enumerate((a, b)))
    jobs = int(os.environ.get("OMP_NUM_THREADS", 0)) or -1
    model = RandomForestRegressor(trees, min_samples_leaf=5, max_features=1 / 3, max_samples=0.5,
                                  n_jobs=jobs, random_state=0)
    return model.fit(xa.astype(np.float32), train.log_sale).predict(xb.astype(np.float32))


MODELS = {"linear": predict_linear, "lightgbm": predict_lightgbm}
# Secondary. They widen the range of models; they do not add independent evidence.
MORE_MODELS = {"hedonic": predict_hedonic, "comparables": predict_comparables, "forest": predict_forest}


# --- audit -------------------------------------------------------------------

def classify_gap(estimate, interval, threshold=THRESHOLD):
    """Section 9 reading of one benchmark pair."""
    lo, hi = interval
    if abs(estimate) >= threshold and (lo > 0 or hi < 0):
        return "matters"
    if -threshold < lo and hi < threshold:
        return "negligible"
    return "undetermined"


def single_verdict(interval):
    """What an audit using only this benchmark would say."""
    lo, hi = interval
    return "positive" if lo > 0 else "negative" if hi < 0 else "none"


def model_outcome(verdicts, gap_kinds):
    """Does the benchmark change what this model's audit says?

    "changes" also needs a benchmark gap that matters. One interval excluding zero while
    another does not is weak evidence that the two differ.
    """
    if len(set(verdicts.values())) == 1:
        return "same"
    return "changes" if "matters" in gap_kinds else "differs, gap unclear"


def unresolved(estimate, intervals):
    """Disparities against the first benchmark that would get no stated direction.

    Adding a constant to one group's predictions moves every estimate and interval by that
    constant. So this is the set of disparities, for a model with errors like this one, at
    which the given intervals would not all fall on the same side of zero.
    """
    return estimate - max(hi for _, hi in intervals), estimate - min(lo for lo, _ in intervals)


def compare(test, preds, group, focal, reference, benchmarks=BENCHMARKS, n_boot=2000, level=LEVEL,
            cluster="tract"):
    """Primary A and B for one group contrast, on homes that have every benchmark."""
    group = np.asarray(group)
    use = np.isin(group, [focal, reference])
    for b in benchmarks:
        use &= np.isfinite(test[f"log_{b}"].to_numpy())
    t, g = test[use], group[use]
    out = {"focal": focal, "reference": reference, "n_focal": int((g == focal).sum()),
           "n_reference": int((g == reference).sum()), "tracts": int(t.tract.nunique()),
           "clusters": int(t[cluster].nunique()), "models": {}}
    if min(out["n_focal"], out["n_reference"]) == 0:
        return {**out, "gaps": {}, "skipped": "a group is empty"}
    for name, p in preds.items():
        rep = sensitivity_report({b: p[use] - t[f"log_{b}"].to_numpy() for b in benchmarks}, g,
                                 focal, reference, cluster=t[cluster].to_numpy(), n_boot=n_boot, level=level)
        first = benchmarks[0]
        out["models"][name] = {"direction": rep.direction, "envelope": rep.envelope,
                               "verdicts": {b: single_verdict(rep.intervals[b]) for b in benchmarks},
                               "unresolved, first benchmark only":
                                   unresolved(rep.estimates[first], [rep.intervals[first]]),
                               "unresolved, all benchmarks":
                                   unresolved(rep.estimates[first], list(rep.intervals.values())),
                               "estimates": {b: (rep.estimates[b], *rep.intervals[b]) for b in benchmarks}}
        # The prediction cancels, so this is the same whichever model is last.
        out["gaps"] = {f"{a}-{b}": (rep.estimates[a] - rep.estimates[b], *ci,
                                    classify_gap(rep.estimates[a] - rep.estimates[b], ci))
                       for (a, b), ci in rep.contrasts.items()}
    kinds = [g[3] for g in out["gaps"].values()]
    for v in out["models"].values():
        v["outcome"] = model_outcome(v["verdicts"], kinds)
    return out


def verdict(result):
    """Section 9, for one group contrast."""
    kinds = [g[3] for g in result["gaps"].values()]
    if any(m["outcome"] == "changes" for m in result["models"].values()):
        return "benchmark choice matters"
    if kinds and all(k == "negligible" for k in kinds):
        return "it does not matter much"
    return "undetermined"


def share_regression(test, table, n_boot=500, level=LEVEL, seed=0):
    """Sensitivity: slope of log(sale / assessed) on tract shares, tract bootstrap.

    Slopes are the change from a share of 0 to 1.
    """
    y = (test.log_sale - test.log_assessed).to_numpy()
    x = np.column_stack([np.ones(len(test))] + [test.tract.map(table[c]).to_numpy() for c in ("black", "hispanic")])
    _, idx = np.unique(test.tract, return_inverse=True)
    n = idx.max() + 1
    xx = np.zeros((n, 3, 3))
    xy = np.zeros((n, 3))
    np.add.at(xx, idx, x[:, :, None] * x[:, None, :])
    np.add.at(xy, idx, x * y[:, None])
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(n_boot):
        w = np.bincount(rng.integers(0, n, n), minlength=n)
        draws.append(np.linalg.solve(np.tensordot(w, xx, 1), w @ xy))
    est = np.linalg.solve(xx.sum(0), xy.sum(0))
    lo, hi = np.quantile(draws, [(1 - level) / 2, (1 + level) / 2], axis=0)
    return {c: (est[i], lo[i], hi[i]) for i, c in ((1, "black"), (2, "hispanic"))}


def coverage(test, pred, group, seed=0):
    """Coverage and shift by group. Half the parcels calibrate and half are audited.

    The cause of a coverage gap is not identified: repeat sales in this file give an
    unusable estimate of sale noise (plan, section 12).
    """
    pins = np.sort(test.meta_pin.unique())
    cal_pins = set(np.random.default_rng(seed).permutation(pins)[: len(pins) // 2])
    cal = test.meta_pin.isin(cal_pins).to_numpy()
    y = test.log_sale.to_numpy()
    rep = coverage_audit(y[cal], pred[cal], y[~cal], pred[~cal], np.asarray(group)[~cal])
    return {str(k): {"coverage": rep.coverage[k], "recentered": rep.recentered[k], "shift": rep.shift[k]}
            for k in rep.shift}


def audit(d, test, preds, table, folds, n_boot, more=None, n_maps=1000):
    """Every group result in the plan, for one set of tract demographics.

    ``more`` holds predictions from extra model types, reported as secondary.
    """
    labels = label_tracts(table)
    race = test.tract.map(labels.race).to_numpy()
    income = test.tract.map(labels.income).to_numpy()
    strict = test.tract.map(label_tracts(table, 0.7).race).to_numpy()

    def run(t, g, pairs=PRIMARY, benchmarks=BENCHMARKS, mask=None, p=preds, cluster="tract"):
        if mask is not None:
            p, t, g = {k: v[mask] for k, v in p.items()}, t[mask], g[mask]
        return [compare(t, p, g, f, r, benchmarks, n_boot, cluster=cluster) for f, r in pairs]

    out = {"primary": [{**r, "verdict": verdict(r)} for r in run(test, race)],
           "sensitivity: resampling larger areas": run(test, race, cluster="area"),
           "sensitivity: assessed value from one year before":
               run(test, race, benchmarks=ONE_YEAR),
           "secondary: income": run(test, income, SECONDARY),
           "70% cutoff": run(test, strict)}
    for region in sorted(test.region.unique()):
        out[f"within {region}"] = run(test, race, mask=(test.region == region).to_numpy())
    for age in sorted(test.value_age.dropna().unique()):
        out[f"sensitivity: assessed value set {int(age)} years after a reassessment"] = run(
            test, race, mask=(test.value_age == age).to_numpy())
    if more:
        out["secondary: more model types"] = run(test, race, p={**preds, **more})

    # Repeat sales: secondary, on resold homes only.
    def repeat(segment, min_years=MIN_YEARS):
        return test.assign(log_repeat=repeat_benchmark(d, segment, folds, min_years).loc[test.index])

    region = d.region.to_numpy()
    # Tracts outside the test period have no label and share one index.
    own = d.tract.map(labels.race).fillna("unlabeled").to_numpy()
    rate = ((test.log_sale - test.prior_log_sale) / test.years_between).abs()
    versions = {"": test, ", index per tract group": repeat(own),
                ", 1 year minimum": repeat(region, 1), ", 3 year minimum": repeat(region, 3),
                ", extreme price changes dropped": test.assign(log_repeat=test.log_repeat.where(rate <= MAX_ANNUAL))}
    for name, t in versions.items():
        out[f"secondary: repeat sales{name}"] = run(t, race, benchmarks=WITH_REPEAT)

    return {"comparisons": out,
            "rotated maps": map_test(test, preds, table, tract_centers(test), n=n_maps),
            "log(sale/assessed) on tract share": share_regression(test, table),
            "coverage": {m: coverage(test, p, race) for m, p in preds.items()}}


def placebo_rates(test, preds, table, n, n_boot=400, seed=1, centers=None):
    """How often placebo labels give a non-zero gap. Should be about 1 - LEVEL.

    Shuffles tracts, or with ``centers`` rotates the map so that neighbors stay together.
    A home price pattern that is spread over whole districts makes rotated labels fail more often.
    """
    rng = np.random.default_rng(seed)
    hits = {}
    versions = [("primary", BENCHMARKS, "tract"), ("primary, larger areas", BENCHMARKS, "area"),
                ("with repeat", WITH_REPEAT, "tract")]
    for _ in range(n):
        fake = shuffle_tracts(table, rng) if centers is None else usable_rotation(table, centers, rng)
        race = test.tract.map(label_tracts(fake).race).to_numpy()
        for title, benchmarks, cluster in versions:
            for f, r in PRIMARY:
                try:
                    res = compare(test, preds, race, f, r, benchmarks, n_boot, cluster=cluster)
                except ValueError:  # a resample without one of the groups
                    hits.setdefault(f"{title}: could not be computed", []).append(True)
                    continue
                hits.setdefault(f"{title}: could not be computed", []).append(False)
                for k, (_, lo, hi, _) in res["gaps"].items():
                    hits.setdefault(f"{title}: gap {k}", []).append(lo > 0 or hi < 0)
                for v in res["models"].values():
                    hits.setdefault(f"{title}: any direction", []).append(v["direction"] != "inconclusive")
                    hits.setdefault(f"{title}: verdict changes", []).append(v["outcome"] == "changes")
    return {k: float(np.mean(v)) for k, v in hits.items()}


def group_gaps(test, preds):
    """Function from a tract table to every primary gap, using per-tract totals for speed."""
    code, tracts = pd.factorize(test.tract)
    count = np.bincount(code)
    y, assessed = test.log_sale.to_numpy(), test.log_assessed.to_numpy()
    values = {"sale-assessed gap": assessed - y}
    for name, p in preds.items():
        values[f"{name} vs sale"], values[f"{name} vs assessed"] = p - y, p - assessed
    sums = {k: np.bincount(code, weights=v) for k, v in values.items()}

    def gaps(table):
        race = label_tracts(table).race.reindex(tracts).to_numpy()
        out = {}
        for f, r in PRIMARY:
            a, b = race == f, race == r
            for k, total in sums.items():
                out[f"{f} vs {r}: {k}"] = (total[a].sum() / count[a].sum() - total[b].sum() / count[b].sum()
                                           if a.any() and b.any() else np.nan)
        return out
    return gaps


def rotated_sizes(test, preds, table, centers, n=1000, seed=0):
    """Absolute gaps over n rotated maps. Never evaluates the unrotated table."""
    gaps, rng = group_gaps(test, preds), np.random.default_rng(seed)
    return pd.DataFrame([gaps(usable_rotation(table, centers, rng)) for _ in range(n)]).abs()


def map_test(test, preds, table, centers, n=1000, seed=0, level=LEVEL):
    """Is a gap larger than arbitrary clustered areas of the same kind would show?

    For each contrast and quantity: the gap under ``table``, the size that rotated maps stay
    under ``level`` of the time, and the share of rotated maps with a gap at least as large.
    Rotated maps are an approximation: tracts near the county edge get repeated labels. Under
    shuffled labels the needed size is too small, because the shuffled map is not clustered.
    """
    turned = rotated_sizes(test, preds, table, centers, n, seed)
    return {k: {"gap": float(v), "needed": float(turned[k].quantile(level)),
                "share as large": float((1 + (turned[k] >= abs(v)).sum()) / (1 + turned[k].notna().sum()))}
            for k, v in group_gaps(test, preds)(table).items()}


def refit_check(train, test, preds, race, features, n, seed=0, models=None):
    """Section 7 check: how much wider do intervals get when models are refit?

    Each draw resamples tracts, refits on the resampled training sales and scores the resampled
    test sales, once with the refit model and once with the original predictions. Returns the
    standard deviation of the disparity against sale price both ways. The gap between benchmarks
    does not involve the model, so refitting cannot change it.
    """
    models = models or MODELS
    names = np.unique(np.concatenate([train.tract.unique(), test.tract.unique()]))
    train_code, test_code = (np.searchsorted(names, d.tract.to_numpy()) for d in (train, test))
    y = test.log_sale.to_numpy()
    rng = np.random.default_rng(seed)
    draws = {}
    for _ in range(n):
        weight = np.bincount(rng.integers(0, len(names), len(names)), minlength=len(names))
        sample = train.iloc[np.repeat(np.arange(len(train)), weight[train_code])]
        w = weight[test_code]
        for name, fit in models.items():
            for kind, p in (("fixed", preds[name]), ("refit", fit(sample, test, features))):
                for f, r in PRIMARY:
                    a, b = (np.average((p - y)[race == g], weights=w[race == g]) for g in (f, r))
                    draws.setdefault(f"{name}, {f} vs {r}", {}).setdefault(kind, []).append(a - b)
    return {k: {"sd fixed": float(np.std(v["fixed"], ddof=1)), "sd refit": float(np.std(v["refit"], ddof=1)),
                "refits": n} for k, v in draws.items()}


# --- command line ------------------------------------------------------------

def check_unblinding(real_labels, period, out, plan=FINAL_PLAN):
    """Refuse to show real group results before the plan is final."""
    if not real_labels:
        if period == "confirmation":
            raise SystemExit("Refused: test the code on the development period, not confirmation.")
        return
    text = plan.read_text() if plan.exists() else ""
    if not any(line.startswith("**Status: COMMITTED") for line in text.splitlines()):
        raise SystemExit(f"Refused: {plan.name} is missing or not marked COMMITTED.")
    if period == "confirmation" and (out is None or Path(out).exists()):
        raise SystemExit("Refused: confirmation runs once. Give --out a path that does not exist yet.")


def show(result):
    for title, rows in result["comparisons"].items():
        print(f"\n== {title}")
        for r in rows:
            print(f"  {r['focal']} vs {r['reference']}: {r['n_focal']:,} vs {r['n_reference']:,} sales, "
                  f"{r['tracts']} tracts, {r['clusters']} clusters" + (f"  -> {r['verdict']}" if "verdict" in r else ""))
            for m, v in r["models"].items():
                said = ", ".join(f"{b}: {x}" for b, x in v["verdicts"].items())
                one, every = v["unresolved, first benchmark only"], v["unresolved, all benchmarks"]
                print(f"    {m:<11} {v['outcome']} ({said}); unresolved {every[0]:+.3f} to {every[1]:+.3f}, "
                      f"on one benchmark {one[0]:+.3f} to {one[1]:+.3f}")
            for k, (e, lo, hi, kind) in r["gaps"].items():
                print(f"    gap {k:<16} {e:+.3f} [{lo:+.3f}, {hi:+.3f}]  {kind}")
            for m, v in r["models"].items():
                cells = "  ".join(f"{b} {e:+.3f} [{lo:+.3f}, {hi:+.3f}]" for b, (e, lo, hi) in v["estimates"].items())
                print(f"    {m:<11} {v['direction']:<12} {cells}")
    print("\n== log(sale/assessed) on tract share, 0 to 1")
    for k, (e, lo, hi) in result["log(sale/assessed) on tract share"].items():
        print(f"  {k:<9} {e:+.3f} [{lo:+.3f}, {hi:+.3f}]")
    print("\n== against rotated maps (secondary)")
    for k, v in result["rotated maps"].items():
        print(f"  {k:<42} gap {v['gap']:+.3f}  needed {v['needed']:.3f}  "
              f"maps with a gap as large {v['share as large']:.1%}")
    print("\n== coverage, target 90%")
    for m, groups in result["coverage"].items():
        for g, v in groups.items():
            print(f"  {m:<9} {g:<9} covered {v['coverage']:.1%}  after removing shift "
                  f"{v['recentered']:.1%}  shift {v['shift']:+.3f}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("data")
    ap.add_argument("--period", choices=PERIODS, default="development")
    ap.add_argument("--real-labels", action="store_true")
    ap.add_argument("--keep-outliers", action="store_true", help="sensitivity: keep flagged sales")
    ap.add_argument("--n-boot", type=int, default=2000)
    ap.add_argument("--rounds", type=int, default=1000, help="LightGBM trees")
    ap.add_argument("--seed", type=int, default=0, help="seed for shuffling labels")
    ap.add_argument("--placebo", type=int, default=0, help="only estimate error rates, over N shuffles")
    ap.add_argument("--rotate", action="store_true", help="with --placebo: rotate the map instead of shuffling")
    ap.add_argument("--refits", type=int, default=0, help="only compare intervals with and without N refits")
    ap.add_argument("--more-models", action="store_true", help="secondary: add three more model types")
    ap.add_argument("--out", help="write results as JSON")
    a = ap.parse_args(argv)
    check_unblinding(a.real_labels, a.period, a.out)
    if a.placebo and a.real_labels:
        raise SystemExit("--placebo always uses shuffled labels; drop --real-labels.")
    if a.rotate and not a.placebo:
        raise SystemExit("--rotate only applies with --placebo.")
    if a.placebo and a.refits:
        raise SystemExit("Run --placebo and --refits separately.")

    raw = load(a.data)
    features = feature_names(raw.columns)
    d, counts = prepare(raw, a.keep_outliers)
    for k, v in counts.items():
        print(f"{v:>9,}  {k}")
    train_years, test_years = PERIODS[a.period]
    folds = parcel_folds(d)
    d["log_repeat"] = repeat_benchmark(d, d.region.to_numpy(), folds)
    train, test = d[d.year.isin(train_years)], d[d.year.isin(test_years)]
    print(f"{len(train):>9,}  training sales\n{len(test):>9,}  test sales, "
          f"{int(test.log_repeat.notna().sum()):,} with a repeat-sale benchmark; {len(features)} features")

    preds = {"linear": predict_linear(train, test, features),
             "lightgbm": predict_lightgbm(train, test, features, a.rounds)}
    more = {k: f(train, test, features) for k, f in MORE_MODELS.items()} if a.more_models else {}
    y = test.log_sale.to_numpy()
    for m, p in {**preds, **more}.items():
        print(f"  {m:<11} test error sd {np.std(y - p):.3f}, R2 of log price {1 - np.var(y - p) / np.var(y):.3f}")

    table = tract_table(test, pd.read_csv(RACE, dtype={"geoid": str}))
    if a.placebo:
        print(f"\nShare of intervals excluding zero over {a.placebo} {'rotations' if a.rotate else 'shuffles'} (nominal {1 - LEVEL:.1%})")
        result = placebo_rates(test, preds, table, a.placebo, seed=a.seed,
                               centers=tract_centers(test) if a.rotate else None)
        for k, v in result.items():
            print(f"  {k:<44} {v:.1%}")
        if a.rotate:
            sizes = rotated_sizes(test, preds, table, tract_centers(test), seed=a.seed)
            result["size needed"] = sizes.quantile(LEVEL).to_dict()
            print(f"\nGap size that rotated maps stay under {LEVEL:.1%} of the time (1,000 rotations)")
            for k, v in result["size needed"].items():
                print(f"  {k:<44} {v:.3f}   median {sizes[k].median():.3f}")
    else:
        if not a.real_labels:
            table = shuffle_tracts(table, np.random.default_rng(a.seed))
            print("\n*** PLACEBO: tract demographics are shuffled. These are not findings. ***")
        if a.refits:
            race = test.tract.map(label_tracts(table).race).to_numpy()
            fits = {"linear": predict_linear,
                    "lightgbm": lambda x, t, f: predict_lightgbm(x, t, f, a.rounds)}
            result = refit_check(train, test, preds, race, features, a.refits, a.seed, fits)
            print(f"\nSpread of the disparity against sale price over {a.refits} tract resamples")
            for k, v in result.items():
                print(f"  {k:<30} fixed {v['sd fixed']:.4f}  refit {v['sd refit']:.4f}  "
                      f"ratio {v['sd refit'] / v['sd fixed']:.2f}")
        else:
            result = audit(d, test, preds, table, folds, a.n_boot, more)
            show(result)
    if a.out:
        payload = {"period": a.period, "real_labels": a.real_labels, "keep_outliers": a.keep_outliers,
                   "counts": counts, "result": result}
        with open(a.out, "x") as f:
            json.dump(payload, f, indent=1, default=float)


if __name__ == "__main__":
    main()
