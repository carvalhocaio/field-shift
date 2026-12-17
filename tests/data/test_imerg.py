from datetime import date

import httpx
import pytest

from field_shift.data.http import JsonClient
from field_shift.data.imerg import (
    EarthdataTokenMissingError,
    cell_center,
    daily_url,
    fetch_daily_rain,
    fetch_monthly_rain,
    month_total_mm,
    monthly_url,
    parse_daily,
    parse_rate,
    pixel,
)
from field_shift.settings import DataMode, Settings

ANSWER = (
    "Dataset: 3B-MO.MS.MRG.3IMERG.20200101-S000000-E235959.01.V07B.HDF5\n"
    "precipitation.lat, -12.75\n"
    "precipitation.precipitation[precipitation.time=1577836800]"
    "[precipitation.lon=-56.15], 0.562\n"
)


def test_the_point_falls_in_the_0_1_degree_cell_that_contains_it() -> None:
    assert pixel(-12.8, -56.2) == (1238, 772)
    assert pixel(-90.0, 180.0) == (3599, 0)


def test_an_opendap_answer_becomes_a_monthly_total() -> None:
    rate = parse_rate(ANSWER)

    assert rate == pytest.approx(0.562)
    assert month_total_mm(rate, 2020, 1) == pytest.approx(0.562 * 24 * 31)
    assert parse_rate(ANSWER.replace("0.562", "-9999.9")) is None


def test_live_requests_send_the_token_and_recordings_never_keep_it(
    tmp_path,
) -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers.get("Authorization", ""))
        return httpx.Response(200, text=ANSWER)

    settings = Settings(
        FIELD_SHIFT_FIXTURES_DIR=tmp_path,
        FIELD_SHIFT_DATA_MODE=DataMode.LIVE,
        EARTHDATA_TOKEN="secret-token",
    )
    client = JsonClient(settings, transport=httpx.MockTransport(handler))

    rain = asyncio_run(fetch_monthly_rain(client, settings, -12.8, -56.2, 2020, 2020))

    assert len(rain) == 12
    assert rain[date(2020, 2, 1)] == pytest.approx(round(0.562 * 24 * 29, 1))
    assert set(seen) == {"Bearer secret-token"}
    recorded = "".join(p.read_text() for p in tmp_path.rglob("*.txt"))
    assert "secret-token" not in recorded
    assert monthly_url(2020, 1, 1238, 772).endswith("[0][1238][772]")


def test_live_mode_without_a_token_says_so(tmp_path) -> None:
    settings = Settings(
        FIELD_SHIFT_FIXTURES_DIR=tmp_path,
        FIELD_SHIFT_DATA_MODE=DataMode.LIVE,
        EARTHDATA_TOKEN=None,
    )

    with pytest.raises(EarthdataTokenMissingError):
        asyncio_run(
            fetch_monthly_rain(JsonClient(settings), settings, -12.8, -56.2, 2020, 2020)
        )


def asyncio_run(coro):
    import asyncio

    return asyncio.run(coro)


DAILY = (
    "param_short_name,precipitation\n"
    "unit,mm/day\n"
    "undef,-9999.9\n"
    "lat,-12.749999999999996\n"
    "lon,-56.15\n"
    "\n"
    "Timestamp (UTC),Data\n"
    "2024-01-01 00:00,13.575\n"
    "2024-01-02 00:00,-9999.9\n"
    "2024-01-03 00:00,0\n"
)


def test_a_giovanni_series_becomes_rain_per_day() -> None:
    assert parse_daily(DAILY) == {date(2024, 1, 1): 13.575, date(2024, 1, 3): 0.0}
    with pytest.raises(ValueError, match="unit"):
        parse_daily(DAILY.replace("mm/day", "mm/hr"))
    with pytest.raises(ValueError, match="Giovanni"):
        parse_daily("<!DOCTYPE html><title>Earthdata Login</title>")


def test_points_in_one_cell_ask_for_the_same_series() -> None:
    assert cell_center(-12.8, -56.2) == (-12.75, -56.15)
    assert daily_url(-12.71, -56.11, 2005, 2024) == daily_url(-12.8, -56.2, 2005, 2024)
    assert "GPM_3IMERGDF_07_precipitation" in daily_url(-12.8, -56.2, 2005, 2024)


def test_the_daily_series_is_one_request_with_the_token(tmp_path) -> None:
    seen: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request.headers.get("Authorization", ""))
        return httpx.Response(200, text=DAILY)

    settings = Settings(
        FIELD_SHIFT_FIXTURES_DIR=tmp_path,
        FIELD_SHIFT_DATA_MODE=DataMode.LIVE,
        EARTHDATA_TOKEN="secret-token",
    )
    client = JsonClient(settings, transport=httpx.MockTransport(handler))

    rain = asyncio_run(fetch_daily_rain(client, settings, -12.8, -56.2, 2024, 2024))

    assert len(rain) == 2
    assert seen == ["Bearer secret-token"]
    recorded = "".join(p.read_text() for p in tmp_path.rglob("*.txt"))
    assert "secret-token" not in recorded


async def test_the_recorded_series_matches_the_monthly_imerg(replay_settings) -> None:
    rain = await fetch_daily_rain(
        JsonClient(replay_settings), replay_settings, -12.8, -56.2, 2005, 2024
    )

    assert len(rain) == 7305
    assert sum(rain.values()) / 20 == pytest.approx(1917, rel=0.01)
