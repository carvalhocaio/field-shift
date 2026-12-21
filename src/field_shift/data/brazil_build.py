"""Builds domain/brazil_outline.json, Brazil's border from IBGE's map service.

Run with `make fronteira`. The analysis reads only the JSON: CONAB costs and
CONAB and IBGE prices are Brazil's, so a field outside the outline gets no
margin. The outline is IBGE's finest country map ("qualidade=maxima"): the
coarser ones put twin border towns (Santana do Livramento, Ponta Porã, Foz do
Iguaçu) on the wrong side. Coordinates are rounded to 4 decimals (about 11 m).
"""

import json
from datetime import date
from pathlib import Path

import httpx

OUTPUT = Path(__file__).resolve().parents[1] / "domain" / "brazil_outline.json"
URL = (
    "https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
    "?formato=application/vnd.geo%2Bjson&qualidade=maxima"
)


def outline(geojson: dict) -> list[list[list[float]]]:
    """Every ring of the country's polygons, as [longitude, latitude] pairs."""
    geometry = geojson["features"][0]["geometry"]
    polygons = (
        geometry["coordinates"]
        if geometry["type"] == "MultiPolygon"
        else [geometry["coordinates"]]
    )
    return [
        [[round(lon, 4), round(lat, 4)] for lon, lat in ring]
        for polygon in polygons
        for ring in polygon
    ]


def main() -> None:
    with httpx.Client(timeout=120, headers={"User-Agent": "field-shift"}) as client:
        geojson = client.get(URL).raise_for_status().json()
    rings = outline(geojson)
    OUTPUT.write_text(
        json.dumps(
            {
                "citation": "IBGE, Malhas territoriais, país (qualidade máxima)",
                "url": URL,
                "generated": date.today().isoformat(),
                "rings": rings,
            },
            separators=(",", ":"),
        )
        + "\n"
    )
    print(f"{OUTPUT.name}: {len(rings)} anéis, {sum(map(len, rings))} vértices")


if __name__ == "__main__":
    main()
