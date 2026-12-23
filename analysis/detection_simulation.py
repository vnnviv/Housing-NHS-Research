"""How small a disparity could the Paper 2 audit detect? Made-up groups only.

Two parts, both on the development period (2020-21) and both blinded.

1. Real model errors, made-up maps. The demographic map is turned (avm_audit.usable_rotation), a
   gap of known size is added, and the script records how large it must be to be found 80% of the
   time. Critical sizes come from one set of maps and power from a separate set.
2. Made-up errors, made-up maps. A spatial model is fitted to tract average errors without using
   any group. Errors drawn from it have a true group gap of exactly zero before one is added, so
   false alarms, coverage and power of each interval can be measured against a known answer.

The real, unturned map is never evaluated against real prices, assessed values or predictions.
There is no option to do so. Turned maps are never turned again on real data, because a second
turn could undo the first.

Get the data as described in avm_audit.py, then:
  python analysis/detection_simulation.py train2025.parquet --out results.json
Takes about six minutes on four cores with OMP_NUM_THREADS=1 and OPENBLAS_NUM_THREADS=1.
"""
import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import avm_audit as m  # noqa: E402

KM = 111.0
GAPS = (0.0, 0.02, 0.05, 0.10)
Z_CRIT, Z_POWER = 2.2414, 0.8416  # two-sided 97.5% interval, 80% power


# --- tract summaries ---------------------------------------------------------

def tract_summary(test, preds):
    """Sales, position, area and total error per tract, for each audited quantity."""
    code, tracts = pd.factorize(test.tract, sort=True)
    count = np.bincount(code).astype(float)
    y, assessed = test.log_sale.to_numpy(), test.log_assessed.to_numpy()
    values = {"sale-assessed gap": assessed - y}
    for name, p in preds.items():
        values[f"{name} vs sale"], values[f"{name} vs assessed"] = p - y, p - assessed
    mean, noise = {}, {}
    for k, v in values.items():
        mean[k] = np.bincount(code, weights=v) / count
        noise[k] = float(((v - mean[k][code]) ** 2).sum() / (len(v) - len(tracts)))
    area = test.groupby("tract").area.agg(lambda a: a.mode().iloc[0]).reindex(tracts)
    return {"tracts": tracts, "count": count, "mean": mean, "noise": noise,
            "area": pd.factorize(area)[0]}


def labels_of(table, tracts):
    return m.label_tracts(table).race.reindex(tracts).to_numpy()


def gap_weights(race, count, focal, reference):
    """w with w @ tract_mean equal to the sale-weighted group gap."""
    a, b = (race == focal) * count, (race == reference) * count
    return a / a.sum() - b / b.sum()


def turned_weights(table, centers, tracts, count, n, seed):
    """Gap weights for n turned maps, one matrix per comparison."""
    rng, rows = np.random.default_rng(seed), {p: [] for p in m.PRIMARY}
    for _ in range(n):
        race = labels_of(m.usable_rotation(table, centers, rng), tracts)
        for p in m.PRIMARY:
            rows[p].append(gap_weights(race, count, *p))
    return {p: np.array(r) for p, r in rows.items()}


# --- part 1: real errors, made-up maps ---------------------------------------

def detectable(needed):
    """Gap found 80% of the time, given the gap each map would have needed."""
    return float(np.quantile(needed, 0.8))


def real_error_limits(summary, calibrate, evaluate, level=m.LEVEL):
    """Critical size and 80%-power size for each quantity, plus both benchmarks at once."""
    out = {}
    for pair in m.PRIMARY:
        need = {}
        for k, mean in summary["mean"].items():
            crit = float(np.quantile(np.abs(calibrate[pair] @ mean), level))
            g = evaluate[pair] @ mean
            # Smallest added gap that clears the critical size, for either sign of the gap.
            need[k] = np.concatenate([crit - g, crit + g])
            out[f"{pair[0]} vs {pair[1]}: {k}"] = {
                "critical": crit, "false alarms": float((np.abs(g) > crit).mean()),
                "found 80%": detectable(need[k]),
                "power": {str(d): float((need[k] < d).mean()) for d in GAPS[1:]}}
        for k in summary["mean"]:
            if k.endswith(" vs sale"):
                model = k[: -len(" vs sale")]
                both = np.maximum(need[k], need[f"{model} vs assessed"])
                out[f"{pair[0]} vs {pair[1]}: {model}, both benchmarks"] = {
                    "found 80%": detectable(both),
                    "power": {str(d): float((both < d).mean()) for d in GAPS[1:]}}
    return out


# --- spatial model of tract errors -------------------------------------------

def distances(centers):
    xy = centers.to_numpy() * KM
    return np.sqrt(((xy[:, None] - xy[None]) ** 2).sum(axis=2))


def covariance(field, dist, count, sale_noise=True):
    cov = sum(v * np.exp(-dist / length) for v, length in zip(field["smooth"], field["length_km"]))
    cov[np.diag_indices_from(cov)] += field["own"] + (field["noise"] / count if sale_noise else 0)
    return cov


def fit_field(mean, count, noise, dist):
    """Maximum likelihood for tract means, without any group information.

    Four parts: two smooth ones with covariance v * exp(-distance / length), one for short and one
    for long distances, a separate part for each tract, and sale noise divided by the tract's sales.
    """
    from scipy.linalg import cho_factor, cho_solve
    from scipy.optimize import minimize
    one = np.ones(len(mean))

    def unpack(theta):
        a, b, own, near, far = np.exp(theta)
        return {"smooth": [float(a), float(b)], "length_km": [float(near), float(far)],
                "own": float(own), "noise": noise}

    def nll(theta):
        f = cho_factor(covariance(unpack(theta), dist, count), lower=True, check_finite=False)
        ci_one, ci_y = cho_solve(f, one), cho_solve(f, mean)
        r = mean - one * (one @ ci_y) / (one @ ci_one)
        return np.log(np.diag(f[0])).sum() + 0.5 * r @ cho_solve(f, r)

    v, small = np.var(mean), (-16, 3)
    starts = ([v / 2, v / 5, v / 4, 1.5, 10.0], [v / 2, v / 5, v / 4, 1.5, 30.0])
    best = min((minimize(nll, np.log(s), method="Nelder-Mead", options={"xatol": 0.03, "fatol": 0.05, "maxiter": 400},
                         bounds=[small, small, small, (np.log(0.3), np.log(200)), (np.log(0.3), np.log(200))])
                for s in starts), key=lambda r: r.fun)
    return unpack(best.x)


def model_limits(field, dist, count, weights):
    """Detectable gap implied by the spatial model, and what would shrink it."""
    def size(cov):
        return float(np.median(np.sqrt(np.einsum("ij,jk,ik->i", weights, cov, weights))) * (Z_CRIT + Z_POWER))
    now = size(covariance(field, dist, count))
    return {"found 80%": now, "with unlimited sales in the same tracts": size(covariance(field, dist, count, False)),
            "for a statement about these tracts only": size(np.diag(field["noise"] / count)),
            "three such counties": now / np.sqrt(3), "eight such counties": now / np.sqrt(8)}


# --- part 2: made-up errors, made-up maps ------------------------------------

def bootstrap_gaps(errors, race, count, cluster, focal, reference, n_boot, seed):
    """Resampled gaps, simulations by draws. Whole clusters resampled, as in avm_audit.compare."""
    use = np.isin(race, [focal, reference])
    idx = np.unique(cluster[use], return_inverse=True)[1]
    n = idx.max() + 1
    rng = np.random.default_rng(seed)
    w = np.array([np.bincount(rng.integers(0, n, n), minlength=n) for _ in range(n_boot)])[:, idx] * count[use]
    a, b = w * (race[use] == focal), w * (race[use] == reference)
    ok = (a.sum(axis=1) > 0) & (b.sum(axis=1) > 0)
    a, b = a[ok], b[ok]
    return errors[:, use] @ (a / a.sum(axis=1, keepdims=True) - b / b.sum(axis=1, keepdims=True)).T


def known_truth(args):
    """One made-up map: error rates of each method over many made-up sets of errors."""
    table, centers, summary, field, dist, n_fields, n_maps, n_boot, seed = args
    tracts, count = summary["tracts"], summary["count"]
    rng = np.random.default_rng(seed)
    base = m.usable_rotation(table, centers, rng)  # stands in for the real map
    race = labels_of(base, tracts)
    turned = turned_weights(base, centers, tracts, count, n_maps, seed + 1)
    root = np.linalg.cholesky(covariance(field, dist, count, False))
    smooth = rng.standard_normal((n_fields, len(tracts))) @ root.T
    errors = smooth + rng.standard_normal(smooth.shape) * np.sqrt(field["noise"] / count)
    alpha, rows = (1 - m.LEVEL) / 2, []
    for pair in m.PRIMARY:
        w = gap_weights(race, count, *pair)
        g = errors @ w
        lohi = {}
        for name, cluster in (("tract intervals", np.arange(len(tracts))), ("larger-area intervals", summary["area"])):
            draws = bootstrap_gaps(errors, race, count, cluster, *pair, n_boot, seed + 2)
            lohi[name] = np.quantile(draws, [alpha, 1 - alpha], axis=1)
        crit = np.quantile(np.abs(errors @ turned[pair].T), m.LEVEL, axis=1)
        lohi["turned maps"] = np.array([g - crit, g + crit])
        for name, (lo, hi) in lohi.items():
            local = smooth @ w
            rows.append({"pair": f"{pair[0]} vs {pair[1]}", "method": name,
                         "need": np.concatenate([-lo, hi]),
                         "false": float(((lo > 0) | (hi < 0)).mean()),
                         "covers": float(((lo <= local) & (local <= hi)).mean())})
    return rows


def summarize(results):
    out = {}
    flat = [r for rows in results for r in rows]
    for key in dict.fromkeys((r["pair"], r["method"]) for r in flat):
        rows = [r for r in flat if (r["pair"], r["method"]) == key]
        need, false = np.concatenate([r["need"] for r in rows]), [r["false"] for r in rows]
        out[f"{key[0]}: {key[1]}"] = {
            "false alarms": float(np.mean(false)), "se across maps": float(np.std(false, ddof=1) / len(rows) ** 0.5),
            "contains the gap in these tracts": float(np.mean([r["covers"] for r in rows])),
            "found 80%": detectable(need),
            "found, right direction": {str(d): float((need < d).mean()) for d in GAPS[1:]},
            "wrong direction at 0.02": float((need < -0.02).mean())}
    return out


# --- command line ------------------------------------------------------------

def simulate(test, preds, table, maps=1000, fake_maps=16, fields=300, fake_turns=300, n_boot=400, jobs=4, seed=0):
    summary = tract_summary(test, preds)
    centers = m.tract_centers(test).reindex(summary["tracts"])
    table = table.reindex(summary["tracts"])
    dist, count = distances(centers), summary["count"]
    out = {"sales": int(count.sum()), "tracts": len(count), "areas": int(summary["area"].max() + 1)}
    with ProcessPoolExecutor(jobs) as pool:
        half = [pool.submit(turned_weights, table, centers, summary["tracts"], count, maps, s)
                for s in (seed + 101, seed + 202)]
        fits = {k: pool.submit(fit_field, v, count, summary["noise"][k], dist) for k, v in summary["mean"].items()}
        calibrate, evaluate = (h.result() for h in half)
        fits = {k: f.result() for k, f in fits.items()}
        out["real errors"] = real_error_limits(summary, calibrate, evaluate)
        out["spatial model"] = {k: {**f, **{f"{p[0]} vs {p[1]}": model_limits(f, dist, count, evaluate[p][:200])
                                           for p in m.PRIMARY}} for k, f in fits.items()}
        out["known truth"] = {}
        for k in ("sale-assessed gap", "lightgbm vs sale"):
            if k in fits:
                work = [(table, centers, summary, fits[k], dist, fields, fake_turns, n_boot, seed + 1000 * (i + 1))
                        for i in range(fake_maps)]
                out["known truth"][k] = summarize(list(pool.map(known_truth, work)))
    return out


def show(r):
    print(f"{r['sales']:,} sales, {r['tracts']:,} tracts, {r['areas']} larger areas")
    print("\n== real errors, turned maps: size to stand out, size found 80% of the time, chance of finding 0.02/0.05/0.10")
    for k, v in r["real errors"].items():
        print(f"  {k:<48} {v.get('critical', np.nan):.3f}  {v['found 80%']:.3f}  "
              + " ".join(f"{x:.0%}" for x in v["power"].values()))
    print("\n== spatial model")
    for k, v in r["spatial model"].items():
        print(f"  {k:<22} smooth sds and lengths "
              + ", ".join(f"{s ** .5:.3f} at {n:.1f} km" for s, n in zip(v["smooth"], v["length_km"])) + f", tract sd "
              f"{v['own'] ** .5:.3f}, sale sd {v['noise'] ** .5:.3f}")
        for p in m.PRIMARY:
            print("     ", f"{p[0]} vs {p[1]}", {a: round(b, 3) for a, b in v[f"{p[0]} vs {p[1]}"].items()})
    for k, rows in r["known truth"].items():
        print(f"\n== known truth, errors like {k}")
        for name, v in rows.items():
            print(f"  {name:<42} false {v['false alarms']:.1%} (se {v['se across maps']:.1%})  covers local "
                  f"{v['contains the gap in these tracts']:.1%}  80% at {v['found 80%']:.3f}  power "
                  + " ".join(f"{x:.0%}" for x in v["found, right direction"].values())
                  + f"  wrong way at 0.02 {v['wrong direction at 0.02']:.0%}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("data")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", help="write results as JSON")
    a = ap.parse_args(argv)
    raw = m.load(a.data)
    features = m.feature_names(raw.columns)
    d, _ = m.prepare(raw)
    train, test = (d[d.year.isin(y)] for y in m.PERIODS["development"])
    preds = {k: f(train, test, features) for k, f in m.MODELS.items()}
    table = m.tract_table(test, pd.read_csv(m.RACE, dtype={"geoid": str}))
    result = simulate(test, preds, table, jobs=a.jobs, seed=a.seed)
    show(result)
    if a.out:
        with open(a.out, "x") as f:
            json.dump(result, f, indent=1)


if __name__ == "__main__":
    main()
