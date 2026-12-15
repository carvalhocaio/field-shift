"""Field boundary geometry: centroid, area and which satellite pixels fall inside.

Fields are a few kilometres across at most, so a local equirectangular
projection around the polygon is accurate to well under 1%.
"""

import math
from collections.abc import Sequence

EARTH_RADIUS_M = 6_371_007.181
"""Sphere used by the MODIS sinusoidal grid (and close enough for areas)."""

LatLon = tuple[float, float]


def _local_xy(points: Sequence[LatLon], origin: LatLon) -> list[tuple[float, float]]:
    lat0 = math.radians(origin[0])
    return [
        (
            math.radians(lon - origin[1]) * EARTH_RADIUS_M * math.cos(lat0),
            math.radians(lat - origin[0]) * EARTH_RADIUS_M,
        )
        for lat, lon in points
    ]


def _ring(boundary: Sequence[LatLon]) -> list[LatLon]:
    """Vertices without the closing repeat GeoJSON adds."""
    ring = list(boundary)
    if len(ring) > 1 and ring[0] == ring[-1]:
        ring.pop()
    if len(ring) < 3:
        raise ValueError("a field boundary needs at least 3 vertices")
    return ring


def _signed_area_and_centroid(
    xy: list[tuple[float, float]],
) -> tuple[float, float, float]:
    area = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(xy, xy[1:] + xy[:1], strict=True):
        cross = x0 * y1 - x1 * y0
        area += cross
        cx += (x0 + x1) * cross
        cy += (y0 + y1) * cross
    area /= 2
    if area == 0:
        raise ValueError("the field boundary has no area")
    return area, cx / (6 * area), cy / (6 * area)


def area_ha(boundary: Sequence[LatLon]) -> float:
    ring = _ring(boundary)
    area, _, _ = _signed_area_and_centroid(_local_xy(ring, ring[0]))
    return abs(area) / 10_000


def centroid(boundary: Sequence[LatLon]) -> LatLon:
    ring = _ring(boundary)
    origin = ring[0]
    _, cx, cy = _signed_area_and_centroid(_local_xy(ring, origin))
    lat = origin[0] + math.degrees(cy / EARTH_RADIUS_M)
    lon = origin[1] + math.degrees(
        cx / (EARTH_RADIUS_M * math.cos(math.radians(origin[0])))
    )
    return lat, lon


def contains(boundary: Sequence[LatLon], point: LatLon) -> bool:
    """Even-odd ray casting in lat/lon (fine at field scale)."""
    ring = _ring(boundary)
    lat, lon = point
    inside = False
    for (lat0, lon0), (lat1, lon1) in zip(ring, ring[1:] + ring[:1], strict=True):
        if (lat0 > lat) != (lat1 > lat):
            crossing = lon0 + (lat - lat0) * (lon1 - lon0) / (lat1 - lat0)
            if lon < crossing:
                inside = not inside
    return inside


def half_extent_km(boundary: Sequence[LatLon], around: LatLon) -> tuple[float, float]:
    """Largest north-south and east-west distance (km) from `around` to a vertex."""
    xy = _local_xy(_ring(boundary), around)
    return max(abs(y) for _, y in xy) / 1000, max(abs(x) for x, _ in xy) / 1000


def sinusoidal_to_latlon(x: float, y: float) -> LatLon:
    """Inverse of the MODIS sinusoidal projection."""
    lat = y / EARTH_RADIUS_M
    lon = x / (EARTH_RADIUS_M * math.cos(lat))
    return math.degrees(lat), math.degrees(lon)
