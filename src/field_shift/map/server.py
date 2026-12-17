"""Serves the field-drawing page on localhost.

The page sends the drawn polygon to /api/talhao; the answer (area, MODIS
pixels inside, the text to paste into the conversation) comes from the same
geometry the agent uses, so the page and the report never disagree.

`python -m field_shift.map.server` (or `make mapa`) starts it.
"""

import json
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from typing import Any

from field_shift.domain.field import (
    area_ha,
    centroid,
    half_extent_km,
    modis_pixels_inside,
)
from field_shift.domain.vegetation import MODIS_PIXEL_HA

HOST = "127.0.0.1"
PORT = 8765
MAX_BODY_BYTES = 1_000_000
MAX_VERTICES = 2_000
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


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path not in ("/", "/index.html"):
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        page = files("field_shift.map").joinpath("index.html").read_bytes()
        self._send(HTTPStatus.OK, page, "text/html; charset=utf-8")

    def do_POST(self) -> None:
        if self.path != "/api/talhao":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY_BYTES:
            self._json(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "contorno grande demais"}
            )
            return
        try:
            body = json.loads(self.rfile.read(length))
        except ValueError:
            self._json(HTTPStatus.BAD_REQUEST, {"error": "o contorno não é GeoJSON"})
            return
        try:
            ring = body["coordinates"][0]
            self._json(HTTPStatus.OK, describe_boundary(ring))
        except (ValueError, KeyError, IndexError, TypeError) as error:
            self._json(HTTPStatus.BAD_REQUEST, {"error": str(error)})

    def _json(self, status: HTTPStatus, payload: dict) -> None:
        self._send(status, json.dumps(payload).encode(), "application/json")

    def _send(self, status: HTTPStatus, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format: str, *args: Any) -> None:
        pass


def serve(port: int = PORT, open_browser: bool = True) -> None:
    server = ThreadingHTTPServer((HOST, port), Handler)
    url = f"http://{HOST}:{port}/"
    print(f"Mapa do talhão em {url} (Ctrl-C para sair)")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    serve()
