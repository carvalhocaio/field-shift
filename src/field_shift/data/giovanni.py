"""Point time series from NASA Giovanni's API.

Giovanni answers one variable at one grid cell, its whole record in a single
request, as CSV: a few `key,value` header lines, then `Timestamp (UTC),Data`.
Earthdata Login tokens go in the Authorization header and never in the
recording.
"""

import math
from datetime import date, datetime
from urllib.parse import urlencode

from field_shift.data.http import JsonClient
from field_shift.settings import DataMode, Settings

TIMESERIES = "https://api.giovanni.earthdata.nasa.gov/timeseries"
HEADER = "Timestamp (UTC),Data"


class EarthdataTokenMissingError(RuntimeError):
    """Live NASA Earthdata requests (IMERG, GLDAS) need EARTHDATA_TOKEN."""


def timeseries_url(
    field: str, latitude: float, longitude: float, start_year: int, end_year: int
) -> str:
    query = urlencode(
        {
            "data": field,
            "location": f"[{latitude},{longitude}]",
            "time": f"{start_year}-01-01T00:00:00/{end_year}-12-31T23:59:59",
        }
    )
    return f"{TIMESERIES}?{query}"


def parse_timeseries(text: str, unit: str) -> dict[date, float]:
    """Value per day from Giovanni's CSV; missing and negative values are left
    out (both series we read, rain and stored water, are never below zero)."""
    lines = text.splitlines()
    try:
        start = lines.index(HEADER) + 1
    except ValueError:
        raise ValueError(f"not a Giovanni time series: {text[:200]!r}") from None
    header = dict(line.split(",", 1) for line in lines[: start - 1] if "," in line)
    if header.get("unit") != unit:
        raise ValueError(f"unexpected Giovanni unit {header.get('unit')!r}")
    values = {}
    for line in lines[start:]:
        if not line.strip():
            continue
        stamp, raw = line.split(",", 1)
        if raw == "":
            continue
        value = float(raw)
        if math.isnan(value) or value < 0:
            continue
        values[datetime.strptime(stamp, "%Y-%m-%d %H:%M").date()] = value
    return values


async def fetch_timeseries(
    client: JsonClient, settings: Settings, url: str, unit: str
) -> dict[date, float]:
    token = settings.earthdata_token
    if (
        not client.is_recorded(url)
        and settings.data_mode is DataMode.LIVE
        and token is None
    ):
        raise EarthdataTokenMissingError("set EARTHDATA_TOKEN to fetch from Giovanni")
    headers = {"Authorization": f"Bearer {token.get_secret_value()}"} if token else {}
    return parse_timeseries(await client.get_text(url, headers=headers), unit)
