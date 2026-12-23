"""Weak patches inside a field, from 30 m HLS NDVI.

When the crop is at full canopy, a part of the field that stays less green
than the rest, scene after scene, points to something on the ground: compaction,
a sandier strip, nematodes, poor drainage, a planting failure. The satellite
cannot say which; it says where to walk first.
"""

import math
from collections import defaultdict
from statistics import fmean, median
from typing import Any

from pydantic import BaseModel

from swath.data.hls import FieldScenes

SOURCE = "HLS v2.0 (Landsat 8/9 + Sentinel-2, pixels de 30 m)"
PIXEL_HA = 0.09
CLEAR_SHARE = 0.7
"""A scene counts only if at least this share of the field is cloud-free."""
GREEN_NDVI = 0.6
"""Field median NDVI from which the crop is taken as closed canopy."""
MIN_GREEN_SCENES = 2
WEAK_DROP = 0.10
"""A pixel is weak if its green-season NDVI is this far below the field's."""
SCATTERED = 0.3
"""Weak pixels whose centre sits within this share of the field's radius
from the field's centre are spread out, not in one side."""

_COMPASS = (
    "leste",
    "nordeste",
    "norte",
    "noroeste",
    "oeste",
    "sudoeste",
    "sul",
    "sudeste",
)


class FieldPatches(BaseModel):
    source: str = SOURCE
    year: int
    pixels: int
    area_ha: float
    clear_scenes: int
    green_scenes: int
    """Clear scenes with the crop at closed canopy: what the patches use."""
    green_months: list[int]
    monthly_ndvi: dict[int, float]
    """Month -> field median NDVI averaged over the clear scenes of the month."""
    field_ndvi: float | None
    """Median over the pixels of each pixel's green-season NDVI."""
    weak_pixels: int | None
    weak_ha: float | None
    weak_share: float | None
    weak_ndvi: float | None
    """Mean green-season NDVI of the weak pixels."""
    weak_where: str | None
    """Side of the field holding the weak pixels, or "espalhadas pelo talhão"."""
    weak_clustered_share: float | None
    """Share of weak pixels with at least two weak neighbours: one patch
    rather than scattered dots."""


def _clear(values: list[float | None]) -> list[float]:
    return [v for v in values if v is not None]


def _where(weak: list[tuple[float, float]], pixels: list[tuple[float, float]]) -> str:
    cx, cy = fmean(x for x, _ in pixels), fmean(y for _, y in pixels)
    radius = math.sqrt(fmean((x - cx) ** 2 + (y - cy) ** 2 for x, y in pixels))
    dx = fmean(x for x, _ in weak) - cx
    dy = fmean(y for _, y in weak) - cy
    if math.hypot(dx, dy) < SCATTERED * radius:
        return "espalhadas pelo talhão"
    sector = round(math.degrees(math.atan2(dy, dx)) / 45) % 8
    return _COMPASS[sector]


def _clustered(weak: list[tuple[float, float]], step: float) -> float:
    cells = {(math.floor(x / step), math.floor(y / step)) for x, y in weak}
    neighbours = [
        sum(
            (i + di, j + dj) in cells
            for di in (-1, 0, 1)
            for dj in (-1, 0, 1)
            if (di, dj) != (0, 0)
        )
        for i, j in cells
    ]
    return sum(n >= 2 for n in neighbours) / len(cells)


def summarize_patches(field: FieldScenes, year: int) -> FieldPatches | None:
    count = len(field.pixels)
    if count == 0:
        return None
    clear = [s for s in field.scenes if len(_clear(s.ndvi)) >= CLEAR_SHARE * count]
    if not clear:
        return None
    by_month: dict[int, list[float]] = defaultdict(list)
    for scene in clear:
        by_month[scene.day.month].append(median(_clear(scene.ndvi)))
    green = [s for s in clear if median(_clear(s.ndvi)) >= GREEN_NDVI]
    base = FieldPatches(
        year=year,
        pixels=count,
        area_ha=round(count * PIXEL_HA, 1),
        clear_scenes=len(clear),
        green_scenes=len(green),
        green_months=sorted({s.day.month for s in green}),
        monthly_ndvi={m: round(fmean(v), 2) for m, v in sorted(by_month.items())},
        field_ndvi=None,
        weak_pixels=None,
        weak_ha=None,
        weak_share=None,
        weak_ndvi=None,
        weak_where=None,
        weak_clustered_share=None,
    )
    if len(green) < MIN_GREEN_SCENES:
        return base
    per_pixel = []
    for i in range(count):
        seen = _clear([s.ndvi[i] for s in green])
        per_pixel.append(median(seen) if seen else None)
    known = [(i, v) for i, v in enumerate(per_pixel) if v is not None]
    field_ndvi = median(v for _, v in known)
    weak = [i for i, v in known if v <= field_ndvi - WEAK_DROP]
    update: dict[str, Any] = {
        "field_ndvi": round(field_ndvi, 2),
        "weak_pixels": len(weak),
        "weak_ha": round(len(weak) * PIXEL_HA, 1),
        "weak_share": round(len(weak) / count, 3),
    }
    if weak:
        weak_xy = [field.pixels[i] for i in weak]
        weak_vals = [v for i in weak if (v := per_pixel[i]) is not None]
        step = math.sqrt(PIXEL_HA * 10_000)
        update |= {
            "weak_ndvi": round(fmean(weak_vals), 2),
            "weak_where": _where(weak_xy, field.pixels),
            "weak_clustered_share": round(_clustered(weak_xy, step), 2),
        }
    return base.model_copy(update=update)
