"""GPM IMERG rainfall at one pixel.

IMERG (Final Run, V07) merges microwave and infrared satellites with rain
gauges on a 0.1 degree grid (~10 km), five times finer than NASA POWER.

Daily rain comes from the Giovanni time-series API: the whole record of one
pixel in a single request. GES DISC's own point service (data rods) stopped
answering, so the fallback is one OPeNDAP request per monthly file.
"""

import asyncio
import calendar
import re
from datetime import date, datetime
from urllib.parse import urlencode

from field_shift.data.http import JsonClient
from field_shift.settings import DataMode, Settings

GIOVANNI_TIMESERIES = "https://api.giovanni.earthdata.nasa.gov/timeseries"
DAILY_FIELD = "GPM_3IMERGDF_07_precipitation"
"""Giovanni's data field id for IMERG Final daily V07 (mm/day)."""
OPENDAP_ROOT = "https://gpm1.gesdisc.eosdis.nasa.gov/opendap/GPM_L3/GPM_3IMERGM.07"
GRID_STEP = 0.1
LON_CELLS, LAT_CELLS = 3600, 1800
_VALUE = re.compile(r"precipitation\[[^\n]*\],\s*(-?[\d.eE+-]+)\s*$", re.MULTILINE)


_GATES: dict[tuple[int, int], asyncio.Semaphore] = {}


def _gate(workers: int) -> asyncio.Semaphore:
    """One limit per process and event loop: concurrent fields (eval cases,
    sessions) share it instead of each opening `workers` connections."""
    key = (id(asyncio.get_running_loop()), workers)
    if key not in _GATES:
        _GATES[key] = asyncio.Semaphore(workers)
    return _GATES[key]


class EarthdataTokenMissingError(RuntimeError):
    """Live IMERG requests need EARTHDATA_TOKEN."""


def pixel(latitude: float, longitude: float) -> tuple[int, int]:
    """IMERG grid indices (lon, lat) of the 0.1 degree cell holding the point."""
    lon_i = int((longitude + 180) / GRID_STEP)
    lat_i = int((latitude + 90) / GRID_STEP)
    return min(max(lon_i, 0), LON_CELLS - 1), min(max(lat_i, 0), LAT_CELLS - 1)


def monthly_url(year: int, month: int, lon_i: int, lat_i: int) -> str:
    name = (
        f"3B-MO.MS.MRG.3IMERG.{year}{month:02d}01-S000000-E235959.{month:02d}.V07B.HDF5"
    )
    return f"{OPENDAP_ROOT}/{year}/{name}.ascii?precipitation[0][{lon_i}][{lat_i}]"


def parse_rate(text: str) -> float | None:
    """mm/h from an OPeNDAP ASCII answer; None for a missing value."""
    match = _VALUE.search(text)
    if match is None:
        raise ValueError(f"no precipitation value in OPeNDAP answer: {text[:200]!r}")
    rate = float(match.group(1))
    return None if rate < 0 else rate


def month_total_mm(rate_mm_per_hour: float, year: int, month: int) -> float:
    return rate_mm_per_hour * 24 * calendar.monthrange(year, month)[1]


async def fetch_monthly_rain(
    client: JsonClient,
    settings: Settings,
    latitude: float,
    longitude: float,
    start_year: int,
    end_year: int,
) -> dict[date, float]:
    """Rain (mm) per month, keyed by the month's first day."""
    lon_i, lat_i = pixel(latitude, longitude)
    months = [(y, m) for y in range(start_year, end_year + 1) for m in range(1, 13)]
    urls = {ym: monthly_url(*ym, lon_i, lat_i) for ym in months}
    pending = [u for u in urls.values() if not client.is_recorded(u)]
    token = settings.earthdata_token
    if pending and settings.data_mode is DataMode.LIVE and token is None:
        raise EarthdataTokenMissingError("set EARTHDATA_TOKEN to fetch GPM IMERG")

    headers = {"Authorization": f"Bearer {token.get_secret_value()}"} if token else {}
    gate = _gate(settings.earthdata_workers)
    async with client.http_client(headers) as http:

        async def one(ym: tuple[int, int]) -> tuple[tuple[int, int], float | None]:
            async with gate:
                return ym, parse_rate(await client.get_text(urls[ym], client=http))

        results = await asyncio.gather(*(one(ym) for ym in months))
    return {
        date(y, m, 1): round(month_total_mm(rate, y, m), 1)
        for (y, m), rate in results
        if rate is not None
    }


def cell_center(latitude: float, longitude: float) -> tuple[float, float]:
    """Centre of the 0.1 degree cell holding the point: every point in the
    cell gets the same series, and the same recording."""
    lon_i, lat_i = pixel(latitude, longitude)
    return (
        round(-90 + (lat_i + 0.5) * GRID_STEP, 2),
        round(-180 + (lon_i + 0.5) * GRID_STEP, 2),
    )


def daily_url(latitude: float, longitude: float, start_year: int, end_year: int) -> str:
    lat, lon = cell_center(latitude, longitude)
    query = urlencode(
        {
            "data": DAILY_FIELD,
            "location": f"[{lat},{lon}]",
            "time": f"{start_year}-01-01T00:00:00/{end_year}-12-31T23:59:59",
        }
    )
    return f"{GIOVANNI_TIMESERIES}?{query}"


def parse_daily(text: str) -> dict[date, float]:
    """Rain (mm) per day from Giovanni's CSV; missing days are left out."""
    lines = text.splitlines()
    try:
        start = lines.index("Timestamp (UTC),Data") + 1
    except ValueError:
        raise ValueError(f"not a Giovanni time series: {text[:200]!r}") from None
    header = dict(line.split(",", 1) for line in lines[: start - 1] if "," in line)
    if header.get("unit") != "mm/day":
        raise ValueError(f"unexpected Giovanni unit {header.get('unit')!r}")
    rain = {}
    for line in lines[start:]:
        if not line.strip():
            continue
        stamp, value = line.split(",", 1)
        if value in ("", "NaN") or float(value) < 0:
            continue
        rain[datetime.strptime(stamp, "%Y-%m-%d %H:%M").date()] = float(value)
    return rain


async def fetch_daily_rain(
    client: JsonClient,
    settings: Settings,
    latitude: float,
    longitude: float,
    start_year: int,
    end_year: int,
) -> dict[date, float]:
    """IMERG Final daily rain (mm) at the point's pixel, every day of the years."""
    url = daily_url(latitude, longitude, start_year, end_year)
    token = settings.earthdata_token
    if (
        not client.is_recorded(url)
        and settings.data_mode is DataMode.LIVE
        and token is None
    ):
        raise EarthdataTokenMissingError("set EARTHDATA_TOKEN to fetch GPM IMERG")
    headers = {"Authorization": f"Bearer {token.get_secret_value()}"} if token else {}
    return parse_daily(await client.get_text(url, headers=headers))
