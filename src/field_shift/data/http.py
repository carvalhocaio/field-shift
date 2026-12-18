"""JSON over HTTP with a record/replay cache, so runs and tests work offline."""

import asyncio
import hashlib
import json
import random
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import httpx

from field_shift.settings import DataMode, Settings

RETRYABLE = {403, 429}


class FixtureMissingError(LookupError):
    """Replay mode was asked for a response that was never recorded."""


def fixture_path(
    fixtures_dir: Path, url: str, params: dict[str, Any], suffix: str = ".json"
) -> Path:
    canonical = f"{url}?{urlencode(sorted(params.items()))}"
    digest = hashlib.sha256(canonical.encode()).hexdigest()[:20]
    host = url.split("/")[2].replace(".", "_")
    return fixtures_dir / host / f"{digest}{suffix}"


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
            payload = json.loads(await self._fetch_text(client, url, params=params))

        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, separators=(",", ":")))
        return payload

    async def get_text(
        self,
        url: str,
        *,
        headers: dict[str, str] | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> str:
        """GETs plain text (OPeNDAP ASCII). Headers such as credentials are not
        part of the recording key, so recordings never carry them."""
        path = fixture_path(self._settings.fixtures_dir, url, {}, suffix=".txt")
        if path.exists():
            return path.read_text()
        if self._settings.data_mode is DataMode.REPLAY:
            raise FixtureMissingError(f"no recording for {url} ({path})")

        if client is None:
            async with self.http_client(headers) as own:
                text = await self._fetch_text(own, url)
        else:
            text = await self._fetch_text(client, url)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
        return text

    async def get_text_uncached(self, url: str, params: dict[str, Any]) -> str:
        """GETs text without recording it (the caller records a digest)."""
        async with self.http_client() as client:
            response = await client.get(url, params=params)
            response.raise_for_status()
            return response.text

    def http_client(self, headers: dict[str, str] | None = None) -> httpx.AsyncClient:
        """One connection pool for many requests to the same server."""
        return httpx.AsyncClient(
            timeout=self._settings.http_timeout_seconds,
            transport=self._transport,
            headers=headers or {},
            follow_redirects=True,
        )

    async def computed(
        self,
        key_url: str,
        params: dict[str, Any],
        produce: Callable[[], Awaitable[Any]],
    ) -> Any:
        """Records what `produce` derives from many requests (a window cut
        from a large raster) under a made-up URL, instead of the raw bytes."""
        path = fixture_path(self._settings.fixtures_dir, key_url, params)
        if path.exists():
            return json.loads(path.read_text())
        if self._settings.data_mode is DataMode.REPLAY:
            raise FixtureMissingError(f"no recording for {key_url} {params} ({path})")
        payload = await produce()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, separators=(",", ":")))
        return payload

    def is_computed(self, key_url: str, params: dict[str, Any]) -> bool:
        return fixture_path(self._settings.fixtures_dir, key_url, params).exists()

    def is_recorded(self, url: str) -> bool:
        path = fixture_path(self._settings.fixtures_dir, url, {}, suffix=".txt")
        return path.exists()

    @staticmethod
    async def _fetch_text(
        client: httpx.AsyncClient,
        url: str,
        attempts: int = 7,
        params: dict[str, Any] | None = None,
    ) -> str:
        """Retries 5xx, 429, 403 and network errors with jittered backoff,
        honoring Retry-After: GES DISC answers 503 when busy, the Earthdata
        cloud OPeNDAP an occasional 403 under load and ORNL a 502."""
        for attempt in range(attempts):
            delay = min(60.0, 2.0 * 2**attempt) * (0.5 + random.random())
            try:
                response = await client.get(url, params=params)
            except httpx.TransportError:
                if attempt == attempts - 1:
                    raise
            else:
                retryable = response.status_code in RETRYABLE or (
                    response.status_code >= 500
                )
                if not retryable or attempt == attempts - 1:
                    response.raise_for_status()
                    return response.text
                retry_after = response.headers.get("Retry-After", "")
                if retry_after.isdigit():
                    delay = max(delay, float(retry_after))
            await asyncio.sleep(delay)
        raise AssertionError("unreachable")
