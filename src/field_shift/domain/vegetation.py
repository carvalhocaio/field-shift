"""MODIS NDVI turned into the field's observed green and bare periods."""

from collections import defaultdict
from datetime import date
from statistics import fmean

from pydantic import BaseModel

LOW_COVER_NDVI = 0.45
"""Below this, a 250 m Cerrado crop pixel is mostly straw or bare soil."""
CROPLAND_PEAK_NDVI = 0.6
CROPLAND_AMPLITUDE_NDVI = 0.25
"""An annual crop greens up (peak) and dries down (amplitude) every year; a
city never greens and a forest never dries."""


class NdviObservation(BaseModel):
    day: date
    ndvi: float


MODIS_PIXEL_HA = 231.656358**2 / 10_000
"""Area of one MOD13Q1 "250 m" pixel (231.66 m on the sinusoidal grid): 5.4 ha."""


class VegetationSummary(BaseModel):
    first_date: date
    last_date: date
    observations: int
    monthly_ndvi: dict[int, float]
    low_cover_months: list[int]
    """Months whose mean NDVI is below LOW_COVER_NDVI: the field looks bare."""
    peak_month: int
    pixels: int = 1
    """MODIS 250 m pixels averaged: those inside the field boundary, or 1."""
    pixels_not_cropland: int = 0
    """Pixels inside the boundary without an annual-crop cycle (reserve, yard)."""
    area_ha: float | None = None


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


def looks_like_cropland(vegetation: VegetationSummary) -> bool:
    values = vegetation.monthly_ndvi.values()
    return (
        max(values) >= CROPLAND_PEAK_NDVI
        and max(values) - min(values) >= CROPLAND_AMPLITUDE_NDVI
    )


def summarize_field(
    pixels: list[list[NdviObservation]], area_ha: float | None = None
) -> VegetationSummary:
    """Averages the pixels inside a field, date by date, and counts the ones
    that do not behave like an annual crop."""
    pixels = [p for p in pixels if p]
    if not pixels:
        raise ValueError("no NDVI observations to summarize")
    by_day: dict[date, list[float]] = defaultdict(list)
    for series in pixels:
        for obs in series:
            by_day[obs.day].append(obs.ndvi)
    mean = [NdviObservation(day=d, ndvi=fmean(v)) for d, v in sorted(by_day.items())]
    summary = summarize_vegetation(mean)
    not_cropland = sum(
        not looks_like_cropland(summarize_vegetation(series)) for series in pixels
    )
    return summary.model_copy(
        update={
            "pixels": len(pixels),
            "pixels_not_cropland": not_cropland,
            "area_ha": round(area_ha, 1) if area_ha is not None else None,
        }
    )
