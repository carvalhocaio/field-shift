"""Water the soil holds for the second crop, from SMAP root-zone moisture."""

from collections import defaultdict
from statistics import fmean

from pydantic import BaseModel

from field_shift.data.smap import SoilMoistureSeries

ROOT_ZONE_MM = 1000.0
"""SMAP L4 root zone is 0-100 cm: volumetric water times this is depth in mm."""
READILY_AVAILABLE_FRACTION = 0.5
"""FAO-56 p: share of the water above wilting point a crop such as maize or
sorghum takes up before it starts to suffer."""


class SoilWater(BaseModel):
    source: str = "SMAP L4 (zona radicular 0-100 cm, grade de 9 km)"
    first_year: int
    last_year: int
    wilting_point_m3_m3: float
    readily_available_mm: dict[int, float]
    """Month -> mean readily available water (mm) over the years."""
    driest_year_mm: dict[int, float]
    """Month -> the lowest yearly mean: what a dry year leaves."""


def readily_available_mm(rootzone_m3_m3: float, wilting_point_m3_m3: float) -> float:
    above_wilting = max(0.0, rootzone_m3_m3 - wilting_point_m3_m3)
    return READILY_AVAILABLE_FRACTION * above_wilting * ROOT_ZONE_MM


def summarize_soil(series: SoilMoistureSeries) -> SoilWater | None:
    if not series.samples:
        return None
    per_year_month: dict[tuple[int, int], list[float]] = defaultdict(list)
    for sample in series.samples:
        per_year_month[(sample.day.year, sample.day.month)].append(
            readily_available_mm(sample.rootzone_m3_m3, series.wilting_point_m3_m3)
        )
    by_month: dict[int, list[float]] = defaultdict(list)
    for (_, month), values in per_year_month.items():
        by_month[month].append(fmean(values))
    years = sorted({y for y, _ in per_year_month})
    return SoilWater(
        first_year=years[0],
        last_year=years[-1],
        wilting_point_m3_m3=series.wilting_point_m3_m3,
        readily_available_mm={
            m: round(fmean(v), 0) for m, v in sorted(by_month.items())
        },
        driest_year_mm={m: round(min(v), 0) for m, v in sorted(by_month.items())},
    )
