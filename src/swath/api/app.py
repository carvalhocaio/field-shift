"""FastAPI application serving the Swath map, form streaming, and API."""

import asyncio
import json
import logging
import os
import time
from collections import defaultdict, deque
from collections.abc import AsyncIterator, Callable
from importlib.resources import files
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Query, Request, Response
from fastapi.responses import (
    FileResponse,
    HTMLResponse,
    JSONResponse,
    StreamingResponse,
)
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from starlette.middleware.gzip import GZipMiddleware
from starlette.types import ASGIApp, Receive, Scope, Send

from swath import __version__, references
from swath.agents.providers import (
    ByokConfig,
    ProviderCallError,
    build_llm,
    public_providers_metadata,
    test_llm_connection,
)
from swath.analysis import analyze_field
from swath.domain.crops import Slot, crops_for, load_catalog
from swath.domain.field import (
    area_ha,
    centroid,
    half_extent_km,
    modis_pixels_inside,
)
from swath.domain.municipalities import municipality_count, search_municipalities
from swath.domain.vegetation import MODIS_PIXEL_HA
from swath.form import FormError, form_profile
from swath.map.conversation import AgentBridge, Failure, Reply, Step
from swath.report import render
from swath.settings import Settings, get_settings

logger = logging.getLogger(__name__)

MAX_BODY_BYTES = 1_000_000
MAX_VERTICES = 2_000
MAX_MESSAGE_CHARS = 200_000
MAX_HALF_KM = 10
RATE_WINDOW_SECONDS = 60.0
_STREAMING_PATHS = frozenset({"/api/relatorio", "/api/conversa"})


class _SelectiveGZipMiddleware:
    """Applies GZip compression except on NDJSON streaming endpoints."""

    def __init__(self, app: ASGIApp, minimum_size: int = 500) -> None:
        self._app = app
        self._gzip = GZipMiddleware(app, minimum_size=minimum_size)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope.get("path") in _STREAMING_PATHS:
            await self._app(scope, receive, send)
            return
        await self._gzip(scope, receive, send)


DEMO_FIELD: dict[str, Any] = {
    "nome": "Talhão exemplo — Lucas do Rio Verde (MT)",
    "contorno": [
        [-56.207, -12.793],
        [-56.193, -12.793],
        [-56.193, -12.807],
        [-56.207, -12.807],
        [-56.207, -12.793],
    ],
    "rotacao": {"verao": "soja", "safrinha": "milho_safrinha"},
    "prioridades": {"solo": 0.9, "pragas": 0.8, "renda": 0.5},
    "excluidas": ["algodao_1a", "algodao_2a"],
}


def _decimal(value: float) -> str:
    return f"{value:.1f}".replace(".", ",")


def describe_boundary(ring_lon_lat: list[list[float]]) -> dict[str, Any]:
    """What the page shows for a GeoJSON ring ([longitude, latitude] pairs)."""
    if not 3 <= len(ring_lon_lat) <= MAX_VERTICES or any(
        len(v) != 2 for v in ring_lon_lat
    ):
        raise ValueError("o contorno precisa de 3 a 2000 vértices [lon, lat]")
    ring = [(round(lat, 6), round(lon, 6)) for lon, lat in ring_lon_lat]
    if ring[0] == ring[-1]:
        ring.pop()
    area = area_ha(ring)
    lat, lon = centroid(ring)
    pixels = modis_pixels_inside(ring)
    north_south, east_west = half_extent_km(ring, (lat, lon))
    closed = [[lon_, lat_] for lat_, lon_ in [*ring, ring[0]]]
    geojson = json.dumps(
        {"type": "Polygon", "coordinates": [closed]}, separators=(",", ":")
    )
    warnings = []
    if not pixels:
        warnings.append(
            "O talhão tem menos que um pixel do MODIS "
            f"({_decimal(MODIS_PIXEL_HA)} ha): o NDVI virá do pixel mais "
            "próximo e mistura o entorno."
        )
    if max(north_south, east_west) > MAX_HALF_KM:
        warnings.append(
            "O contorno passa de 10 km do centro: o NDVI só usa os pixels até "
            "essa distância. Desenhe um talhão, não a fazenda inteira."
        )
    return {
        "area_ha": round(area, 1),
        "centroid": [round(lat, 5), round(lon, 5)],
        "pixels": len(pixels),
        "pixel_centers": [[round(a, 6), round(b, 6)] for a, b in pixels],
        "warnings": warnings,
        "geojson": geojson,
        "message": (
            f"Contorno do talhão desenhado no mapa ({area:.0f} ha), em GeoJSON: "
            f"{geojson}"
        ),
    }


def conversation_available() -> bool:
    """Whether the Gemini client has what it needs: a key, or Vertex AI."""
    if os.environ.get("GOOGLE_API_KEY", "").strip():
        return True
    vertex = any(
        os.environ.get(name, "").strip().lower() in ("1", "true")
        for name in ("GOOGLE_GENAI_USE_VERTEXAI", "GOOGLE_GENAI_USE_ENTERPRISE")
    )
    return vertex and bool(os.environ.get("GOOGLE_CLOUD_PROJECT", "").strip())


def page_config(settings: Settings, conversation: bool) -> dict[str, Any]:
    """What the page needs to draw the form and pick its tabs."""
    return {
        "version": __version__,
        "conversa": conversation,
        "earthdata": settings.data_mode.value == "replay"
        or settings.earthdata_token is not None,
        "culturas": {
            slot.value: [{"id": c.id, "nome": c.name} for c in crops_for(slot)]
            for slot in Slot
        },
        "demo_field": DEMO_FIELD,
        "byok_providers": public_providers_metadata(),
    }


class _SlidingWindowLimiter:
    """Simple per-IP sliding window rate limiter for analysis endpoints."""

    def __init__(self, limit_per_min: int) -> None:
        self._limit = limit_per_min
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, key: str) -> bool:
        if self._limit <= 0:
            return True
        now = time.monotonic()
        cutoff = now - RATE_WINDOW_SECONDS
        bucket = self._hits[key]
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self._limit:
            return False
        bucket.append(now)
        return True


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def _read_json_body(
    request: Request, invalid_message: str
) -> tuple[Any, JSONResponse | None]:
    raw = await request.body()
    if len(raw) > MAX_BODY_BYTES:
        return None, JSONResponse({"error": "pedido grande demais"}, status_code=413)
    try:
        return json.loads(raw), None
    except ValueError:
        return None, JSONResponse({"error": invalid_message}, status_code=400)


def create_app(
    settings: Settings | None = None,
    bridge: AgentBridge | None = None,
    static_dir: Path | None = None,
) -> FastAPI:
    """Builds the FastAPI app for Swath."""
    active_settings = settings or get_settings()
    resolved_static = static_dir or active_settings.static_dir
    limiter = _SlidingWindowLimiter(active_settings.rate_limit_per_min)
    state_bridge: AgentBridge | None = bridge

    app = FastAPI(title="Swath", version=__version__, docs_url=None, redoc_url=None)
    app.add_middleware(_SelectiveGZipMiddleware, minimum_size=500)

    @app.middleware("http")
    async def security_headers(
        request: Request, call_next: Callable[[Request], Any]
    ) -> Response:
        response: Response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault(
            "Referrer-Policy", "strict-origin-when-cross-origin"
        )
        response.headers.setdefault(
            "Permissions-Policy", "geolocation=(), camera=(), microphone=()"
        )
        if request.url.path.startswith("/_nuxt/") and response.status_code == 200:
            response.headers.setdefault(
                "Cache-Control", "public, max-age=31536000, immutable"
            )
        return response

    @app.get("/health")
    def health() -> dict[str, Any]:
        return {"ok": True, "version": __version__}

    @app.get("/ready")
    def ready() -> dict[str, Any]:
        crops = load_catalog()
        return {
            "ok": True,
            "version": __version__,
            "catalog_crops": len(crops),
            "municipalities": municipality_count(),
        }

    @app.get("/api/config")
    def api_config() -> dict[str, Any]:
        available = state_bridge is not None or conversation_available()
        return page_config(active_settings, available)

    @app.get("/api/municipios")
    def api_municipios(
        q: str = Query(default=""),
        limit: int = Query(default=10, ge=1, le=25),
    ) -> dict[str, Any]:
        return {"items": search_municipalities(q, limit)}

    @app.get("/api/references")
    def api_references() -> dict[str, Any]:
        return references.data()

    @app.get("/references", response_model=None)
    def page_references() -> Response:
        if resolved_static:
            candidate = resolved_static / "references" / "index.html"
            if candidate.is_file():
                return FileResponse(
                    candidate,
                    media_type="text/html; charset=utf-8",
                    headers={"Cache-Control": "no-cache"},
                )
            spa_index = resolved_static / "index.html"
            if spa_index.is_file():
                return FileResponse(
                    spa_index,
                    media_type="text/html; charset=utf-8",
                    headers={"Cache-Control": "no-cache"},
                )
        return HTMLResponse(references.page())

    @app.post("/api/talhao")
    async def api_talhao(request: Request) -> JSONResponse:
        body, err = await _read_json_body(request, "o contorno não é GeoJSON")
        if err is not None:
            return err
        try:
            ring = body["coordinates"][0]
            return JSONResponse(describe_boundary(ring))
        except (ValueError, KeyError, IndexError, TypeError) as error:
            return JSONResponse({"error": str(error)}, status_code=400)

    @app.post("/api/relatorio", response_model=None)
    async def api_relatorio(
        request: Request,
        stream: str = Query(default="0"),
    ) -> Response:
        if not limiter.allow(_client_ip(request)):
            return JSONResponse(
                {"error": "muitos pedidos em sequência; aguarde um minuto"},
                status_code=429,
            )

        body, err = await _read_json_body(request, "o pedido não é JSON")
        if err is not None:
            return err

        try:
            profile = form_profile(body)
        except FormError as error:
            return JSONResponse({"error": str(error)}, status_code=400)

        wants_stream = (
            stream == "1"
            or "application/x-ndjson" in request.headers.get("accept", "").lower()
        )

        if not wants_stream:
            try:
                analysis = await analyze_field(profile, active_settings)
            except Exception as error:
                logger.exception("form analysis failed")
                return JSONResponse(
                    {
                        "error": "não consegui buscar os dados da NASA agora "
                        f"({type(error).__name__}); tente de novo em alguns minutos"
                    },
                    status_code=502,
                )
            return JSONResponse({"relatorio": render(analysis), "analise": analysis})

        async def ndjson_stream() -> AsyncIterator[bytes]:
            events: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()

            def on_step(name: str) -> None:
                events.put_nowait({"etapa": name})

            async def runner() -> None:
                try:
                    analysis = await analyze_field(
                        profile, active_settings, on_step=on_step
                    )
                    await events.put(
                        {"relatorio": render(analysis), "analise": analysis}
                    )
                except Exception as error:
                    logger.exception("streaming form analysis failed")
                    await events.put(
                        {
                            "erro": "não consegui buscar os dados da NASA agora "
                            f"({type(error).__name__}); tente de novo em alguns minutos"
                        }
                    )
                finally:
                    await events.put(None)

            task = asyncio.create_task(runner())
            try:
                while (item := await events.get()) is not None:
                    yield (json.dumps(item, ensure_ascii=False) + "\n").encode("utf-8")
            finally:
                if not task.done():
                    task.cancel()

        return StreamingResponse(
            ndjson_stream(),
            media_type="application/x-ndjson; charset=utf-8",
            headers={"Cache-Control": "no-store"},
        )

    @app.post("/api/conversa/testar", response_model=None)
    async def api_conversa_testar(request: Request) -> JSONResponse:
        if not limiter.allow(_client_ip(request)):
            return JSONResponse(
                {"error": "muitos pedidos em sequência; aguarde um minuto"},
                status_code=429,
            )

        body, err = await _read_json_body(request, "o pedido não é JSON")
        if err is not None:
            return err

        try:
            cfg = ByokConfig.model_validate(body)
        except ValidationError as error:
            first = error.errors()[0]["msg"] if error.errors() else "dados inválidos"
            return JSONResponse({"error": first}, status_code=400)

        try:
            result = await test_llm_connection(cfg)
            return JSONResponse(result)
        except ProviderCallError as error:
            return JSONResponse({"error": str(error)}, status_code=error.status_code)

    @app.post("/api/conversa", response_model=None)
    async def api_conversa(request: Request) -> Response:
        nonlocal state_bridge
        if not limiter.allow(_client_ip(request)):
            return JSONResponse(
                {"error": "muitos pedidos em sequência; aguarde um minuto"},
                status_code=429,
            )

        body, err = await _read_json_body(request, "o pedido não é JSON")
        if err is not None:
            return err

        message = body.get("mensagem") if isinstance(body, dict) else None
        session_id = body.get("sessao") if isinstance(body, dict) else None
        llm_payload = body.get("llm") if isinstance(body, dict) else None
        if not isinstance(message, str) or not message.strip():
            return JSONResponse({"error": "mensagem vazia"}, status_code=400)
        if len(message) > MAX_MESSAGE_CHARS:
            return JSONResponse({"error": "mensagem longa demais"}, status_code=400)
        if session_id is not None and not isinstance(session_id, str):
            return JSONResponse({"error": "sessão inválida"}, status_code=400)

        custom_llm = None
        custom_secret: str | None = None
        if llm_payload is not None:
            try:
                cfg = ByokConfig.model_validate(llm_payload)
            except ValidationError as error:
                first = (
                    error.errors()[0]["msg"]
                    if error.errors()
                    else "configuração inválida"
                )
                return JSONResponse({"error": first}, status_code=400)
            custom_llm = build_llm(cfg)
            custom_secret = cfg.api_key.get_secret_value()
        elif state_bridge is None and not conversation_available():
            return JSONResponse(
                {
                    "error": "a conversa precisa de uma chave configurada "
                    "(BYOK ou GOOGLE_API_KEY no servidor); "
                    "o formulário funciona sem ela"
                },
                status_code=503,
            )

        active_bridge = state_bridge = state_bridge or AgentBridge()
        cleaned_message = message.strip()
        cleaned_session = session_id or None

        async def conversation_stream() -> AsyncIterator[bytes]:
            loop = asyncio.get_running_loop()
            events: asyncio.Queue[bytes | None] = asyncio.Queue()

            def produce() -> None:
                try:
                    for event in active_bridge.turn(
                        cleaned_message,
                        cleaned_session,
                        llm=custom_llm,
                        secret=custom_secret,
                    ):
                        if isinstance(event, Step):
                            line: dict[str, Any] = {"etapa": event.name}
                        elif isinstance(event, Reply):
                            line = {"resposta": event.text, "sessao": event.session_id}
                        else:
                            assert isinstance(event, Failure)
                            line = {"erro": event.message}
                        encoded = (json.dumps(line, ensure_ascii=False) + "\n").encode(
                            "utf-8"
                        )
                        loop.call_soon_threadsafe(events.put_nowait, encoded)
                finally:
                    loop.call_soon_threadsafe(events.put_nowait, None)

            producer_task = asyncio.create_task(asyncio.to_thread(produce))
            try:
                while (chunk := await events.get()) is not None:
                    yield chunk
            finally:
                await producer_task

        return StreamingResponse(
            conversation_stream(),
            media_type="application/x-ndjson; charset=utf-8",
            headers={"Cache-Control": "no-store"},
        )

    if resolved_static and (resolved_static / "index.html").is_file():
        assets_dir = resolved_static / "_nuxt"
        if assets_dir.is_dir():
            app.mount("/_nuxt", StaticFiles(directory=assets_dir), name="nuxt-assets")

        @app.get("/", response_model=None)
        @app.get("/index.html", response_model=None)
        def static_index() -> FileResponse:
            return FileResponse(
                resolved_static / "index.html",
                media_type="text/html; charset=utf-8",
                headers={"Cache-Control": "no-cache"},
            )

        @app.get("/{full_path:path}", response_model=None)
        def static_fallback(full_path: str) -> Response:
            candidate = (resolved_static / full_path).resolve()
            root = resolved_static.resolve()
            if candidate.is_relative_to(root):
                if candidate.is_file():
                    return FileResponse(candidate)
                nested = candidate / "index.html"
                if nested.is_file():
                    return FileResponse(
                        nested,
                        media_type="text/html; charset=utf-8",
                        headers={"Cache-Control": "no-cache"},
                    )
            return FileResponse(
                resolved_static / "index.html",
                media_type="text/html; charset=utf-8",
                headers={"Cache-Control": "no-cache"},
            )
    else:

        @app.get("/", response_model=None)
        @app.get("/index.html", response_model=None)
        def legacy_index() -> HTMLResponse:
            page = files("swath.map").joinpath("index.html").read_text("utf-8")
            return HTMLResponse(page)

    return app
