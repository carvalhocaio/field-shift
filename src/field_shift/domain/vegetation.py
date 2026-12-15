"""MODIS NDVI turned into the field's observed green and bare periods."""

from collections import defaultdict
from datetime import date
from statistics import fmean

from pydantic import BaseModel

LOW_COVER_NDVI = 0.45
"""Below this, a 250 m Cerrado crop pixel is mostly straw or bare soil."""


class NdviObservation(BaseModel):
    day: date
    ndvi: float


class VegetationSummary(BaseModel):
    first_date: date
    last_date: date
    observations: int
    monthly_ndvi: dict[int, float]
    low_cover_months: list[int]
    """Months whose mean NDVI is below LOW_COVER_NDVI: the field looks bare."""
    peak_month: int


def summarize_vegetation(observations: list[NdviObservation]) -> VegetationSummary:
    if not observations:
        raise ValueError("no NDVI observations to summarize")
    by_month: dict[int, list[float]] = defaultdict(list)
    for obs in observations:
        by_month[obs.day.month].append(obs.ndvi)
    monthly = {m: round(fmean(v), 2) for m, v in sorted(by_month.items())}
    days = sorted(o.day for o in observations)
    return VegetationSummary(
        first_date=days[0],
        last_date=days[-1],
        observations=len(observations),
        monthly_ndvi=monthly,
        low_cover_months=[m for m, v in monthly.items() if v < LOW_COVER_NDVI],
        peak_month=max(monthly, key=monthly.__getitem__),
    )
