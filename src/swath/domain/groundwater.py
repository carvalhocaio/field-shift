"""Whether the groundwater under the region is falling, from GLDAS + GRACE.

This is context for irrigation, not a score: the cell is ~28 km wide and the
GRACE signal behind it ~300 km, so it says what the aquifer of the region is
doing, not what a given well will give.
"""

import math
from collections import defaultdict
from datetime import date
from statistics import fmean, linear_regression
from typing import Literal

from pydantic import BaseModel

SOURCE = (
    "GLDAS 2.2 com assimilação do GRACE/GRACE-FO "
    "(grade de 0,25°, ~28 km; o GRACE enxerga blocos de ~300 km)"
)
MIN_DAYS_PER_YEAR = 330
MIN_YEARS = 8
T_SIGNIFICANT = 2.0
"""|slope / standard error| above this calls the trend a fall or a rise."""

Direction = Literal["queda", "estavel", "alta"]


class GroundwaterTrend(BaseModel):
    source: str = SOURCE
    first_year: int
    last_year: int
    trend_mm_per_year: float
    """Least-squares slope of the yearly means, in mm of water per year."""
    change_mm: float
    """The slope over the whole period: first year to last."""
    direction: Direction
    early_mean_mm: float
    recent_mean_mm: float
    """Mean storage of the first and the second half of the years."""
    seasonal_range_mm: float
    """Mean yearly swing between the wet-season peak and the dry-season low,
    to size the trend against what the aquifer moves every year."""
    lowest_year: int
    """The year with the lowest mean storage."""


def summarize_groundwater(storage: dict[date, float]) -> GroundwaterTrend | None:
    by_year: dict[int, list[float]] = defaultdict(list)
    for day, value in storage.items():
        by_year[day.year].append(value)
    years = sorted(y for y, v in by_year.items() if len(v) >= MIN_DAYS_PER_YEAR)
    if len(years) < MIN_YEARS:
        return None
    means = [fmean(by_year[y]) for y in years]
    fit = linear_regression(years, means)
    half = len(years) // 2
    return GroundwaterTrend(
        first_year=years[0],
        last_year=years[-1],
        trend_mm_per_year=round(fit.slope, 1),
        change_mm=round(fit.slope * (years[-1] - years[0]), 0),
        direction=_direction(years, means, fit.slope, fit.intercept),
        early_mean_mm=round(fmean(means[:half]), 0),
        recent_mean_mm=round(fmean(means[half:]), 0),
        seasonal_range_mm=round(
            fmean(max(by_year[y]) - min(by_year[y]) for y in years), 0
        ),
        lowest_year=years[means.index(min(means))],
    )


def _direction(
    years: list[int], means: list[float], slope: float, intercept: float
) -> Direction:
    x_mean = fmean(years)
    residuals = [m - (intercept + slope * y) for y, m in zip(years, means, strict=True)]
    variance = sum(r * r for r in residuals) / (len(years) - 2)
    spread = sum((y - x_mean) ** 2 for y in years)
    error = math.sqrt(variance / spread)
    if error == 0 or abs(slope / error) >= T_SIGNIFICANT:
        if slope < 0:
            return "queda"
        if slope > 0:
            return "alta"
    return "estavel"
