"""MOD13Q1 NDVI (250 m, 16-day) through the ORNL DAAC MODIS web service."""

import asyncio
from datetime import date

from field_shift.data.http import JsonClient
from field_shift.domain.vegetation import NdviObservation

MODIS_API = "https://modis.ornl.gov/rst/api/v1/MOD13Q1"
NDVI_BAND = "250m_16_days_NDVI"
SCALE = 0.0001
FILL_VALUE = -3000
DATES_PER_REQUEST = 5
"""The service caps a subset at 10 dates and times out well before that."""
CONCURRENCY = 4


async def fetch_ndvi(
    client: JsonClient, latitude: float, longitude: float, since: date
) -> list[NdviObservation]:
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
                    "kmAboveBelow": 0,
                    "kmLeftRight": 0,
                },
            )

    payloads = await asyncio.gather(*(subset(c) for c in chunks))
    return [obs for payload in payloads for obs in parse_subset(payload)]


def parse_subset(payload: dict) -> list[NdviObservation]:
    observations = []
    for entry in payload["subset"]:
        raw = entry["data"][0]
        if raw <= FILL_VALUE:
            continue
        observations.append(
            NdviObservation(
                day=date.fromisoformat(entry["calendar_date"]), ndvi=raw * SCALE
            )
        )
    return observations
