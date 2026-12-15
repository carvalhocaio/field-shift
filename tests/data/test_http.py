import httpx
import pytest

from field_shift.data.http import FixtureMissingError, JsonClient
from field_shift.data.modis import parse_subset
from field_shift.settings import DataMode, Settings


async def test_replay_never_reaches_the_network(tmp_path) -> None:
    settings = Settings(
        FIELD_SHIFT_DATA_MODE=DataMode.REPLAY, FIELD_SHIFT_FIXTURES_DIR=tmp_path
    )
    with pytest.raises(FixtureMissingError):
        await JsonClient(settings).get("https://example.org/x", {"a": 1})


async def test_live_records_then_serves_the_recording(tmp_path) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        return httpx.Response(200, json={"ok": True})

    settings = Settings(
        FIELD_SHIFT_DATA_MODE=DataMode.LIVE, FIELD_SHIFT_FIXTURES_DIR=tmp_path
    )
    client = JsonClient(settings, transport=httpx.MockTransport(handler))

    first = await client.get("https://example.org/x", {"b": 2, "a": 1})
    second = await client.get("https://example.org/x", {"a": 1, "b": 2})

    assert first == second == {"ok": True}
    assert len(calls) == 1


def test_modis_fill_values_are_dropped_and_the_rest_scaled() -> None:
    payload = {
        "subset": [
            {"calendar_date": "2024-01-01", "data": [8000]},
            {"calendar_date": "2024-01-17", "data": [-3000]},
        ]
    }

    (obs,) = parse_subset(payload)

    assert (str(obs.day), round(obs.ndvi, 2)) == ("2024-01-01", 0.8)


def test_a_modis_grid_keeps_only_the_pixels_inside_the_field() -> None:
    import asyncio
    from datetime import date

    from field_shift.data import modis

    # 3 x 3 grid whose middle column is a field; values encode the pixel index.
    size = 231.656358264
    payload = {
        "nrows": 3,
        "ncols": 3,
        "cellsize": size,
        "xllcorner": -6094878.77,
        "yllcorner": -1424454.98,
        "subset": [
            {"calendar_date": "2024-01-01", "data": [i * 100 for i in range(9)]},
        ],
    }
    centers = modis.pixel_centers(payload)
    middle = [centers[1], centers[4], centers[7]]
    pad = 0.0005
    boundary = [
        (middle[0][0] + pad, middle[0][1] - pad),
        (middle[0][0] + pad, middle[0][1] + pad),
        (middle[2][0] - pad, middle[2][1] + pad),
        (middle[2][0] - pad, middle[2][1] - pad),
    ]

    class Grid:
        async def get(self, url: str, params: dict) -> dict:
            if url.endswith("/dates"):
                return {
                    "dates": [{"modis_date": "A2024001", "calendar_date": "2024-01-01"}]
                }
            return payload

    pixels = asyncio.run(modis.fetch_field_ndvi(Grid(), boundary, date(2024, 1, 1)))

    assert sorted(round(p[0].ndvi * 10000) for p in pixels) == [100, 400, 700]
    assert centers[0][0] > centers[6][0]  # first row is the northern one


async def test_json_requests_retry_a_proxy_error(tmp_path, monkeypatch) -> None:
    import httpx

    from field_shift.data import http as http_module
    from field_shift.data.http import JsonClient
    from field_shift.settings import DataMode, Settings

    async def no_wait(_: float) -> None:
        return None

    monkeypatch.setattr(http_module.asyncio, "sleep", no_wait)
    answers = iter([httpx.Response(502), httpx.Response(200, json={"ok": True})])
    settings = Settings(
        FIELD_SHIFT_FIXTURES_DIR=tmp_path, FIELD_SHIFT_DATA_MODE=DataMode.LIVE
    )
    client = JsonClient(
        settings, transport=httpx.MockTransport(lambda request: next(answers))
    )

    assert await client.get("https://example.test/api", {"a": 1}) == {"ok": True}
