"""SMAP L4 root-zone soil moisture at one 9 km pixel, via Earthdata OPeNDAP.

SPL4SMGP assimilates SMAP brightness temperatures into a land model and gives
root-zone (0-100 cm) soil moisture every 3 hours since 2015, on the 9 km
EASE-Grid 2.0. We sample the 10:30 UTC file on days 1, 11 and 21 of the
safrinha months and read the model's wilting point from SPL4SMLM, so the water
the soil holds for the second crop is a measurement, not a fixed guess.
"""

import asyncio
import json
from dataclasses import dataclass
from datetime import date
from urllib.parse import quote

from swath.data.earthdata import EarthdataTokenMissingError, with_earthdata_retry
from swath.data.http import FixtureMissingError, JsonClient, fixture_path
from swath.settings import DataMode, Settings

__all__ = [
    "EarthdataTokenMissingError",
    "SoilMoistureSample",
    "SoilMoistureSeries",
    "fetch_rootzone_moisture",
]

CMR_GRANULES = "https://cmr.earthdata.nasa.gov/search/granules.json"
OPENDAP = "https://opendap.earthdata.nasa.gov/collections"
GEOPHYSICAL = ("SPL4SMGP", "008")
CONSTANTS = ("SPL4SMLM", "008")
FIRST_FULL_YEAR = 2016
SAMPLE_MONTHS = range(2, 7)  # February to June: the safrinha window
SAMPLE_DAYS = (1, 11, 21)
SAMPLE_TIME = "T103000"
FILL_VALUE = -9999.0


@dataclass(frozen=True)
class SoilMoistureSample:
    day: date
    rootzone_m3_m3: float


@dataclass(frozen=True)
class SoilMoistureSeries:
    wilting_point_m3_m3: float
    porosity_m3_m3: float
    samples: list[SoilMoistureSample]


async def fetch_rootzone_moisture(
    client: JsonClient,
    settings: Settings,
    latitude: float,
    longitude: float,
    start_year: int,
    end_year: int,
) -> SoilMoistureSeries:
    needs_auth = settings.data_mode is DataMode.LIVE
    years = range(max(start_year, FIRST_FULL_YEAR), end_year + 1)

    async def run(headers: dict[str, str]) -> SoilMoistureSeries:
        async with client.http_client(headers) as http:
            constants = (await _granules(client, settings, CONSTANTS, None))[0]
            first = (await _granules(client, settings, GEOPHYSICAL, years[0]))[0]
            x, y = await _pixel(client, http, first, latitude, longitude)
            wp, porosity = await _read(
                client,
                http,
                constants,
                [
                    f"/Land-Model-Constants_Data/clsm_wp[{y}:1:{y}][{x}:1:{x}]",
                    f"/Land-Model-Constants_Data/clsm_poros[{y}:1:{y}][{x}:1:{x}]",
                ],
            )

            wanted = {
                f"{d:%Y%m%d}{SAMPLE_TIME}": d
                for year in years
                for d in (date(year, m, n) for m in SAMPLE_MONTHS for n in SAMPLE_DAYS)
            }
            files = []
            for year in years:
                for name_url in await _granules(client, settings, GEOPHYSICAL, year):
                    stamp = name_url.rsplit("/", 1)[-1].split("_")[4]
                    if stamp in wanted:
                        files.append((wanted[stamp], name_url))

            gate = asyncio.Semaphore(settings.earthdata_workers)

            async def one(day: date, url: str) -> SoilMoistureSample | None:
                async with gate:
                    (value,) = await _read(
                        client,
                        http,
                        url,
                        [f"/Geophysical_Data/sm_rootzone[{y}:1:{y}][{x}:1:{x}]"],
                    )
                return None if value <= FILL_VALUE else SoilMoistureSample(day, value)

            samples = await asyncio.gather(*(one(d, u) for d, u in files))
        return SoilMoistureSeries(
            wilting_point_m3_m3=wp,
            porosity_m3_m3=porosity,
            samples=sorted((s for s in samples if s), key=lambda s: s.day),
        )

    return await with_earthdata_retry(client, settings, run, needs_auth=needs_auth)


async def _granules(
    client: JsonClient, settings: Settings, product: tuple[str, str], year: int | None
) -> list[str]:
    """OPeNDAP URLs of a product's granules (10:30 UTC ones, for a year).

    File names change with reprocessing (Vv8010 to Vv8012 mid-2023), so they
    come from CMR. Only the URLs are recorded, not CMR's full answer.
    """
    short_name, version = product
    params: dict[str, str | int] = {
        "short_name": short_name,
        "version": version,
        "page_size": 2000,
    }
    if year is not None:
        params |= {
            "temporal": f"{year}-01-01T00:00:00Z,{year}-12-31T23:59:59Z",
            "readable_granule_name": f"*{SAMPLE_TIME}_*",
            "options[readable_granule_name][pattern]": "true",
        }
    path = fixture_path(settings.fixtures_dir, CMR_GRANULES, params)
    if path.exists():
        return json.loads(path.read_text())
    if settings.data_mode is DataMode.REPLAY:
        raise FixtureMissingError(f"no recording for CMR {params} ({path})")
    payload = json.loads(await client.get_text_uncached(CMR_GRANULES, params))
    urls = sorted(
        link["href"]
        for entry in payload["feed"]["entry"]
        for link in entry.get("links", [])
        if link.get("href", "").startswith(OPENDAP)
    )
    if not urls:
        raise LookupError(f"CMR listed no OPeNDAP granule for {params}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(urls))
    return urls


async def _pixel(
    client: JsonClient, http, granule: str, latitude: float, longitude: float
) -> tuple[int, int]:
    """(x, y) of the 9 km EASE-Grid 2.0 cell nearest the point."""
    lons = _values(
        await client.get_text(_ascii(granule, "cell_lon[0:1:0][0:1:3855]"), client=http)
    )
    lats = _values(
        await client.get_text(_ascii(granule, "cell_lat[0:1:1623][0:1:0]"), client=http)
    )
    x = min(range(len(lons)), key=lambda i: abs(lons[i] - longitude))
    y = min(range(len(lats)), key=lambda i: abs(lats[i] - latitude))
    return x, y


async def _read(
    client: JsonClient, http, granule: str, variables: list[str]
) -> list[float]:
    text = await client.get_text(_ascii(granule, ",".join(variables)), client=http)
    values = _values(text)
    if len(values) != len(variables):
        raise ValueError(
            f"expected {len(variables)} values from {granule}: {text[:200]!r}"
        )
    return values


def _ascii(granule: str, expression: str) -> str:
    """DAP2 ASCII URL; brackets are percent-encoded (the cloud server rejects
    them raw)."""
    return f"{granule}.ascii?{quote(expression, safe='/:,')}"


def _values(text: str) -> list[float]:
    """Numbers of an OPeNDAP DAP2 ASCII answer (after each row's label)."""
    return [
        float(v)
        for line in text.splitlines()[1:]
        if "," in line
        for v in line.split(",")[1:]
        if v.strip()
    ]
