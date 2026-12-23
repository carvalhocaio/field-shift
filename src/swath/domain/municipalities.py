"""Offline search over Brazilian municipalities from IBGE PAM metadata."""

import unicodedata
from functools import lru_cache
from importlib.resources import files
from typing import Any

import yaml


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFD", text.strip().lower())
    return "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")


@lru_cache(maxsize=1)
def _load_municipalities() -> list[tuple[str, dict[str, Any]]]:
    raw = files("swath.domain").joinpath("municipal_prices.yaml").read_text("utf-8")
    parsed = yaml.safe_load(raw) or {}
    entries = parsed.get("municipalities") or {}
    items: list[tuple[str, dict[str, Any]]] = []
    for code, entry in entries.items():
        name = str(entry["name"])
        uf = str(entry["uf"])
        item = {
            "id": str(code),
            "nome": name,
            "uf": uf,
            "latitude": round(float(entry["latitude"]), 4),
            "longitude": round(float(entry["longitude"]), 4),
        }
        items.append((_normalize(f"{name} {uf}"), item))
    items.sort(key=lambda pair: (pair[0], pair[1]["id"]))
    return items


def municipality_count() -> int:
    """Number of indexed Brazilian municipalities."""
    return len(_load_municipalities())


def search_municipalities(query: str, limit: int = 10) -> list[dict[str, Any]]:
    """Accent-insensitive prefix-first search over Brazilian municipalities."""
    needle = _normalize(query)
    if not needle or limit <= 0:
        return []

    prefix_matches: list[dict[str, Any]] = []
    substring_matches: list[dict[str, Any]] = []

    for norm_key, item in _load_municipalities():
        if norm_key.startswith(needle):
            prefix_matches.append(item)
        elif needle in norm_key:
            substring_matches.append(item)

    return (prefix_matches + substring_matches)[:limit]
