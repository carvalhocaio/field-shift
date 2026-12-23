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


def vertices(boundary: Sequence[LatLon]) -> list[LatLon]:
    """The boundary's distinct vertices (checks it is a polygon)."""
    return _ring(boundary)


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


MODIS_PIXEL_M = 231.656358264
"""MOD13Q1 250 m cell size on the sinusoidal grid."""
MODIS_ORIGIN = (-20_015_109.355798, 10_007_554.677899)
"""North-west corner of the global MODIS sinusoidal grid (x, y in metres)."""


def latlon_to_sinusoidal(point: LatLon) -> tuple[float, float]:
    lat, lon = (math.radians(v) for v in point)
    return EARTH_RADIUS_M * lon * math.cos(lat), EARTH_RADIUS_M * lat


def modis_pixels_inside(boundary: Sequence[LatLon]) -> list[LatLon]:
    """Centres of the 250 m MODIS pixels inside the boundary, the same pixels
    the ORNL service returns for it, found without asking the service."""
    ring = _ring(boundary)
    xy = [latlon_to_sinusoidal(p) for p in ring]
    x0, y0 = MODIS_ORIGIN
    cols = range(
        math.floor((min(x for x, _ in xy) - x0) / MODIS_PIXEL_M) - 1,
        math.ceil((max(x for x, _ in xy) - x0) / MODIS_PIXEL_M) + 1,
    )
    rows = range(
        math.floor((y0 - max(y for _, y in xy)) / MODIS_PIXEL_M) - 1,
        math.ceil((y0 - min(y for _, y in xy)) / MODIS_PIXEL_M) + 1,
    )
    centers = (
        sinusoidal_to_latlon(
            x0 + (c + 0.5) * MODIS_PIXEL_M, y0 - (r + 0.5) * MODIS_PIXEL_M
        )
        for r in rows
        for c in cols
    )
    return [p for p in centers if contains(ring, p)]


WGS84_A = 6_378_137.0
WGS84_F = 1 / 298.257223563
UTM_K0 = 0.9996


def utm_zone_meridian(zone: int) -> float:
    return -183.0 + 6.0 * zone


def latlon_to_utm(point: LatLon, zone: int) -> tuple[float, float]:
    """Easting and northing (m) in a UTM zone, northern-hemisphere convention
    (no 10,000 km false northing: southern points get negative northings, as
    in the HLS tiles). Krüger series to n³, millimetre-accurate in the zone."""
    n = WGS84_F / (2 - WGS84_F)
    big_a = WGS84_A / (1 + n) * (1 + n**2 / 4 + n**4 / 64)
    alpha = (
        n / 2 - 2 * n**2 / 3 + 5 * n**3 / 16,
        13 * n**2 / 48 - 3 * n**3 / 5,
        61 * n**3 / 240,
    )
    lat = math.radians(point[0])
    lon = math.radians(point[1] - utm_zone_meridian(zone))
    c = 2 * math.sqrt(n) / (1 + n)
    t = math.sinh(math.atanh(math.sin(lat)) - c * math.atanh(c * math.sin(lat)))
    xi = math.atan2(t, math.cos(lon))
    eta = math.atanh(math.sin(lon) / math.sqrt(1 + t * t))
    easting = eta + sum(
        a * math.cos(2 * j * xi) * math.sinh(2 * j * eta)
        for j, a in enumerate(alpha, 1)
    )
    northing = xi + sum(
        a * math.sin(2 * j * xi) * math.cosh(2 * j * eta)
        for j, a in enumerate(alpha, 1)
    )
    return 500_000 + UTM_K0 * big_a * easting, UTM_K0 * big_a * northing


def contains_xy(ring: Sequence[tuple[float, float]], x: float, y: float) -> bool:
    """Even-odd ray casting on projected coordinates."""
    inside = False
    for (x0, y0), (x1, y1) in zip(ring, [*ring[1:], ring[0]], strict=True):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            inside = not inside
    return inside
