"""Offline tests for analysis/avm_audit.py on made-up sales with a known answer."""
import sys
from pathlib import Path

import numpy as np
import pytest

pd = pytest.importorskip("pandas")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))
import avm_audit as m  # noqa: E402

LAG = 0.10  # majority-Black tracts' assessments sit this much further below value


def make_raw(n_parcels=6000, seed=0):
    """Two sales per parcel, 60 tracts, assessed values lagging in Black tracts only."""
    rng = np.random.default_rng(seed)
    pin = np.repeat(np.arange(n_parcels), 2)
    tract = pin % 60
    first = rng.uniform(0, 4, n_parcels)
    when = np.column_stack([first, first + rng.uniform(1.2, 4.9, n_parcels)]).ravel()
    sqft = rng.uniform(800, 3000, n_parcels)[pin]
    value = 12 + 0.6 * np.log(sqft / 1500) + 0.05 * when
    sale = value + rng.normal(0, 0.05, pin.size)
    assessed = value - 0.2 - LAG * (tract < 20) + rng.normal(0, 0.05, pin.size)
    date = pd.Timestamp("2016-01-04") + pd.to_timedelta((when * 365.25).astype(int), "D")
    d = pd.DataFrame({
        "meta_pin": pin.astype(str), "meta_sale_document_num": np.arange(pin.size).astype(str),
        "meta_sale_date": date, "meta_sale_price": np.exp(sale),
        "meta_2yr_pri_board_tot": np.exp(assessed) / 10,
        "meta_1yr_pri_board_tot": np.exp(assessed + 0.03) / 10, "meta_triad_name": np.where(tract % 2, "City", "South"),
        "meta_township_code": "70", "meta_nbhd_code": "1", "ind_pin_is_multicard": False,
        "ind_pin_is_prorated": False, "sv_is_outlier": False, "char_recent_renovation": False,
        "loc_census_acs5_tract_geoid": [f"T{t:02d}" for t in tract],
        "acs5_median_income_household_past_year": 40000.0 + 1000 * tract, "char_bldg_sf": sqft,
        "loc_chicago_community_area_name": np.where(tract % 2, "area " + pd.Series(tract // 6).astype(str), None),
        "loc_longitude": -87.7 + 0.01 * (tract % 10), "loc_latitude": 41.8 + 0.01 * (tract // 10),
        "char_yrblt": 1950.0,
        "time_sale_day": (when * 365.25).astype(int)})
    d["loc_census_acs5_data_year"] = d.meta_sale_date.dt.year.astype(str)
    return d


def make_race():
    rows = []
    for v in range(2016, 2025):
        for t in range(60):
            b, h, w = [(0.9, 0.05, 0.05), (0.05, 0.9, 0.05), (0.05, 0.05, 0.9)][t // 20]
            rows.append({"vintage": v, "geoid": f"T{t:02d}", "population": 100,
                         "share_black_nh": b, "share_hispanic": h, "share_white_nh": w})
    return pd.DataFrame(rows)


@pytest.fixture(scope="module")
def study():
    raw = make_raw()
    d, _ = m.prepare(raw)
    folds = m.parcel_folds(d)
    d["log_repeat"] = m.repeat_benchmark(d, d.region.to_numpy(), folds)
    test = d[d.year.isin((2020, 2021))]
    train = d[d.year < 2020]
    pred = m.predict_linear(train, test, ["char_bldg_sf", "time_sale_day", "meta_township_code"])
    return d, test, {"linear": pred}, m.tract_table(test, make_race()), folds


def test_prepare_filters_and_counts():
    raw = make_raw(50)
    raw.loc[0, "sv_is_outlier"] = True
    raw.loc[2, "ind_pin_is_multicard"] = True
    raw.loc[4, "ind_pin_is_prorated"] = True
    raw.loc[6, "meta_2yr_pri_board_tot"] = np.nan
    raw.loc[8, "meta_1yr_pri_board_tot"] = 0.0  # only the sensitivity needs this one
    d, counts = m.prepare(pd.concat([raw, raw.iloc[[10]]]))
    assert counts["rows"] == 101 and counts["distinct sales"] == 100 and len(d) == 96
    assert len(m.prepare(raw, keep_outliers=True)[0]) == 97


def test_main_benchmark_is_the_value_from_two_years_before():
    d, _ = m.prepare(make_raw(50))
    assert np.allclose(np.exp(d.log_assessed), d.meta_2yr_pri_board_tot * 10)
    assert np.allclose(d.log_assessed_1yr - d.log_assessed, 0.03)


def test_pairs_need_two_years_and_no_flagged_renovation():
    raw = make_raw(400)
    raw.loc[1, "meta_sale_date"] = raw.loc[0, "meta_sale_date"] + pd.Timedelta(days=600)
    raw.loc[3, "meta_sale_date"] = raw.loc[2, "meta_sale_date"] + pd.Timedelta(days=1200)
    raw.loc[3, "char_recent_renovation"] = True
    raw.loc[5, "meta_sale_date"] = raw.loc[4, "meta_sale_date"] + pd.Timedelta(days=1200)
    d, _ = m.prepare(raw)
    folds, seg = m.parcel_folds(d), np.zeros(len(d))

    def has(doc, **k):
        return bool(m.repeat_benchmark(d, seg, folds, **k).notna()[d.meta_sale_document_num == doc].item())

    assert not has("0") and not has("1") and not has("3") and has("5")
    assert has("1", min_years=1) and not has("3", min_years=1)


def test_features_leave_out_assessed_values_people_and_tax_bill():
    f = m.feature_names(["char_beds", "meta_board_tot", "meta_sale_buyer_name", "loc_property_address",
                         "other_tax_bill_amount_total", "other_tax_bill_rate", "sv_is_outlier"])
    assert f == ["char_beds", "other_tax_bill_rate", "meta_township_code", "meta_nbhd_code"]
    assert not any("name" in k or "address" in k for k in m.KEYS
                   if k not in ("meta_triad_name", "loc_chicago_community_area_name"))  # places, not people


def test_index_recovers_growth():
    rng = np.random.default_rng(0)
    q0 = rng.integers(0, 10, 5000)
    q1 = q0 + rng.integers(1, 10, 5000)
    idx = m.fit_index(0.02 * (q1 - q0) + rng.normal(0, 0.05, 5000), q0, q1, 21)
    assert np.allclose(np.diff(idx[:19]), 0.02, atol=0.01)
    assert np.isnan(idx[20])


def test_repeat_benchmark_does_not_use_the_homes_own_pair(study):
    d, *_ , folds = study
    i = d.index[d.log_repeat.notna()][0]
    changed = d.copy()
    changed.loc[i, "log_sale"] += 5.0
    before = d.log_repeat[i]
    after = m.repeat_benchmark(changed, changed.region.to_numpy(), folds)[i]
    assert after == pytest.approx(before)


def test_known_lag_is_recovered_only_in_the_group_that_has_it(study):
    _, test, preds, table, _ = study
    race = test.tract.map(m.label_tracts(table).race).to_numpy()
    black = m.compare(test, preds, race, "black", "white", m.WITH_REPEAT, n_boot=500)
    e, _, hi, kind = black["gaps"]["sale-assessed"]
    assert e == pytest.approx(-LAG, abs=0.01) and hi < 0 and kind == "matters"
    assert black["gaps"]["sale-repeat"][3] == "negligible"
    hispanic = m.compare(test, preds, race, "hispanic", "white", m.WITH_REPEAT, n_boot=500)
    assert m.verdict(hispanic) == "it does not matter much"


def test_injected_bias_moves_every_estimate_by_that_amount(study):
    _, test, preds, table, _ = study
    race = test.tract.map(m.label_tracts(table).race).to_numpy()
    base = m.compare(test, preds, race, "black", "white", n_boot=50)
    for bias in (0.02, 0.05, 0.10, 0.20):
        moved = m.compare(test, {"linear": preds["linear"] - bias * (race == "black")}, race, "black", "white", n_boot=50)
        for b in m.BENCHMARKS:
            assert (moved["models"]["linear"]["estimates"][b][0]
                    - base["models"]["linear"]["estimates"][b][0]) == pytest.approx(-bias)
        assert moved["gaps"]["sale-assessed"][0] == pytest.approx(base["gaps"]["sale-assessed"][0])


def test_verdict_changes_only_when_the_benchmarks_disagree(study):
    _, test, preds, table, _ = study
    race = test.tract.map(m.label_tracts(table).race).to_numpy()

    def at(bias, focal="black"):
        r = m.compare(test, {"linear": preds["linear"] + bias * (race == focal)}, race, focal, "white", n_boot=300)
        return r["models"]["linear"], m.verdict(r)

    fair, overall = at(0.0)  # fair against sales, too high against lagging assessments
    assert fair["verdicts"] == {"sale": "none", "assessed": "positive"}
    assert fair["outcome"] == "changes" and overall == "benchmark choice matters"
    opposite, _ = at(-LAG / 2)
    assert opposite["verdicts"] == {"sale": "negative", "assessed": "positive"}
    large, _ = at(0.3)  # clears the limit, so the benchmark no longer matters
    assert large["outcome"] == "same" and large["direction"] == "positive"
    assert at(0.0, "hispanic")[0]["outcome"] == "same"


def test_unresolved_range_is_where_the_direction_label_switches(study):
    _, test, preds, table, _ = study
    race = test.tract.map(m.label_tracts(table).race).to_numpy()

    def at(bias):
        r = m.compare(test, {"linear": preds["linear"] + bias * (race == "black")}, race, "black", "white", n_boot=300)
        return r["models"]["linear"]

    base = at(0.0)
    d0, (lo, hi) = base["estimates"]["sale"][0], base["unresolved, all benchmarks"]
    assert hi - lo > LAG
    for disparity, label in ((lo - 0.001, "negative"), (hi + 0.001, "positive")):
        assert at(disparity - d0)["direction"] == label
    for disparity in (lo + 0.001, hi - 0.001):
        assert at(disparity - d0)["direction"] not in ("negative", "positive")


@pytest.mark.parametrize("verdicts, kinds, outcome", [
    (("none", "none"), ["matters"], "same"), (("none", "positive"), ["matters"], "changes"),
    (("negative", "positive"), ["matters"], "changes"),
    (("none", "positive"), ["undetermined"], "differs, gap unclear")])
def test_model_outcome(verdicts, kinds, outcome):
    assert m.model_outcome(dict(zip("ab", verdicts)), kinds) == outcome


def test_shuffling_keeps_rows_whole_and_breaks_the_link(study):
    table = study[3]
    s = m.shuffle_tracts(table, np.random.default_rng(0))
    assert list(s.index) == list(table.index) and not s.equals(table)
    assert sorted(map(tuple, s.to_numpy())) == sorted(map(tuple, table.to_numpy()))


def test_missing_race_data_is_an_error(study):
    with pytest.raises(ValueError):
        m.tract_table(study[1], make_race().query("geoid != 'T05'"))


def test_full_audit_runs(study, capsys):
    d, test, preds, table, folds = study
    result = m.audit(d, test, preds, table, folds, n_boot=50, n_maps=5)
    m.show(result)
    assert "index per tract group" in capsys.readouterr().out
    primary, secondary = result["comparisons"]["primary"][0], result["comparisons"]["secondary: repeat sales"][0]
    assert list(primary["gaps"]) == ["sale-assessed"] and "verdict" not in secondary
    assert primary["n_focal"] > secondary["n_focal"]  # every sale, not only resold homes
    slope = result["log(sale/assessed) on tract share"]["black"]
    assert slope[0] > 0


@pytest.mark.parametrize("e, ci, kind", [
    (0.05, (0.03, 0.07), "matters"), (0.0, (-0.01, 0.01), "negligible"),
    (0.03, (-0.01, 0.07), "undetermined"), (0.015, (0.005, 0.025), "undetermined")])
def test_classify_gap(e, ci, kind):
    assert m.classify_gap(e, ci) == kind


def test_real_labels_are_refused_until_the_plan_is_committed(tmp_path):
    plan = tmp_path / "plan.md"
    with pytest.raises(SystemExit):
        m.check_unblinding(True, "development", None, plan)
    plan.write_text("**Status: DRAFT.** Later: **Status: COMMITTED**\n")
    with pytest.raises(SystemExit):
        m.check_unblinding(True, "development", None, plan)
    plan.write_text("**Status: COMMITTED 2027-01-31.**\n")
    m.check_unblinding(True, "development", None, plan)


def test_confirmation_runs_once_and_never_blinded(tmp_path):
    plan, out = tmp_path / "plan.md", tmp_path / "r.json"
    plan.write_text("**Status: COMMITTED 2027-01-31.**\n")
    with pytest.raises(SystemExit):
        m.check_unblinding(False, "confirmation", out, plan)
    m.check_unblinding(True, "confirmation", out, plan)
    out.write_text("{}")
    with pytest.raises(SystemExit):
        m.check_unblinding(True, "confirmation", out, plan)


def test_lightgbm_predicts():
    pytest.importorskip("lightgbm")
    d, _ = m.prepare(make_raw(1000))
    d["char_kind"] = pd.Categorical(np.where(d.char_bldg_sf > 1500, "a", "b"))
    train, test = d[d.year < 2020], d[d.year >= 2020]
    p = m.predict_lightgbm(train, test, ["char_bldg_sf", "char_kind"], rounds=50)
    assert np.corrcoef(p, test.log_sale)[0, 1] > 0.8


def test_linear_handles_missing_categories_and_empty_columns():
    d, _ = m.prepare(make_raw(500))
    d["char_kind"] = np.where(np.arange(len(d)) % 3 == 0, None, "a")
    d["other_new"] = np.nan
    train, test = d[d.year < 2020], d[d.year >= 2020]
    p = m.predict_linear(train, test, ["char_bldg_sf", "char_kind", "other_new"])
    assert np.isfinite(p).all()


def test_area_is_community_area_or_township_and_value_age_follows_the_cycle():
    raw = make_raw(60)
    raw["meta_triad_name"] = np.resize(["City", "North", "South"], len(raw))
    d, _ = m.prepare(raw)
    city = d.loc_chicago_community_area_name.notna()
    assert d.area[city].str.startswith("area ").all() and (d.area[~city] == "township 70").all()
    # The value used is from two years before the sale; Chicago was reassessed in 2018 and 2021.
    age = d.groupby(["region", "year"]).value_age.first()
    assert (age["City", 2020], age["City", 2021]) == (0, 1)
    assert (age["North", 2020], age["North", 2021]) == (2, 0)
    assert (age["South", 2020], age["South", 2021]) == (1, 2)


def test_clustering_on_larger_areas_changes_only_the_intervals(study):
    _, test, preds, table, _ = study
    race = test.tract.map(m.label_tracts(table).race).to_numpy()
    by_block = test.assign(area=test.tract.str[1:].astype(int) // 5)
    a, b = (m.compare(by_block, preds, race, "black", "white", n_boot=100, cluster=c) for c in ("tract", "area"))
    assert a["clusters"] == 40 and b["clusters"] == 8
    assert a["gaps"]["sale-assessed"][0] == b["gaps"]["sale-assessed"][0]
    assert a["gaps"]["sale-assessed"][1:3] != b["gaps"]["sale-assessed"][1:3]


def test_rotation_keeps_neighbors_together_and_moves_the_map(study):
    _, test, _, table, _ = study
    side = 24
    x, y = np.meshgrid(np.arange(side), np.arange(side))
    names = [f"G{i:03d}" for i in range(side * side)]
    centers = pd.DataFrame({"loc_longitude": x.ravel(), "loc_latitude": y.ravel()}, index=names, dtype=float)
    grid = pd.DataFrame({"black": (x.ravel() < side / 2).astype(float)}, index=names)

    def neighbors_alike(t):
        v = t.black.to_numpy().reshape(side, side)
        return (v[:, 1:] == v[:, :-1]).mean()

    rng = np.random.default_rng(0)
    for _ in range(5):
        turned = m.rotate_tracts(grid, centers, rng)
        assert list(turned.index) == names and neighbors_alike(turned) > 0.9
        assert neighbors_alike(m.shuffle_tracts(grid, rng)) < 0.6
    assert not m.rotate_tracts(grid, centers, rng).equals(grid)


def test_placebo_rates_cover_both_kinds_and_both_clusterings(study):
    _, test, preds, table, _ = study
    for centers in (None, m.tract_centers(test)):
        rates = m.placebo_rates(test, preds, table, 2, n_boot=20, centers=centers)
        assert "primary: verdict changes" in rates or rates["primary: could not be computed"] == 1
        assert all(0 <= v <= 1 for v in rates.values())


def test_refit_check_adds_model_uncertainty(study):
    d, test, _, table, _ = study
    train = d[d.year < 2020]
    race = test.tract.map(m.label_tracts(table).race).to_numpy()

    def tract_mean(a, b, _):  # depends on nothing but the resampled training sales
        return np.full(len(b), a.log_sale.mean()) + (race == "black") * a.log_sale.head(50).mean()

    preds = {"toy": tract_mean(train, test, None)}
    out = m.refit_check(train, test, preds, race, [], 20, models={"toy": tract_mean})
    row = out["toy, black vs white"]
    assert row["refits"] == 20 and row["sd refit"] > row["sd fixed"] > 0
    same = m.refit_check(train, test, preds, race, [], 5, models={"toy": lambda *_: preds["toy"]})
    assert same["toy, black vs white"]["sd refit"] == pytest.approx(same["toy, black vs white"]["sd fixed"])


@pytest.mark.parametrize("name", m.MORE_MODELS)
def test_extra_models_predict(name):
    pytest.importorskip("sklearn")
    d, _ = m.prepare(make_raw(1000))
    d["char_class"] = np.where(d.char_bldg_sf > 1500, "a", None)
    train, test = d[d.year < 2020], d[d.year >= 2020]
    p = m.MORE_MODELS[name](train, test, ["char_bldg_sf", "char_class", "meta_township_code", "time_sale_day"])
    assert np.isfinite(p).all() and np.corrcoef(p, test.log_sale)[0, 1] > 0.8


def test_extra_models_are_reported_as_secondary_only(study):
    d, test, preds, table, folds = study
    out = m.audit(d, test, preds, table, folds, 30, more={"copy": preds["linear"]}, n_maps=5)["comparisons"]
    assert set(out["secondary: more model types"][0]["models"]) == {"linear", "copy"}
    assert set(out["primary"][0]["models"]) == {"linear"}


def test_map_test_separates_a_group_gap_from_a_regional_pattern():
    side = 20
    x, y = (v.ravel() for v in np.meshgrid(np.arange(side), np.arange(side)))
    names = np.array([f"G{i:03d}" for i in range(side * side)])
    centers = pd.DataFrame({"loc_longitude": x, "loc_latitude": y}, index=names, dtype=float)
    patches = np.random.default_rng(1).random((5, 5)) < 0.5  # irregular, so turning it does not repeat it
    block = patches[x // 4, y // 4]
    table = pd.DataFrame({"black": block * 1.0, "hispanic": 0.0, "white": ~block * 1.0,
                          "income": np.arange(side * side, dtype=float)}, index=names)
    noise = np.random.default_rng(0).normal(0, 0.01, side * side)

    def run(assessed):
        test = pd.DataFrame({"tract": names, "log_sale": 0.0, "log_assessed": assessed + noise})
        return m.map_test(test, {"flat": np.zeros(side * side)}, table, centers, n=200)

    tied = run(-0.1 * block)["black vs white: sale-assessed gap"]
    assert tied["gap"] == pytest.approx(-0.1, abs=0.005) and tied["share as large"] < 0.05
    slope = run(0.02 * x)["black vs white: sale-assessed gap"]  # spread across the map, not tied to groups
    assert slope["share as large"] > 0.05 and slope["needed"] > 0.02
    empty = run(0 * x)["hispanic vs white: sale-assessed gap"]
    assert np.isnan(empty["gap"])


def test_usable_rotation_keeps_groups_large_or_fails(study):
    _, test, _, table, _ = study
    centers, rng = m.tract_centers(test), np.random.default_rng(0)
    for _ in range(5):
        sizes = m.label_tracts(m.usable_rotation(table, centers, rng)).race.value_counts()
        assert (sizes.reindex(["black", "hispanic", "white"], fill_value=0) >= 10).all()
    with pytest.raises(ValueError):
        m.usable_rotation(table, centers, rng, min_size=2.0, tries=3)
