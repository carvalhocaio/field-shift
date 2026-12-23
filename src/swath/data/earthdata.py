"""NASA Earthdata Login token resolution and automatic renewal.

Earthdata user tokens expire strictly after 60 days and each account is limited
to two active tokens at a time. When ``EARTHDATA_USERNAME`` and
``EARTHDATA_PASSWORD`` are configured, this module fetches/caches a Bearer
token in memory, renews it proactively when it is within two days of expiry
(revoking stale tokens first so the two-token limit is never exceeded), and
retries once on HTTP 401.

Static ``EARTHDATA_TOKEN`` continues to work with zero calls to URS when login
credentials are not set. Tokens and credentials are never written to HTTP
fixtures or included in exception messages.
"""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from hashlib import sha256

import httpx

from swath.data.http import JsonClient
from swath.settings import Settings

URS_BASE = "https://urs.earthdata.nasa.gov"
FIND_OR_CREATE_URL = f"{URS_BASE}/api/users/find_or_create_token"
TOKENS_URL = f"{URS_BASE}/api/users/tokens"
REVOKE_URL = f"{URS_BASE}/api/users/revoke_token"
CREATE_URL = f"{URS_BASE}/api/users/token"
REFRESH_MARGIN_DAYS = 2
MAX_ACTIVE_TOKENS = 2


class EarthdataTokenMissingError(RuntimeError):
    """Live NASA Earthdata requests need credentials."""


class EarthdataAuthError(RuntimeError):
    """Earthdata Login token API returned an error."""


@dataclass(frozen=True)
class _CachedToken:
    access_token: str
    expires_at: date | None


_TOKEN_CACHE: dict[tuple[str, str], _CachedToken] = {}
_LOCKS: dict[int, asyncio.Lock] = {}


def clear_token_cache() -> None:
    """Clear the in-memory token cache (for tests)."""
    _TOKEN_CACHE.clear()


def _loop_lock() -> asyncio.Lock:
    key = id(asyncio.get_running_loop())
    if key not in _LOCKS:
        _LOCKS[key] = asyncio.Lock()
    return _LOCKS[key]


def _parse_expiration(raw: str | None) -> date | None:
    if not raw or not isinstance(raw, str):
        return None
    try:
        return datetime.strptime(raw.strip(), "%m/%d/%Y").date()
    except ValueError:
        return None


def _is_fresh(cached: _CachedToken, today: date | None = None) -> bool:
    if not cached.access_token:
        return False
    if cached.expires_at is None:
        return True
    ref_day = today or date.today()
    return ref_day < cached.expires_at - timedelta(days=REFRESH_MARGIN_DAYS)


def _token_from_payload(payload: dict) -> _CachedToken:
    token = str(payload.get("access_token") or "").strip()
    expires_at = _parse_expiration(payload.get("expiration_date"))
    return _CachedToken(access_token=token, expires_at=expires_at)


async def _revoke_token(
    http: httpx.AsyncClient, auth: httpx.BasicAuth, token: str
) -> None:
    resp = await http.post(REVOKE_URL, auth=auth, data={"token": token})
    if resp.status_code >= 400 and resp.status_code != 404:
        raise EarthdataAuthError(
            f"Earthdata Login token revocation failed with HTTP {resp.status_code}"
        )


async def resolve_earthdata_token(
    client: JsonClient,
    settings: Settings,
    *,
    force_refresh: bool = False,
    today: date | None = None,
) -> str:
    """Return a valid Earthdata Bearer token from login credentials or static token."""
    if settings.has_earthdata_login:
        assert settings.earthdata_username is not None
        assert settings.earthdata_password is not None
        username = settings.earthdata_username.strip()
        password = settings.earthdata_password.get_secret_value().strip()
        cache_key = (username, sha256(password.encode("utf-8")).hexdigest())

        async with _loop_lock():
            cached = _TOKEN_CACHE.get(cache_key)
            if not force_refresh and cached is not None and _is_fresh(cached, today):
                return cached.access_token

            auth = httpx.BasicAuth(username, password)
            async with client.http_client() as http:
                candidate: _CachedToken | None = None
                if not force_refresh:
                    resp = await http.post(FIND_OR_CREATE_URL, auth=auth)
                    if resp.status_code >= 400:
                        raise EarthdataAuthError(
                            f"Earthdata Login returned HTTP {resp.status_code}"
                        )
                    candidate = _token_from_payload(resp.json())
                    if _is_fresh(candidate, today):
                        _TOKEN_CACHE[cache_key] = candidate
                        return candidate.access_token

                list_resp = await http.get(TOKENS_URL, auth=auth)
                if list_resp.status_code >= 400:
                    raise EarthdataAuthError(
                        "Earthdata Login token list failed "
                        f"with HTTP {list_resp.status_code}"
                    )
                raw_tokens = list_resp.json()
                active = [
                    _token_from_payload(item)
                    for item in raw_tokens
                    if isinstance(item, dict) and item.get("access_token")
                ]

                stale_values = {
                    t.access_token
                    for t in (cached, candidate)
                    if t is not None and t.access_token
                }
                remaining: list[_CachedToken] = []
                for item in active:
                    if item.access_token in stale_values:
                        await _revoke_token(http, auth, item.access_token)
                    else:
                        remaining.append(item)

                if len(remaining) >= MAX_ACTIVE_TOKENS:
                    remaining.sort(key=lambda t: t.expires_at or date.min)
                    to_drop = len(remaining) - MAX_ACTIVE_TOKENS + 1
                    for item in remaining[:to_drop]:
                        await _revoke_token(http, auth, item.access_token)

                create_resp = await http.post(CREATE_URL, auth=auth)
                if create_resp.status_code >= 400:
                    raise EarthdataAuthError(
                        "Earthdata Login token creation failed "
                        f"with HTTP {create_resp.status_code}"
                    )
                fresh = _token_from_payload(create_resp.json())
                if not fresh.access_token:
                    raise EarthdataAuthError("Earthdata Login returned an empty token")
                _TOKEN_CACHE[cache_key] = fresh
                return fresh.access_token

    if settings.earthdata_token and settings.earthdata_token.get_secret_value().strip():
        return settings.earthdata_token.get_secret_value().strip()

    raise EarthdataTokenMissingError(
        "set EARTHDATA_TOKEN or EARTHDATA_USERNAME/EARTHDATA_PASSWORD "
        "for live Earthdata requests"
    )


async def earthdata_headers(
    client: JsonClient, settings: Settings, *, force_refresh: bool = False
) -> dict[str, str]:
    """Build Authorization headers for Earthdata requests."""
    token = await resolve_earthdata_token(client, settings, force_refresh=force_refresh)
    return {"Authorization": f"Bearer {token}"}


async def with_earthdata_retry[T](
    client: JsonClient,
    settings: Settings,
    operation: Callable[[dict[str, str]], Awaitable[T]],
    *,
    needs_auth: bool = True,
) -> T:
    """Run an Earthdata operation, refreshing once on HTTP 401 when login is set."""
    if not needs_auth:
        return await operation({})

    headers = await earthdata_headers(client, settings)
    try:
        return await operation(headers)
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 401 and settings.has_earthdata_login:
            fresh_headers = await earthdata_headers(
                client, settings, force_refresh=True
            )
            return await operation(fresh_headers)
        raise
