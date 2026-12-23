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
    assert not any("name" in k or "address" in k for k in m.KEYS if k != "meta_triad_name")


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
    result = m.audit(d, test, preds, table, folds, n_boot=50)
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
