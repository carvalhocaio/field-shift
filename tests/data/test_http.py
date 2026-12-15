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
