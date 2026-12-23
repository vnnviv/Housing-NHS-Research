"""Offline tests for analysis/detection_simulation.py with made-up tracts."""
import inspect
import sys
from pathlib import Path

import numpy as np
import pytest

pd = pytest.importorskip("pandas")
pytest.importorskip("scipy")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "analysis"))
import avm_audit as m  # noqa: E402
import detection_simulation as s  # noqa: E402

NAMES = np.array([f"T{i:03d}" for i in range(300)])


def world(seed=0):
    """300 tracts, three clustered groups, and sales whose error is known."""
    rng = np.random.default_rng(seed)
    lon, lat = rng.uniform(-0.15, 0.15, 300), rng.uniform(41.8, 42.1, 300)
    side = np.digitize(lon, [-0.05, 0.05])
    table = pd.DataFrame({g: np.where(side == i, 0.9, 0.05) for i, g in enumerate(("black", "white", "hispanic"))},
                         index=NAMES).assign(income=np.arange(300.0))
    code = np.repeat(np.arange(300), rng.integers(5, 40, 300))
    y = rng.normal(12, 0.3, len(code))
    test = pd.DataFrame({"tract": NAMES[code], "area": (code // 10).astype(str), "log_sale": y,
                         "log_assessed": y + rng.normal(0, 0.1, len(code)),
                         "loc_longitude": lon[code], "loc_latitude": lat[code]})
    return test, {"lightgbm": y + rng.normal(0, 0.1, len(code))}, table


def test_gap_and_interval_match_the_audit():
    test, preds, table = world()
    z = s.tract_summary(test, preds)
    race = s.labels_of(table, z["tracts"])
    got = s.gap_weights(race, z["count"], "black", "white") @ z["mean"]["lightgbm vs sale"]
    res = m.compare(test, preds, test.tract.map(m.label_tracts(table).race), "black", "white", n_boot=4000)
    est, lo, hi = res["models"]["lightgbm"]["estimates"]["sale"]
    assert got == pytest.approx(est)
    draws = s.bootstrap_gaps(z["mean"]["lightgbm vs sale"][None], race, z["count"], np.arange(300),
                             "black", "white", 4000, 1)
    half = (1 - m.LEVEL) / 2
    assert np.quantile(draws, [half, 1 - half]) == pytest.approx([lo, hi], abs=0.003)


def test_detectable_size_with_a_known_normal_answer():
    rng = np.random.default_rng(1)
    z = {"mean": {"lightgbm vs sale": rng.normal(0, 1, 5), "lightgbm vs assessed": np.zeros(5)}}
    # One weight column drives the gap, so gaps are standard normal times a constant.
    pull = lambda: {p: np.outer(rng.normal(size=40000), z["mean"]["lightgbm vs sale"])  # noqa: E731
                    / (z["mean"]["lightgbm vs sale"] ** 2).sum() for p in m.PRIMARY}
    r = s.real_error_limits(z, pull(), pull())["black vs white: lightgbm vs sale"]
    assert r["critical"] == pytest.approx(s.Z_CRIT, abs=0.05)
    assert r["found 80%"] == pytest.approx(s.Z_CRIT + s.Z_POWER, abs=0.06)
    assert r["false alarms"] == pytest.approx(0.025, abs=0.005)


def test_needing_both_benchmarks_is_never_easier():
    test, preds, table = world()
    z = s.tract_summary(test, preds)
    w = [s.turned_weights(table, m.tract_centers(test).reindex(z["tracts"]), z["tracts"], z["count"], 30, k) for k in (1, 2)]
    r = s.real_error_limits(z, *w)
    for p in ("black vs white", "hispanic vs white"):
        both = r[f"{p}: lightgbm, both benchmarks"]["found 80%"]
        assert both >= r[f"{p}: lightgbm vs sale"]["found 80%"]
        assert both >= r[f"{p}: lightgbm vs assessed"]["found 80%"]


def test_intervals_have_nominal_error_without_clustering_and_too_many_with_it():
    test, preds, table = world()
    z = s.tract_summary(test, preds)
    centers = m.tract_centers(test).reindex(z["tracts"])
    dist = s.distances(centers)

    def false_alarms(smooth):
        f = {"smooth": [smooth, 0.0], "length_km": [8.0, 8.0], "own": 0.01, "noise": 0.01}
        rows = s.known_truth((table, centers, z, f, dist, 1500, 5, 400, 3))
        return next(r["false"] for r in rows if r["method"] == "tract intervals")

    assert false_alarms(0.0) == pytest.approx(0.025, abs=0.02)
    assert false_alarms(0.01) > 0.15


def test_fitted_field_recovers_total_spread():
    test, preds, _ = world()
    z = s.tract_summary(test, preds)
    dist = s.distances(m.tract_centers(test).reindex(z["tracts"]))
    true = {"smooth": [0.02, 0.0], "length_km": [2.0, 10.0], "own": 0.005, "noise": 0.01}
    root = np.linalg.cholesky(s.covariance(true, dist, z["count"]))
    f = s.fit_field(root @ np.random.default_rng(4).normal(size=300), z["count"], 0.01, dist)
    assert sum(f["smooth"]) + f["own"] == pytest.approx(0.025, rel=0.35)


def test_there_is_no_way_to_ask_for_real_labels(monkeypatch):
    with pytest.raises(SystemExit):
        s.main(["x.parquet", "--real-labels"])
    # Every map that reaches the calculations comes from usable_rotation.
    seen = []
    real = m.usable_rotation
    monkeypatch.setattr(m, "usable_rotation", lambda t, c, r: seen.append(1) or real(t, c, r))
    test, preds, table = world()
    z = s.tract_summary(test, preds)
    s.turned_weights(table, m.tract_centers(test).reindex(z["tracts"]), z["tracts"], z["count"], 4, 0)
    assert len(seen) == 4
    assert "= labels_of(table" not in inspect.getsource(s)
