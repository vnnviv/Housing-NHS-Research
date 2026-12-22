"""How much does a measured disparity depend on the benchmark?

When no ground truth exists -- as with home values, where every candidate
benchmark (sale price, assessed value, a repeat-sales index) is contested -- the
same predictions can yield disparity estimates that differ in size and even in
sign. This module reports that dependence.

Lead with, in this order:

1. every per-benchmark estimate ``D(b)`` with its interval;
2. the range ``max_b D(b) - min_b D(b)``, in the units of the disparity;
3. the envelope, the union of the per-benchmark intervals;
4. the direction, stated only when every interval excludes zero on the same side.

The Benchmark Sensitivity Ratio, ``max_b |D(b)| / min_b |D(b)|``, is a secondary
descriptor. It is not a robustness measure: it diverges as any single estimate
approaches zero, so an accurate model can score worse than a biased one, and it
is not monotonic in the size of a real bias (``examples/stress_test.py``). With
intervals available it is reported only when every estimate is distinguishable from
zero.

With log errors the difference between two benchmarks' estimates does not depend
on the model: the prediction cancels, leaving the group gap in ``log(b2 / b1)``.
The range is therefore a property of the benchmarks and the sample. It is the
smallest disparity an audit using that class can resolve, not a score for a model.

None of this says which benchmark is right. Benchmarks can agree and all be
wrong, and they can disagree because one of them is bad.

The ratio follows the Leakage Inflation Ratio (Chan, Husain & Si), which applies
the same idea to train/test split regimes in time-series forecasting.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
from typing import Mapping

import numpy as np

__all__ = ["disparity", "benchmark_sensitivity_ratio", "sensitivity_report", "SensitivityReport"]


def disparity(measure, group, focal=1, reference=0):
    """Mean difference in ``measure`` between the focal and reference groups.

    Parameters
    ----------
    measure : array_like
        Per-observation error measure, e.g. ``log(pred) - log(sale_price)``.
        Prefer logs: the mean of ``pred / sale_price - 1`` is pushed upward by
        noise in ``sale_price``, so unequal noise alone creates a disparity.
    group : array_like
        Group label per observation.
    focal, reference : hashable
        Which group values to contrast. Result is ``mean(focal) - mean(reference)``.

    Returns
    -------
    float
    """
    measure = np.asarray(measure, dtype=float)
    group = np.asarray(group)
    f = measure[group == focal]
    r = measure[group == reference]
    if f.size == 0 or r.size == 0:
        raise ValueError(f"empty group: focal n={f.size}, reference n={r.size}")
    return float(f.mean() - r.mean())


def benchmark_sensitivity_ratio(estimates, tol=1e-12):
    """Ratio of the largest to smallest absolute disparity estimate.

    Parameters
    ----------
    estimates : sequence of float
        One disparity estimate per benchmark.
    tol : float
        Estimates with absolute value at or below ``tol`` are excluded from the
        denominator; a benchmark that yields exactly zero would otherwise send
        BSR to infinity and tell you nothing you did not already know.

    Returns
    -------
    float
        ``inf`` if every estimate is within ``tol`` of zero is *not* returned --
        that case yields ``nan``, since no ratio is meaningful.
    """
    vals = np.abs(np.asarray(list(estimates), dtype=float))
    nz = vals[vals > tol]
    if nz.size == 0:
        return float("nan")
    return float(nz.max() / nz.min())


@dataclass
class SensitivityReport:
    """Result of :func:`sensitivity_report`.

    Interval fields are empty when the report was built with ``n_boot=0``.
    """

    estimates: dict = field(default_factory=dict)
    bsr: float = float("nan")
    sign_flip: bool = False
    lo: float = float("nan")
    hi: float = float("nan")
    intervals: dict = field(default_factory=dict)
    contrasts: dict = field(default_factory=dict)
    level: float = 0.95

    @property
    def range(self) -> float:
        """Largest minus smallest signed estimate, in the units of the disparity."""
        return self.hi - self.lo

    @property
    def envelope(self) -> tuple:
        """Union of the per-benchmark intervals.

        If at least one benchmark in the class is valid, this covers the
        disparity it identifies at ``level`` or better, without saying which
        benchmark that is. If none is valid it covers nothing in particular.
        """
        if not self.intervals:
            return (float("nan"), float("nan"))
        return (
            min(lo for lo, _ in self.intervals.values()),
            max(hi for _, hi in self.intervals.values()),
        )

    @property
    def direction(self) -> str:
        """What the class supports about the sign of the disparity.

        ``"positive"`` / ``"negative"``: every interval is on that side of zero.
        ``"conflict"``: one interval is wholly above zero and another wholly below.
        ``"inconclusive"``: anything else.
        ``"not assessed"``: no intervals were computed.
        """
        if not self.intervals:
            return "not assessed"
        above = [lo > 0 for lo, _ in self.intervals.values()]
        below = [hi < 0 for _, hi in self.intervals.values()]
        if all(above):
            return "positive"
        if all(below):
            return "negative"
        if any(above) and any(below):
            return "conflict"
        return "inconclusive"

    def __str__(self) -> str:
        width = max([len(k) for k in self.estimates] + [len("direction")])
        lines = []
        for k, v in self.estimates.items():
            ci = self.intervals.get(k)
            lines.append(f"  {k:<{width}}  {v:+.4f}" + (f"  [{ci[0]:+.4f}, {ci[1]:+.4f}]" if ci else ""))
        lines.append("  " + "-" * (width + 10))
        lines.append(f"  {'range':<{width}}  {self.range:.4f}  ({self.lo:+.4f} to {self.hi:+.4f})")
        if self.intervals:
            lo, hi = self.envelope
            lines.append(f"  {'envelope':<{width}}  [{lo:+.4f}, {hi:+.4f}]")
            for (a, b), (lo, hi) in self.contrasts.items():
                diff = self.estimates[a] - self.estimates[b]
                lines.append(f"  difference, {a} minus {b}: {diff:+.4f}  [{lo:+.4f}, {hi:+.4f}]")
        lines.append(f"  {'direction':<{width}}  {self.direction}")
        bsr = "undefined (an estimate is not distinguishable from zero)" if np.isnan(self.bsr) else f"{self.bsr:.2f}"
        lines.append(f"  {'BSR':<{width}}  {bsr}")
        return "\n".join(lines)


def _bootstrap_disparities(measures, group, focal, reference, cluster, n_boot, seed):
    """Bootstrap draws of every disparity, resampling clusters jointly.

    The same resampled clusters are used for all benchmarks, so differences
    between benchmarks keep their covariance. Returns ``(n_boot, n_benchmarks)``.
    """
    group = np.asarray(group)
    n = group.size
    if cluster is None:
        idx, n_clusters = np.arange(n), n
    else:
        cluster = np.asarray(cluster)
        if cluster.shape != group.shape:
            raise ValueError("cluster must have one label per observation")
        labels, idx = np.unique(cluster, return_inverse=True)
        n_clusters = labels.size
    if n_clusters < 2:
        raise ValueError("need at least two clusters to bootstrap")

    # Per-cluster sums, so each draw is a weighted sum rather than a re-index.
    def totals(value):
        mask = group == value
        count = np.bincount(idx[mask], minlength=n_clusters).astype(float)
        sums = np.column_stack(
            [np.bincount(idx[mask], weights=m[mask], minlength=n_clusters) for m in measures]
        )
        return count, sums

    n_f, s_f = totals(focal)
    n_r, s_r = totals(reference)
    rng = np.random.default_rng(seed)
    draws = np.empty((n_boot, len(measures)))
    for i in range(n_boot):
        w = np.bincount(rng.integers(0, n_clusters, n_clusters), minlength=n_clusters).astype(float)
        cf, cr = w @ n_f, w @ n_r
        if cf == 0 or cr == 0:
            raise ValueError("a bootstrap draw had an empty group: too few clusters per group")
        draws[i] = (w @ s_f) / cf - (w @ s_r) / cr
    return draws


def sensitivity_report(
    benchmarks: Mapping[str, np.ndarray],
    group,
    focal=1,
    reference=0,
    *,
    cluster=None,
    n_boot=0,
    level=0.95,
    seed=0,
):
    """Per-benchmark disparities, their range, and (optionally) intervals.

    Parameters
    ----------
    benchmarks : mapping of str to array_like
        Name -> per-observation error measure under that benchmark. Include only
        reference standards that are not transformations of one another.
    group, focal, reference
        Passed through to :func:`disparity`.
    cluster : array_like, optional
        Cluster label per observation (e.g. census tract). Whole clusters are
        resampled. Without it observations are treated as independent, which is
        too optimistic for homes that share a neighborhood.
    n_boot : int
        Bootstrap draws. ``0`` gives point estimates only; use 1000 or more for
        anything reported.
    level : float
        Interval level. Intervals are percentile, each at this level, with no
        multiplicity correction. They hold the predictions fixed, so they do not
        include uncertainty from refitting the model.
    seed : int
        Bootstrap seed.

    Returns
    -------
    SensitivityReport
    """
    if not benchmarks:
        raise ValueError("need at least one benchmark")
    if not 0 < level < 1:
        raise ValueError("level must be between 0 and 1")
    if n_boot < 0:
        raise ValueError("n_boot must be non-negative")
    names = list(benchmarks)
    measures = [np.asarray(benchmarks[k], dtype=float) for k in names]
    ests = {k: disparity(m, group, focal, reference) for k, m in zip(names, measures)}
    vals = np.array(list(ests.values()), dtype=float)
    bsr = benchmark_sensitivity_ratio(vals)

    intervals, contrasts = {}, {}
    if n_boot:
        draws = _bootstrap_disparities(measures, group, focal, reference, cluster, n_boot, seed)
        q = [(1 - level) / 2, (1 + level) / 2]

        def interval(x):
            lo, hi = np.quantile(x, q)
            return (float(lo), float(hi))

        intervals = {k: interval(draws[:, j]) for j, k in enumerate(names)}
        contrasts = {
            (names[a], names[b]): interval(draws[:, a] - draws[:, b])
            for a, b in combinations(range(len(names)), 2)
        }
        if any(lo <= 0 <= hi for lo, hi in intervals.values()):
            bsr = float("nan")

    return SensitivityReport(
        estimates=ests,
        bsr=bsr,
        sign_flip=bool(vals.min() < 0 < vals.max()),
        lo=float(vals.min()),
        hi=float(vals.max()),
        intervals=intervals,
        contrasts=contrasts,
        level=level,
    )
