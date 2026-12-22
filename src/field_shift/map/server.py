"""Serves the field-drawing page and the conversation with the agent on localhost.

The page sends the drawn polygon to /api/talhao; the answer (area, MODIS
pixels inside, the text that goes into the conversation) comes from the same
geometry the agent uses, so the page and the report never disagree. Messages
go to /api/conversa, which runs one turn of the agent and streams, one JSON
object per line, each step as it starts and then the reply. The form goes to
/api/relatorio, which runs the analysis and writes the report with no model
(field_shift.form, field_shift.report).
/references shows every rule, catalog value and source the agent uses
(field_shift.references). /api/config tells the page whether the conversation
can run (a Gemini key on the server) and which crops the form offers.

The form needs no key at all; the conversation needs GOOGLE_API_KEY (or Vertex
AI), and the Earthdata token only adds sources (GPM IMERG, SMAP, HLS, GLDAS).

`python -m field_shift.map.server` (or `make mapa`) starts it on localhost. On
Cloud Run (K_SERVICE set) it listens on every interface, on the port Cloud Run
gives in PORT, and opens no browser; FIELD_SHIFT_HOST does the same anywhere
else (the Docker image sets it to 0.0.0.0, on PORT or 8765).
"""

import asyncio
import json
import logging
import os
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from typing import Any

from dotenv import load_dotenv

from field_shift import references
from field_shift.analysis import analyze_field
from field_shift.domain.crops import Slot, crops_for
from field_shift.domain.field import (
    area_ha,
    centroid,
    half_extent_km,
    modis_pixels_inside,
)
from field_shift.domain.vegetation import MODIS_PIXEL_HA
from field_shift.form import FormError, form_profile
from field_shift.map.conversation import AgentBridge, Failure, Reply, Step
from field_shift.report import render
from field_shift.settings import REPO_ROOT, DataMode, Settings, get_settings

logger = logging.getLogger(__name__)

HTML = "text/html; charset=utf-8"
HOST = "127.0.0.1"
PORT = 8765
MAX_BODY_BYTES = 1_000_000
MAX_VERTICES = 2_000
MAX_MESSAGE_CHARS = 200_000
"""A long outline in GeoJSON fits; a pasted book does not."""
MAX_HALF_KM = 10
"""The NDVI grid asked of the ORNL service stops 10 km from the centre."""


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
        "conversa": conversation,
        "earthdata": settings.data_mode == DataMode.REPLAY
        or settings.earthdata_token is not None,
        "culturas": {
            slot.value: [{"id": c.id, "nome": c.name} for c in crops_for(slot)]
            for slot in Slot
        },
    }


class Handler(BaseHTTPRequestHandler):
    bridge: AgentBridge | None = None
    """Set by serve(); built on first use otherwise."""
    settings: Settings | None = None
    """Where the form's analysis gets its data; the process settings if unset."""

    def do_GET(self) -> None:
        path = self.path.split("?", 1)[0].split("#", 1)[0]
        if path == "/api/config":
            settings = Handler.settings or get_settings()
            available = Handler.bridge is not None or conversation_available()
            self._json(HTTPStatus.OK, page_config(settings, available))
            return
        if path == "/references":
            self._send(HTTPStatus.OK, references.page().encode(), HTML)
            return
        if path not in ("/", "/index.html"):
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        page = files("field_shift.map").joinpath("index.html").read_bytes()
        self._send(HTTPStatus.OK, page, HTML)

    def do_POST(self) -> None:
        if self.path not in ("/api/talhao", "/api/conversa", "/api/relatorio"):
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY_BYTES:
            self._json(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "pedido grande demais"}
            )
            return
        try:
            body = json.loads(self.rfile.read(length))
        except ValueError:
            error = (
                "o contorno não é GeoJSON"
                if self.path == "/api/talhao"
                else "o pedido não é JSON"
            )
            self._json(HTTPStatus.BAD_REQUEST, {"error": error})
            return
        if self.path == "/api/conversa":
            self._conversation(body)
            return
        if self.path == "/api/relatorio":
            self._report(body)
            return
        try:
            ring = body["coordinates"][0]
            self._json(HTTPStatus.OK, describe_boundary(ring))
        except (ValueError, KeyError, IndexError, TypeError) as error:
            self._json(HTTPStatus.BAD_REQUEST, {"error": str(error)})

    def _conversation(self, body: object) -> None:
        message = body.get("mensagem") if isinstance(body, dict) else None
        session_id = body.get("sessao") if isinstance(body, dict) else None
        if not isinstance(message, str) or not message.strip():
            self._json(HTTPStatus.BAD_REQUEST, {"error": "mensagem vazia"})
            return
        if len(message) > MAX_MESSAGE_CHARS:
            self._json(HTTPStatus.BAD_REQUEST, {"error": "mensagem longa demais"})
            return
        if session_id is not None and not isinstance(session_id, str):
            self._json(HTTPStatus.BAD_REQUEST, {"error": "sessão inválida"})
            return
        if Handler.bridge is None and not conversation_available():
            self._json(
                HTTPStatus.SERVICE_UNAVAILABLE,
                {
                    "error": "a conversa precisa de uma chave do Gemini no servidor "
                    "(GOOGLE_API_KEY); o formulário funciona sem ela"
                },
            )
            return
        bridge = Handler.bridge = Handler.bridge or AgentBridge()
        # No Content-Length: the stream ends when the connection closes.
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        for event in bridge.turn(message.strip(), session_id or None):
            if isinstance(event, Step):
                line = {"etapa": event.name}
            elif isinstance(event, Reply):
                line = {"resposta": event.text, "sessao": event.session_id}
            else:
                assert isinstance(event, Failure)
                line = {"erro": event.message}
            try:
                self.wfile.write(json.dumps(line, ensure_ascii=False).encode() + b"\n")
                self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                # The page was closed: the turn still finishes and is stored in
                # the session, it just has no one to show it to.
                break
        self.close_connection = True

    def _report(self, body: object) -> None:
        """The analysis of a filled-in form, with no model."""
        try:
            profile = form_profile(body)
        except FormError as error:
            self._json(HTTPStatus.BAD_REQUEST, {"error": str(error)})
            return
        try:
            analysis = asyncio.run(analyze_field(profile, Handler.settings))
        except Exception as error:  # NASA POWER or MODIS did not answer
            logger.exception("form analysis failed")
            self._json(
                HTTPStatus.BAD_GATEWAY,
                {
                    "error": "não consegui buscar os dados da NASA agora "
                    f"({type(error).__name__}); tente de novo em alguns minutos"
                },
            )
            return
        self._json(HTTPStatus.OK, {"relatorio": render(analysis), "analise": analysis})

    def _json(self, status: HTTPStatus, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode()
        self._send(status, body, "application/json; charset=utf-8")

    def _send(self, status: HTTPStatus, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        pass


def serve(port: int = PORT, open_browser: bool = True, host: str = HOST) -> None:
    # The Gemini client reads GOOGLE_API_KEY from the process environment.
    load_dotenv(REPO_ROOT / ".env")
    if conversation_available():
        Handler.bridge = AgentBridge()
    server = ThreadingHTTPServer((host, port), Handler)
    url = f"http://{host}:{port}/"
    print(
        f"Mapa do talhão e conversa com o agente em {url} (Ctrl-C para sair)",
        flush=True,
    )
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main() -> None:
    if os.environ.get("K_SERVICE"):  # Cloud Run
        serve(int(os.environ.get("PORT", "8080")), open_browser=False, host="0.0.0.0")
    elif host := os.environ.get("FIELD_SHIFT_HOST"):  # a container, or a server
        serve(int(os.environ.get("PORT", str(PORT))), open_browser=False, host=host)
    else:
        serve()


if __name__ == "__main__":
    main()
