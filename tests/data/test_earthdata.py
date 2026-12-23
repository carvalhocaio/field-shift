import asyncio
from datetime import date, timedelta

import httpx
import pytest

from swath.api.app import page_config
from swath.data.earthdata import (
    CREATE_URL,
    FIND_OR_CREATE_URL,
    REVOKE_URL,
    TOKENS_URL,
    EarthdataAuthError,
    EarthdataTokenMissingError,
    clear_token_cache,
    earthdata_headers,
    resolve_earthdata_token,
    with_earthdata_retry,
)
from swath.data.http import JsonClient
from swath.data.imerg import fetch_daily_rain
from swath.settings import DataMode, Settings


@pytest.fixture(autouse=True)
def _clean_earthdata_cache() -> None:
    clear_token_cache()


def _settings(tmp_path, **overrides) -> Settings:
    return Settings(
        _env_file=None,
        SWATH_FIXTURES_DIR=tmp_path,
        SWATH_DATA_MODE=DataMode.LIVE,
        **overrides,
    )


def _fmt_date(day: date) -> str:
    return day.strftime("%m/%d/%Y")


def test_static_token_is_used_without_calling_urs(tmp_path) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        return httpx.Response(500)

    settings = _settings(tmp_path, EARTHDATA_TOKEN="static-secret")
    client = JsonClient(settings, transport=httpx.MockTransport(handler))

    headers = asyncio.run(earthdata_headers(client, settings))
    assert headers == {"Authorization": "Bearer static-secret"}
    assert calls == []


def test_missing_credentials_raises_token_missing_error(tmp_path) -> None:
    settings = _settings(
        tmp_path,
        EARTHDATA_TOKEN=None,
        EARTHDATA_USERNAME=None,
        EARTHDATA_PASSWORD=None,
    )
    client = JsonClient(settings)
    with pytest.raises(EarthdataTokenMissingError):
        asyncio.run(resolve_earthdata_token(client, settings))


def test_login_credentials_fetch_and_cache_token(tmp_path) -> None:
    calls: list[tuple[str, str]] = []
    exp = _fmt_date(date.today() + timedelta(days=30))

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append((request.method, str(request.url)))
        assert request.headers["Authorization"].startswith("Basic ")
        if str(request.url) == FIND_OR_CREATE_URL:
            return httpx.Response(
                200,
                json={"access_token": "tok-fresh-1", "expiration_date": exp},
            )
        raise AssertionError(f"unexpected URL {request.url}")

    settings = _settings(
        tmp_path,
        EARTHDATA_TOKEN="ignored-old-token",
        EARTHDATA_USERNAME="farmer",
        EARTHDATA_PASSWORD="super-secret-password",
    )
    client = JsonClient(settings, transport=httpx.MockTransport(handler))

    first = asyncio.run(earthdata_headers(client, settings))
    second = asyncio.run(earthdata_headers(client, settings))

    assert first == {"Authorization": "Bearer tok-fresh-1"}
    assert second == first
    assert calls == [("POST", FIND_OR_CREATE_URL)]
    assert list(tmp_path.rglob("*")) == []


def test_expiring_token_is_revoked_and_renewed_proactively(tmp_path) -> None:
    calls: list[tuple[str, str]] = []
    revoked: list[str] = []
    soon = _fmt_date(date.today() + timedelta(days=1))
    later = _fmt_date(date.today() + timedelta(days=60))

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        calls.append((request.method, url))
        if url == FIND_OR_CREATE_URL:
            return httpx.Response(
                200, json={"access_token": "tok-soon", "expiration_date": soon}
            )
        if url == TOKENS_URL:
            return httpx.Response(
                200,
                json=[
                    {"access_token": "tok-soon", "expiration_date": soon},
                    {"access_token": "tok-other", "expiration_date": later},
                ],
            )
        if url == REVOKE_URL:
            revoked.append(request.content.decode("utf-8"))
            return httpx.Response(200, json={})
        if url == CREATE_URL:
            return httpx.Response(
                200, json={"access_token": "tok-renewed", "expiration_date": later}
            )
        raise AssertionError(f"unexpected URL {url}")

    settings = _settings(
        tmp_path,
        EARTHDATA_USERNAME="farmer",
        EARTHDATA_PASSWORD="super-secret-password",
    )
    client = JsonClient(settings, transport=httpx.MockTransport(handler))

    token = asyncio.run(resolve_earthdata_token(client, settings))

    assert token == "tok-renewed"
    assert revoked == ["token=tok-soon"]
    assert calls == [
        ("POST", FIND_OR_CREATE_URL),
        ("GET", TOKENS_URL),
        ("POST", REVOKE_URL),
        ("POST", CREATE_URL),
    ]


def test_401_from_nasa_revokes_oldest_when_at_limit_and_retries_once(tmp_path) -> None:
    today = date.today()
    exp_old = _fmt_date(today + timedelta(days=10))
    exp_mid = _fmt_date(today + timedelta(days=25))
    exp_new = _fmt_date(today + timedelta(days=60))
    revoked: list[str] = []
    nasa_auths: list[str] = []

    daily_csv = (
        "param_short_name,precipitation\n"
        "unit,mm/day\n"
        "undef,-9999.9\n"
        "lat,-12.75\n"
        "lon,-56.15\n\n"
        "Timestamp (UTC),Data\n"
        "2024-01-01 00:00,12.5\n"
    )

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if url == FIND_OR_CREATE_URL:
            return httpx.Response(
                200, json={"access_token": "tok-stale", "expiration_date": exp_mid}
            )
        if url == TOKENS_URL:
            return httpx.Response(
                200,
                json=[
                    {"access_token": "tok-oldest", "expiration_date": exp_old},
                    {"access_token": "tok-other", "expiration_date": exp_mid},
                ],
            )
        if url == REVOKE_URL:
            revoked.append(request.content.decode("utf-8"))
            return httpx.Response(200, json={})
        if url == CREATE_URL:
            return httpx.Response(
                200, json={"access_token": "tok-brand-new", "expiration_date": exp_new}
            )
        if "api.giovanni.earthdata.nasa.gov" in url:
            auth = request.headers.get("Authorization", "")
            nasa_auths.append(auth)
            if auth == "Bearer tok-stale":
                return httpx.Response(401, text="Unauthorized")
            return httpx.Response(200, text=daily_csv)
        raise AssertionError(f"unexpected URL {url}")

    settings = _settings(
        tmp_path,
        EARTHDATA_USERNAME="farmer",
        EARTHDATA_PASSWORD="super-secret-password",
    )
    client = JsonClient(settings, transport=httpx.MockTransport(handler))

    rain = asyncio.run(fetch_daily_rain(client, settings, -12.8, -56.2, 2024, 2024))

    assert rain == {date(2024, 1, 1): 12.5}
    assert nasa_auths == ["Bearer tok-stale", "Bearer tok-brand-new"]
    assert revoked == ["token=tok-oldest"]
    recorded = "".join(p.read_text() for p in tmp_path.rglob("*.txt"))
    assert "tok-brand-new" not in recorded
    assert "super-secret-password" not in recorded


def test_urs_error_never_leaks_credentials(tmp_path) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, text="Invalid credentials for farmer")

    settings = _settings(
        tmp_path,
        EARTHDATA_USERNAME="secret-user",
        EARTHDATA_PASSWORD="secret-password",
    )
    client = JsonClient(settings, transport=httpx.MockTransport(handler))

    with pytest.raises(EarthdataAuthError) as exc_info:
        asyncio.run(with_earthdata_retry(client, settings, lambda h: _noop(h)))

    msg = str(exc_info.value)
    assert "secret-user" not in msg
    assert "secret-password" not in msg
    assert "401" in msg


async def _noop(_headers: dict[str, str]) -> None:
    return None


def test_page_config_reports_earthdata_true_with_login_credentials(tmp_path) -> None:
    settings = _settings(
        tmp_path,
        EARTHDATA_TOKEN=None,
        EARTHDATA_USERNAME="farmer",
        EARTHDATA_PASSWORD="secret-password",
    )
    cfg = page_config(settings, conversation=False)
    assert cfg["earthdata"] is True
