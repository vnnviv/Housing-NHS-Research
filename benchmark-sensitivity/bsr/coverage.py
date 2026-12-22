"""Subgroup coverage auditing via split conformal prediction.

The audit asks whether calibrated prediction intervals contain the prices at
which homes sold, at the advertised rate, within each subgroup. Split conformal
guarantees only *marginal* coverage under exchangeability, so subgroups can
differ.

**A coverage gap is not, by itself, evidence that the model failed.** The
interval has one width for everyone, so a group whose sale prices are noisier is
undercovered even by a model that predicts true value perfectly. Undercoverage
has three possible sources:

* shift: predictions are systematically high or low for the group;
* model error: predictions scatter around the truth more in that group;
* sale noise: prices scatter around value more in that group, whatever the model.

Sale prices alone separate the first from the other two, and no further. Splitting
model error from sale noise needs an outside estimate of the noise, for example
from repeat sales (:func:`repeat_sales_noise_sd`).

The audit is also not benchmark-free. It uses sale price as its reference, and
sale prices may themselves carry bias. It avoids assuming that a sale price
*equals* true value; it does not avoid choosing a benchmark.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from math import erf, sqrt

import numpy as np

__all__ = [
    "conformal_halfwidth",
    "coverage_by_group",
    "coverage_audit",
    "repeat_sales_noise_sd",
    "CoverageReport",
]


def conformal_halfwidth(y_cal, pred_cal, alpha=0.10):
    """Split-conformal interval half-width from calibration residuals.

    Uses the finite-sample corrected quantile level ``ceil((n+1)(1-alpha))/n``,
    which is what delivers the marginal coverage guarantee rather than the naive
    empirical quantile.

    Parameters
    ----------
    y_cal, pred_cal : array_like
        Calibration outcomes and predictions, on whatever scale the intervals
        should be symmetric in. For prices, pass logs.
    alpha : float
        Miscoverage rate; ``alpha=0.10`` targets 90% coverage.

    Returns
    -------
    float
    """
    y_cal = np.asarray(y_cal, dtype=float)
    pred_cal = np.asarray(pred_cal, dtype=float)
    resid = np.abs(y_cal - pred_cal)
    n = resid.size
    if n == 0:
        raise ValueError("empty calibration set")
    level = min(1.0, np.ceil((n + 1) * (1 - alpha)) / n)
    return float(np.quantile(resid, level, method="higher"))


def coverage_by_group(y, pred, halfwidth, group):
    """Empirical coverage of the symmetric interval, overall and per group.

    Returns
    -------
    dict
        ``{"marginal": float, <group value>: float, ...}``
    """
    y = np.asarray(y, dtype=float)
    pred = np.asarray(pred, dtype=float)
    group = np.asarray(group)
    covered = np.abs(y - pred) <= halfwidth
    out = {"marginal": float(covered.mean())}
    for g in np.unique(group):
        out[g] = float(covered[group == g].mean())
    return out


def repeat_sales_noise_sd(log_price_change, years_between):
    """Estimate the sd of per-sale noise from homes that sold twice.

    Two sales of one home share its fixed value, so the change between them is
    market growth, home-specific drift, and the noise in two sales. Drift
    accumulates with time and noise does not, so regressing squared changes on
    the gap gives an intercept of twice the noise variance (the second stage of
    the Case-Shiller repeat-sales method).

    Run it separately by group. Assumes noise is independent between the two
    sales. Resold homes are not a random sample: renovated flips inflate the
    estimate and should be excluded first.

    Parameters
    ----------
    log_price_change : array_like
        Log price change with market growth already removed.
    years_between : array_like
        Time between the two sales. Must vary.

    Returns
    -------
    float
        Noise sd in log points; ``0.0`` if the intercept is negative, which
        means the data do not identify the noise.
    """
    d = np.asarray(log_price_change, dtype=float)
    t = np.asarray(years_between, dtype=float)
    if d.shape != t.shape or d.size < 3:
        raise ValueError("need at least three pairs, one gap per change")
    if np.ptp(t) == 0:
        raise ValueError("years_between must vary to separate noise from drift")
    _, intercept = np.polyfit(t, d**2, 1)
    return float(np.sqrt(max(0.0, intercept) / 2))


@dataclass
class CoverageReport:
    """Result of :func:`coverage_audit`. Dicts are keyed by group value.

    ``shift`` is the mean of outcome minus prediction. ``recentered`` is coverage
    after removing that shift. ``model_sd`` and ``noise_only`` are filled only
    when ``noise_sd`` was supplied.
    """

    target: float = 0.90
    halfwidth: float = float("nan")
    coverage: dict = field(default_factory=dict)
    shift: dict = field(default_factory=dict)
    residual_sd: dict = field(default_factory=dict)
    recentered: dict = field(default_factory=dict)
    noise_sd: dict = field(default_factory=dict)
    model_sd: dict = field(default_factory=dict)
    noise_only: dict = field(default_factory=dict)

    @property
    def gaps(self) -> dict:
        """Signed shortfall from target per group; negative means undercoverage."""
        return {g: c - self.target for g, c in self.coverage.items() if g != "marginal"}

    @property
    def worst_gap(self) -> float:
        g = self.gaps
        return min(g.values()) if g else float("nan")

    @property
    def spread(self) -> float:
        """Largest minus smallest subgroup coverage. Not evidence of cause."""
        g = [c for k, c in self.coverage.items() if k != "marginal"]
        return float(max(g) - min(g)) if g else float("nan")

    def __str__(self) -> str:
        keys = [k for k in self.coverage if k != "marginal"]
        width = max([len(str(k)) for k in keys] + [len("marginal")])
        lines = [f"  target coverage: {self.target:.0%}   half-width: {self.halfwidth:.3f}"]
        lines.append(f"  {'marginal':<{width}}  {self.coverage.get('marginal', float('nan')):.1%}")
        for k in keys:
            line = f"  {str(k):<{width}}  {self.coverage[k]:.1%}"
            if k in self.shift:
                line += f"   shift {self.shift[k]:+.3f}   recentered {self.recentered[k]:.1%}"
            if k in self.model_sd:
                line += f"   noise alone {self.noise_only[k]:.1%}   model error sd {self.model_sd[k]:.3f}"
            lines.append(line)
        lines.append(f"  subgroup spread: {self.spread:.1%}")
        if not self.model_sd:
            lines.append("  cause not identified: no sale-noise estimate supplied")
        return "\n".join(lines)


def coverage_audit(y_cal, pred_cal, y_test, pred_test, group_test, alpha=0.10, noise_sd=None):
    """Calibrate on one split, then audit subgroup coverage on another.

    Parameters
    ----------
    y_cal, pred_cal : array_like
        Calibration split. Must not overlap the test split.
    y_test, pred_test, group_test : array_like
        Evaluation split and its group labels.
    alpha : float
        Miscoverage rate.
    noise_sd : mapping, optional
        Outside estimate of the sd of sale noise for every group, on the same
        scale as ``y``. Fills two fields. ``noise_only`` is the coverage a
        perfect model would get at this half-width, assuming normal noise.
        ``model_sd`` is the residual sd left after removing the noise variance,
        assuming noise is independent of model error; compare it, not coverage,
        across groups. It excludes the shift, so read it beside ``shift``. It is
        NaN when the supplied noise exceeds the residual sd by over 10%.

    Returns
    -------
    CoverageReport
    """
    q = conformal_halfwidth(y_cal, pred_cal, alpha=alpha)
    group = np.asarray(group_test)
    resid = np.asarray(y_test, dtype=float) - np.asarray(pred_test, dtype=float)
    groups = np.unique(group)
    if noise_sd is not None:
        missing = [g for g in groups if g not in noise_sd]
        if missing:
            raise ValueError(f"noise_sd is missing groups: {missing}")

    report = CoverageReport(
        target=1 - alpha,
        halfwidth=q,
        coverage=coverage_by_group(y_test, pred_test, q, group),
    )
    for g in groups:
        r = resid[group == g]
        report.shift[g] = float(r.mean())
        report.residual_sd[g] = float(r.std())
        report.recentered[g] = float((np.abs(r - r.mean()) <= q).mean())
        if noise_sd is not None:
            s = float(noise_sd[g])
            if s < 0:
                raise ValueError("noise_sd must be non-negative")
            report.noise_sd[g] = s
            report.noise_only[g] = erf(q / (s * sqrt(2))) if s > 0 else 1.0
            # Noise clearly above the total residual spread means the noise estimate
            # is wrong. Report that, not a model error of zero.
            if s > 1.1 * report.residual_sd[g]:
                report.model_sd[g] = float("nan")
            else:
                report.model_sd[g] = sqrt(max(0.0, float(r.var()) - s**2))
    return report
