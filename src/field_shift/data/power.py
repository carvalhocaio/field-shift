"""NASA POWER daily point data (MERRA-2 / GEOS based, ~0.5 degree grid)."""

from datetime import date, datetime

from field_shift.data.http import JsonClient
from field_shift.domain.climate import DailyWeather

POWER_DAILY_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
PARAMETERS = ("PRECTOTCORR", "T2M_MAX", "T2M_MIN", "GWETROOT")
FILL_VALUE = -999.0


async def fetch_daily_weather(
    client: JsonClient,
    latitude: float,
    longitude: float,
    start_year: int,
    end_year: int,
) -> list[DailyWeather]:
    payload = await client.get(
        POWER_DAILY_URL,
        {
            "parameters": ",".join(PARAMETERS),
            "community": "AG",
            "latitude": round(latitude, 2),
            "longitude": round(longitude, 2),
            "start": f"{start_year}0101",
            "end": f"{end_year}1231",
            "format": "JSON",
        },
    )
    return parse_daily_weather(payload)


def parse_daily_weather(payload: dict) -> list[DailyWeather]:
    series = payload["properties"]["parameter"]
    rain, tmax, tmin, wet = (series[name] for name in PARAMETERS)
    days: list[DailyWeather] = []
    for key in sorted(rain):
        values = (rain[key], tmax[key], tmin[key], wet[key])
        if any(v is None or v <= FILL_VALUE for v in values):
            continue
        days.append(
            DailyWeather(
                day=_parse_day(key),
                rain_mm=values[0],
                tmax_c=values[1],
                tmin_c=values[2],
                root_zone_wetness=values[3],
            )
        )
    return days


def _parse_day(key: str) -> date:
    return datetime.strptime(key, "%Y%m%d").date()
