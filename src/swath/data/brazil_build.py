"""Builds Brazil's border and its states' outlines from IBGE's map service.

Run with `make fronteira`. The analysis reads only the JSON: CONAB costs and
CONAB and IBGE prices are Brazil's, so a field outside the outline gets no
margin. The outline is IBGE's finest country map ("qualidade=maxima"): the
coarser ones put twin border towns (Santana do Livramento, Ponta Porã, Foz do
Iguaçu) on the wrong side. Coordinates are rounded to 4 decimals (about 11 m).

The states (domain/brazil_states.json) give the field's own state, whose
prices the margin uses. They come from the intermediate map, a quarter of the
finest one's size: a field within a kilometre or so of a state line may take
the neighbour's price.
"""

import json
from datetime import date
from pathlib import Path

import httpx

DOMAIN = Path(__file__).resolve().parents[1] / "domain"
OUTPUT = DOMAIN / "brazil_outline.json"
STATES_OUTPUT = DOMAIN / "brazil_states.json"
IBGE = "https://servicodados.ibge.gov.br/api"
URL = f"{IBGE}/v3/malhas/paises/BR?formato=application/vnd.geo%2Bjson&qualidade=maxima"
STATES_URL = (
    f"{IBGE}/v3/malhas/paises/BR?formato=application/vnd.geo%2Bjson"
    "&qualidade=intermediaria&intrarregiao=UF"
)
STATE_CODES_URL = f"{IBGE}/v1/localidades/estados"


def outline(feature: dict) -> list[list[list[float]]]:
    """Every ring of a feature's polygons, as [longitude, latitude] pairs."""
    geometry = feature["geometry"]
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
        states = client.get(STATES_URL).raise_for_status().json()
        codes = client.get(STATE_CODES_URL).raise_for_status().json()
    rings = outline(geojson["features"][0])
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
    uf = {str(state["id"]): state["sigla"] for state in codes}
    by_uf = {
        uf[f["properties"]["codarea"]]: outline(f)
        for f in sorted(
            states["features"], key=lambda f: uf[f["properties"]["codarea"]]
        )
    }
    STATES_OUTPUT.write_text(
        json.dumps(
            {
                "citation": (
                    "IBGE, Malhas territoriais, país por unidade da federação "
                    "(qualidade intermediária)"
                ),
                "url": STATES_URL,
                "generated": date.today().isoformat(),
                "states": by_uf,
            },
            separators=(",", ":"),
        )
        + "\n"
    )
    vertices = sum(len(r) for rings in by_uf.values() for r in rings)
    print(f"{STATES_OUTPUT.name}: {len(by_uf)} estados, {vertices} vértices")


if __name__ == "__main__":
    main()
