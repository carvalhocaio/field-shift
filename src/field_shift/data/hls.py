"""HLS (Harmonized Landsat and Sentinel-2) NDVI at 30 m inside a field.

HLS v2.0 puts Landsat 8/9 (HLSL30) and Sentinel-2 (HLSS30) on the same 30 m
UTM grid with the same reflectance corrections, so together they see a field
every two to three days when the sky is clear. Each band is a Cloud Optimized
GeoTIFF on LP DAAC's Earthdata Cloud: we read only the tiles under the field
from the red band, the near-infrared band and the Fmask quality layer.

A recording keeps the NDVI window of one scene over one field, not the bytes.
"""

import asyncio
import hashlib
import json
import re
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime

import httpx

from field_shift.data.cog import Grid, read_header, read_window
from field_shift.data.giovanni import EarthdataTokenMissingError
from field_shift.data.http import JsonClient
from field_shift.domain.field import LatLon, contains_xy, latlon_to_utm, vertices
from field_shift.settings import DataMode, Settings

__all__ = ["EarthdataTokenMissingError", "FieldScenes", "Scene", "fetch_field_scenes"]

CMR_GRANULES = "https://cmr.earthdata.nasa.gov/search/granules.json"
WINDOW_KEY = "https://data.lpdaac.earthdatacloud.nasa.gov/field-window"
COLLECTIONS = {"L30": ("HLSL30", "B05"), "S30": ("HLSS30", "B8A")}
"""Sensor -> (CMR short name, near-infrared band). Red is B04 in both."""
MAX_SCENE_CLOUD = 30
"""Scene-wide cloud cover (%) above which a scene is not even read."""
NODATA = -9999
FMASK_FILL = 255
FMASK_REJECT = 0b0011_1110
"""Fmask bits 1-5: cloud, cloud-adjacent, shadow, snow/ice, water."""
WORKERS = 6
_NAME = re.compile(r"HLS\.(L30|S30)\.(T\w{5})\.(\d{7})T\d{6}\.v2\.0")


@dataclass(frozen=True)
class Scene:
    day: date
    sensor: str
    ndvi: list[float | None]
    """One value per field pixel (FieldScenes.pixels order); None = masked."""


@dataclass(frozen=True)
class FieldScenes:
    tile: str
    pixels: list[tuple[float, float]]
    """Centres (easting, northing in metres) of the 30 m pixels inside."""
    scenes: list[Scene]


@dataclass(frozen=True)
class _Granule:
    sensor: str
    tile: str
    day: date
    base: str
    """URL of the scene's files, up to the band name."""


def boundary_key(boundary: Sequence[LatLon]) -> str:
    text = json.dumps([[round(a, 6), round(b, 6)] for a, b in boundary])
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def _bbox(ring: Sequence[LatLon]) -> str:
    lats = [p[0] for p in ring]
    lons = [p[1] for p in ring]
    return f"{min(lons)},{min(lats)},{max(lons)},{max(lats)}"


def parse_granules(payload: dict, sensor: str) -> list[_Granule]:
    found = []
    for entry in payload["feed"]["entry"]:
        match = _NAME.fullmatch(entry["title"])
        red = next(
            (
                link["href"]
                for link in entry.get("links", [])
                if link["href"].startswith("https://")
                and link["href"].endswith(".B04.tif")
            ),
            None,
        )
        if match is None or red is None or match.group(1) != sensor:
            continue
        found.append(
            _Granule(
                sensor=sensor,
                tile=match.group(2),
                day=datetime.strptime(match.group(3), "%Y%j").date(),
                base=red.removesuffix("B04.tif"),
            )
        )
    return found


async def _granules(
    client: JsonClient, ring: Sequence[LatLon], year: int
) -> list[_Granule]:
    """The scenes of the year over the field with little cloud."""
    found = []
    for sensor, (short_name, _) in COLLECTIONS.items():
        payload = await client.get(
            CMR_GRANULES,
            {
                "short_name": short_name,
                "version": "2.0",
                "bounding_box": _bbox(ring),
                "temporal": f"{year}-01-01T00:00:00Z,{year}-12-31T23:59:59Z",
                "cloud_cover": f"0,{MAX_SCENE_CLOUD}",
                "page_size": 500,
            },
        )
        found.extend(parse_granules(payload, sensor))
    return sorted(found, key=lambda g: (g.day, g.sensor))


def utm_zone(grid: Grid) -> int:
    if grid.epsg is None or not 32601 <= grid.epsg <= 32660:
        raise ValueError(f"HLS tile is not in a WGS 84 UTM zone: {grid.epsg}")
    return grid.epsg - 32600


def field_window(grid: Grid, ring_xy: list[tuple[float, float]]):
    """Rows and columns around the field, or None if it runs off the tile."""
    xs = [x for x, _ in ring_xy]
    ys = [y for _, y in ring_xy]
    top, left = grid.pixel_of(min(xs), max(ys))
    bottom, right = grid.pixel_of(max(xs), min(ys))
    if top < 0 or left < 0 or bottom >= grid.height or right >= grid.width:
        return None
    return range(top, bottom + 1), range(left, right + 1)


def pixels_inside(grid: Grid, ring_xy, rows: range, cols: range):
    """(row, col) of the window pixels whose centre lies inside the field."""
    return [
        (r, c)
        for r in rows
        for c in cols
        if contains_xy(ring_xy, *grid.center_of(r, c))
    ]


def ndvi_x1000(red: int, nir: int, fmask: int) -> int | None:
    """NDVI times 1000, or None where Fmask or the bands say not to trust it."""
    if fmask == FMASK_FILL or fmask & FMASK_REJECT:
        return None
    if red <= 0 or nir <= 0 or NODATA in (red, nir):
        return None
    return round((nir - red) / (nir + red) * 1000)


async def _scene_window(
    http: httpx.AsyncClient, granule: _Granule, ring: list[LatLon]
) -> dict | None:
    nir_band = COLLECTIONS[granule.sensor][1]
    red_h, nir_h, mask_h = await asyncio.gather(
        *(
            read_header(http, f"{granule.base}{band}.tif")
            for band in ("B04", nir_band, "Fmask")
        )
    )
    grid = red_h.grid
    ring_xy = [latlon_to_utm(p, utm_zone(grid)) for p in ring]
    window = field_window(grid, ring_xy)
    if window is None:
        return None
    rows, cols = window
    red, nir, mask = await asyncio.gather(
        *(read_window(http, h, rows, cols) for h in (red_h, nir_h, mask_h))
    )
    return {
        "grid": {
            "origin": list(grid.origin),
            "pixel_size": list(grid.pixel_size),
            "width": grid.width,
            "height": grid.height,
            "epsg": grid.epsg,
        },
        "row0": rows.start,
        "col0": cols.start,
        "ndvi_x1000": [
            [ndvi_x1000(r, n, m) for r, n, m in zip(*lines, strict=True)]
            for lines in zip(red, nir, mask, strict=True)
        ],
    }


async def fetch_field_scenes(
    client: JsonClient,
    settings: Settings,
    boundary: Sequence[LatLon],
    year: int,
) -> FieldScenes | None:
    """30 m NDVI of the pixels inside the field in every clear scene of the
    year, on the one HLS tile with the most scenes over it (tiles overlap,
    and each has its own grid)."""
    ring = vertices(boundary)
    granules = await _granules(client, ring, year)
    if not granules:
        return None
    tile = Counter(g.tile for g in granules).most_common(1)[0][0]
    granules = [g for g in granules if g.tile == tile]
    key = {"field": boundary_key(ring)}
    token = settings.earthdata_token
    pending = [
        g for g in granules if not client.is_computed(f"{WINDOW_KEY}/{g.base}", key)
    ]
    if pending and settings.data_mode is DataMode.LIVE and token is None:
        raise EarthdataTokenMissingError("set EARTHDATA_TOKEN to fetch HLS")
    headers = {"Authorization": f"Bearer {token.get_secret_value()}"} if token else {}
    gate = asyncio.Semaphore(WORKERS)

    async with client.http_client(headers) as http:

        async def one(granule: _Granule) -> dict | None:
            async with gate:
                return await client.computed(
                    f"{WINDOW_KEY}/{granule.base}",
                    key,
                    lambda: _scene_window(http, granule, ring),
                )

        if pending:
            # LP DAAC takes ~10 s to check a token, then sets a session
            # cookie that makes every later request ~1 s: one scene first.
            await one(pending[0])
        windows = await asyncio.gather(*(one(g) for g in granules))

    first = next((w for w in windows if w), None)
    if first is None:
        return None
    stored = first["grid"]
    grid = Grid(
        origin=tuple(stored["origin"]),
        pixel_size=tuple(stored["pixel_size"]),
        width=stored["width"],
        height=stored["height"],
        epsg=stored["epsg"],
    )
    ring_xy = [latlon_to_utm(p, utm_zone(grid)) for p in ring]
    rows, cols = field_window(grid, ring_xy)
    inside = pixels_inside(grid, ring_xy, rows, cols)
    scenes = []
    for granule, window in zip(granules, windows, strict=True):
        if not window:
            continue
        values = window["ndvi_x1000"]
        r0, c0 = window["row0"], window["col0"]
        ndvi = [values[r - r0][c - c0] for r, c in inside]
        scenes.append(
            Scene(
                day=granule.day,
                sensor=granule.sensor,
                ndvi=[v / 1000 if v is not None else None for v in ndvi],
            )
        )
    return FieldScenes(
        tile=tile,
        pixels=[grid.center_of(r, c) for r, c in inside],
        scenes=scenes,
    )
