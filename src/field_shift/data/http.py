"""JSON over HTTP with a record/replay cache, so runs and tests work offline."""

import hashlib
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import httpx

from field_shift.settings import DataMode, Settings


class FixtureMissingError(LookupError):
    """Replay mode was asked for a response that was never recorded."""


def fixture_path(fixtures_dir: Path, url: str, params: dict[str, Any]) -> Path:
    canonical = f"{url}?{urlencode(sorted(params.items()))}"
    digest = hashlib.sha256(canonical.encode()).hexdigest()[:20]
    host = url.split("/")[2].replace(".", "_")
    return fixtures_dir / host / f"{digest}.json"


class JsonClient:
    """GETs JSON; LIVE records every response, REPLAY reads only recordings."""

    def __init__(
        self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None
    ):
        self._settings = settings
        self._transport = transport

    async def get(self, url: str, params: dict[str, Any]) -> Any:
        path = fixture_path(self._settings.fixtures_dir, url, params)
        if path.exists():
            return json.loads(path.read_text())
        if self._settings.data_mode is DataMode.REPLAY:
            raise FixtureMissingError(f"no recording for {url} {params} ({path})")

        async with httpx.AsyncClient(
            timeout=self._settings.http_timeout_seconds,
            transport=self._transport,
            headers={"Accept": "application/json"},
        ) as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            payload = response.json()

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, separators=(",", ":")))
        return payload
