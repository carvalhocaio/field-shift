"""MOD13Q1 NDVI (250 m, 16-day) through the ORNL DAAC MODIS web service."""

import asyncio
import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date

from field_shift.data.http import JsonClient
from field_shift.domain.field import (
    LatLon,
    centroid,
    contains,
    half_extent_km,
    sinusoidal_to_latlon,
)
from field_shift.domain.vegetation import NdviObservation

MODIS_API = "https://modis.ornl.gov/rst/api/v1/MOD13Q1"
NDVI_BAND = "250m_16_days_NDVI"
SCALE = 0.0001
FILL_VALUE = -3000
DATES_PER_REQUEST = 5
"""The service caps a subset at 10 dates and times out well before that."""
CONCURRENCY = 4
MAX_HALF_KM = 10
"""Largest grid we ask for (21 x 21 km): bigger areas are farms, not fields."""


async def fetch_ndvi(
    client: JsonClient, latitude: float, longitude: float, since: date
) -> list[NdviObservation]:
    """NDVI of the single pixel at the point."""
    (pixel,) = await _fetch_grid(client, latitude, longitude, since, 0, 0)
    return pixel.observations


async def fetch_field_ndvi(
    client: JsonClient,
    boundary: Sequence[LatLon],
    since: date,
) -> list[list[NdviObservation]]:
    """NDVI of every 250 m pixel whose centre lies inside the field boundary
    (the pixel at the centroid, if the field is smaller than one pixel)."""
    lat, lon = centroid(boundary)
    north_south, east_west = half_extent_km(boundary, (lat, lon))
    grid = await _fetch_grid(
        client,
        lat,
        lon,
        since,
        min(MAX_HALF_KM, math.ceil(north_south)),
        min(MAX_HALF_KM, math.ceil(east_west)),
    )
    inside = [p.observations for p in grid if contains(boundary, p.center)]
    if inside:
        return inside
    nearest = min(
        grid, key=lambda p: (p.center[0] - lat) ** 2 + (p.center[1] - lon) ** 2
    )
    return [nearest.observations]


@dataclass
class _Pixel:
    center: LatLon
    observations: list[NdviObservation] = field(default_factory=list)


async def _fetch_grid(
    client: JsonClient,
    latitude: float,
    longitude: float,
    since: date,
    km_above_below: int,
    km_left_right: int,
) -> list[_Pixel]:
    point = {"latitude": round(latitude, 3), "longitude": round(longitude, 3)}
    listing = await client.get(f"{MODIS_API}/dates", point)
    wanted = [
        d["modis_date"]
        for d in listing["dates"]
        if date.fromisoformat(d["calendar_date"]) >= since
    ]
    chunks = [
        wanted[i : i + DATES_PER_REQUEST]
        for i in range(0, len(wanted), DATES_PER_REQUEST)
    ]
    gate = asyncio.Semaphore(CONCURRENCY)

    async def subset(chunk: list[str]) -> dict:
        async with gate:
            return await client.get(
                f"{MODIS_API}/subset",
                {
                    **point,
                    "band": NDVI_BAND,
                    "startDate": chunk[0],
                    "endDate": chunk[-1],
                    "kmAboveBelow": km_above_below,
                    "kmLeftRight": km_left_right,
                },
            )

    payloads = await asyncio.gather(*(subset(c) for c in chunks))
    pixels: list[_Pixel] | None = None
    for payload in payloads:
        if pixels is None:
            pixels = [_Pixel(center) for center in pixel_centers(payload)]
        for index, observations in enumerate(parse_grid(payload)):
            pixels[index].observations.extend(observations)
    return pixels or [_Pixel((latitude, longitude))]


def pixel_centers(payload: dict) -> list[LatLon]:
    """Lat/lon of each pixel centre, row by row from the north-west corner."""
    rows, cols = int(payload["nrows"]), int(payload["ncols"])
    size = float(payload["cellsize"])
    x0, y0 = float(payload["xllcorner"]), float(payload["yllcorner"])
    return [
        sinusoidal_to_latlon(x0 + (c + 0.5) * size, y0 + (rows - r - 0.5) * size)
        for r in range(rows)
        for c in range(cols)
    ]


def parse_grid(payload: dict) -> list[list[NdviObservation]]:
    """One observation list per pixel (fill values dropped)."""
    count = int(payload.get("nrows", 1)) * int(payload.get("ncols", 1))
    pixels: list[list[NdviObservation]] = [[] for _ in range(count)]
    for entry in payload["subset"]:
        day = date.fromisoformat(entry["calendar_date"])
        for index, raw in enumerate(entry["data"]):
            if raw > FILL_VALUE:
                pixels[index].append(NdviObservation(day=day, ndvi=raw * SCALE))
    return pixels


def parse_subset(payload: dict) -> list[NdviObservation]:
    """Single-pixel answer (kept for the recorded fixtures' tests)."""
    return parse_grid(payload)[0]
