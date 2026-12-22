"""Diagnostics for disparity estimates that depend on a contested benchmark.

``bsr.sensitivity``
    Per-benchmark disparities with intervals, their range, and the direction
    they jointly support. The Benchmark Sensitivity Ratio is a secondary figure.

``bsr.coverage``
    Subgroup coverage of conformal intervals, split into shift, model error and
    sale noise. Uses sale price as its reference, so it is not benchmark-free.
"""

from .coverage import (
    CoverageReport,
    conformal_halfwidth,
    coverage_audit,
    coverage_by_group,
    repeat_sales_noise_sd,
)
from .sensitivity import (
    SensitivityReport,
    benchmark_sensitivity_ratio,
    disparity,
    sensitivity_report,
)

__version__ = "0.2.0"

__all__ = [
    "disparity",
    "benchmark_sensitivity_ratio",
    "sensitivity_report",
    "SensitivityReport",
    "conformal_halfwidth",
    "coverage_by_group",
    "coverage_audit",
    "repeat_sales_noise_sd",
    "CoverageReport",
]
