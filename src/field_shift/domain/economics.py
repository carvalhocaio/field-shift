"""Gross margin per hectare for each crop, at the field's location.

Margin = expected yield * price - variable cost, per crop and season:

- only inside Brazil (IBGE's outline, brazil_outline.json): CONAB costs and
  CONAB and IBGE prices are Brazil's, so a field abroad gets no margin;
- yield and variable cost: the crop's CONAB cost panel nearest the field,
  if within MAX_PANEL_KM;
- price: the farmer's own, when given; otherwise the price received in the
  field's state (IBGE's state outlines, brazil_states.json), or, where that
  state has no quote for the crop, in the nearest panel's state, as the
  report says: CONAB's weekly series averaged over 52 weeks,
  with its low and high weeks, or, for crops CONAB does not quote, IBGE PAM
  (production value / quantity of the latest year). Either is then moved to
  the field's municipality by IBGE PAM's ratio of the municipal price to the
  state's (municipal_prices.yaml), when a municipality of the same state that
  grows the crop has its centroid within MUNICIPAL_KM of the field;
- crops without a CONAB sheet: project estimates (economics_estimates.yaml).

Fixed costs (machinery depreciation, land) are left out: they do not change
with the rotation chosen, so the variable-cost margin is what compares them.
Cotton is priced as lint (the farmer's arroba or CONAB's lint price, against
the lint yield of CONAB's sheets); only the IBGE fallback prices seed cotton,
paired with IBGE's own seed-cotton yield.
"""

import json
import math
from datetime import date
from functools import lru_cache
from importlib.resources import files
from typing import Literal

import yaml
from pydantic import BaseModel, Field

from field_shift.domain.crops import load_catalog
from field_shift.domain.text import decimal

PRICE_GROUP = {
    "soja": "soja",
    "milho_verao": "milho",
    "milho_safrinha": "milho",
    "algodao_1a": "algodao",
    "algodao_2a": "algodao",
    "sorgo": "sorgo",
    "girassol": "girassol",
    "gergelim": "gergelim",
    "feijao_caupi": "feijao",
}
"""Crops that share a market price: a farmer's corn price is both corn crops'.
The groups are named as IBGE PAM's products in municipal_prices.yaml."""
COTTON = "algodao"
ARROBA_KG = 15.0
MAX_PANEL_KM = 1500.0
"""A crop whose nearest CONAB panel is farther than this gets no margin; when
every panel is, no crop does and income is left out of the score."""
FAR_PANEL_KM = 400.0
"""A cost panel farther than this is named as a data gap."""
MUNICIPAL_KM = 40.0
"""A municipality whose centroid is farther than this is not the field's."""

Unit = Literal["saca de 60 kg", "arroba de pluma", "tonelada"]


class FarmerPrice(BaseModel):
    """A price the farmer said he gets."""

    crop: str = Field(description="Id do catálogo (ex.: soja, milho_safrinha)")
    price_r: float = Field(ge=0, description="Preço em reais, por unidade")
    unit: Unit = Field(
        description="saca de 60 kg para grãos; arroba de pluma para algodão"
    )


class CropEconomics(BaseModel):
    crop: str
    name: str
    yield_kg_ha: float
    price_r_kg: float
    revenue_r_ha: float
    variable_cost_r_ha: float
    margin_r_ha: float
    price_source: str
    cost_source: str
    estimate: bool
    """Cost (and yield) is a project estimate, not a CONAB panel."""
    panel_km: float | None = None
    price_low_r_kg: float | None = None
    price_high_r_kg: float | None = None
    """Lowest and highest week of the CONAB series behind the price, if any."""
    margin_low_r_ha: float | None = None
    margin_high_r_ha: float | None = None
    """Margin at those two prices: how much the price alone moves it."""


def _km(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * 6371.0 * math.asin(math.sqrt(h))


@lru_cache
def load_table() -> dict:
    return yaml.safe_load(
        files("field_shift.domain").joinpath("economics.yaml").read_text()
    )


@lru_cache
def _brazil_rings() -> list[list[list[float]]]:
    raw = files("field_shift.domain").joinpath("brazil_outline.json")
    return json.loads(raw.read_text())["rings"]


@lru_cache
def _state_rings() -> dict[str, list[list[list[float]]]]:
    raw = files("field_shift.domain").joinpath("brazil_states.json")
    return json.loads(raw.read_text())["states"]


def _inside(latitude: float, longitude: float, rings) -> bool:
    """Whether the point is inside the rings (even-odd rule)."""
    inside = False
    for ring in rings:
        for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1], strict=True):
            if (y1 > latitude) != (y2 > latitude) and longitude < x1 + (
                latitude - y1
            ) * (x2 - x1) / (y2 - y1):
                inside = not inside
    return inside


def in_brazil(latitude: float, longitude: float) -> bool:
    """Whether the point is inside IBGE's outline of Brazil."""
    return _inside(latitude, longitude, _brazil_rings())


def state_of(latitude: float, longitude: float) -> str | None:
    """The state (UF) whose IBGE outline holds the point, if any."""
    for uf, rings in _state_rings().items():
        if _inside(latitude, longitude, rings):
            return uf
    return None


@lru_cache
def load_municipal() -> dict:
    return yaml.safe_load(
        files("field_shift.domain").joinpath("municipal_prices.yaml").read_text()
    )


def local_factor(
    here: tuple[float, float], uf: str, product: str
) -> tuple[str, float] | None:
    """Name and price ratio of the nearest municipality that grows the product."""
    best = None
    for m in load_municipal()["municipalities"].values():
        if m["uf"] != uf or product not in m["factors"]:
            continue
        km = _km(here, (m["latitude"], m["longitude"]))
        if km <= MUNICIPAL_KM and (best is None or km < best[0]):
            best = (km, m)
    if best is None:
        return None
    return f"{best[1]['name']}-{uf}", best[1]["factors"][product]


def _local_note(place: str, factor: float, year: int) -> str:
    gap = round((factor - 1) * 100)
    if gap == 0:
        side = "igual à média do estado"
    else:
        side = f"{abs(gap)}% {'acima' if gap > 0 else 'abaixo'} da média do estado"
    return f"; ajustado a {place} pelo IBGE PAM {year}: {side}"


@lru_cache
def _estimates_file() -> dict:
    raw = files("field_shift.domain").joinpath("economics_estimates.yaml")
    return yaml.safe_load(raw.read_text())


def load_estimates() -> dict:
    return _estimates_file()["crops"]


def load_estimate_sources() -> dict:
    """Sources for the costs and yields of crops without a CONAB sheet."""
    return _estimates_file().get("sources", {})


def _estimate_source(spec: dict, field: str) -> tuple[str | None, bool]:
    """The label of the first source for one field of an estimate, if any, and
    whether the value is a project computation from it (still an estimate)."""
    refs = spec.get("refs", {}).get(field)
    if not refs:
        return None, False
    label = load_estimate_sources()[refs[0]["source"]]["label"]
    return label, any(r.get("computed") for r in refs)


def _quote(crop_group: str | None, r_per_kg: float) -> str:
    """A price per kg in the unit the market quotes it."""
    if crop_group == COTTON:
        return f"R$ {decimal(r_per_kg * ARROBA_KG, 2)}/@ de pluma"
    return f"R$ {decimal(r_per_kg * 60, 2)}/sc"


def _per_kg(price: FarmerPrice) -> float | None:
    if price.unit == "saca de 60 kg":
        return price.price_r / 60
    if price.unit == "tonelada":
        return price.price_r / 1000
    return None  # arroba de pluma: cotton only, handled apart


def _quoted(table: dict, crop: str, uf: str) -> bool:
    """Whether CONAB or IBGE has a price for the crop in the state."""
    return uf in table.get("weekly_prices", {}).get(crop, {}) or uf in table[
        "prices"
    ].get(crop, {})


def crop_economics(
    latitude: float, longitude: float, farmer_prices: list[FarmerPrice] = ()
) -> dict[str, CropEconomics]:
    """Margin per catalog crop; empty outside Brazil or far from every panel."""
    if not in_brazil(latitude, longitude):
        return {}
    table, estimates, catalog = load_table(), load_estimates(), load_catalog()
    here = (latitude, longitude)
    panels = {
        pid: (p, _km(here, (p["latitude"], p["longitude"])))
        for pid, p in table["panels"].items()
    }
    nearest = min(panels.values(), key=lambda pk: pk[1], default=None)
    if nearest is None or nearest[1] > MAX_PANEL_KM:
        return {}
    panel_uf = nearest[0]["uf"]
    # The intermediate state map can miss a point the finest border holds.
    field_uf = state_of(latitude, longitude) or panel_uf
    year = table["price_year"]
    own = {PRICE_GROUP.get(p.crop, p.crop): p for p in farmer_prices if p.price_r > 0}

    result: dict[str, CropEconomics] = {}
    for cid, crop in catalog.items():
        group = PRICE_GROUP.get(cid)
        uf = field_uf
        if group and not _quoted(table, cid, field_uf):
            uf = panel_uf  # no quote in the field's state
        reference = table["prices"].get(cid, {}).get(uf) if group else None
        weekly = table.get("weekly_prices", {}).get(cid, {}).get(uf) if group else None
        farmer = own.get(group) if group else None
        sheets = table["costs"].get(cid, {})
        if sheets:
            pid = min(sheets, key=lambda p: panels[p][1])
            panel, km = panels[pid]
            if km > MAX_PANEL_KM:
                continue  # no sheet of this crop anywhere near
            sheet = sheets[pid]
            yield_kg, cost = sheet["yield_kg_ha"], sheet["variable_cost_r_ha"]
            cost_source = (
                f"CONAB, painel {panel['name']} ({km:.0f} km), safra "
                f"{sheet['safra']}, {sheet['reference_month']}"
            )
            estimate = False
        elif cid in estimates:
            spec = estimates[cid]
            yield_kg = spec.get("yield_kg_ha", 0.0)
            cost = spec["variable_cost_r_ha"]
            label, computed = _estimate_source(spec, "variable_cost_r_ha")
            if label is None:
                cost_source = "estimativa do projeto"
            elif computed:
                cost_source = f"estimativa do projeto a partir de {label}"
            else:
                cost_source = label
            # Still an estimate while the cost, or the yield of a cash crop,
            # has no published source or is a computation from one.
            yield_label, yield_computed = _estimate_source(spec, "yield_kg_ha")
            estimate = (
                label is None
                or computed
                or bool(yield_kg and (yield_label is None or yield_computed))
            )
            km = None
        else:
            continue

        price_kg, price_source = 0.0, "sem venda"
        low = high = None
        local = local_factor(here, uf, group) if group and not farmer else None
        if group == COTTON and farmer and farmer.unit == "arroba de pluma":
            price_kg = farmer.price_r / ARROBA_KG  # per kg of lint
            price_source = f"produtor, R$ {decimal(farmer.price_r, 2)}/@ de pluma"
        elif farmer and (per_kg := _per_kg(farmer)) is not None:
            price_kg = per_kg
            price_source = f"produtor, R$ {decimal(farmer.price_r, 2)}/{farmer.unit}"
        elif weekly:
            f = local[1] if local else 1.0
            price_kg = weekly["r_per_kg"] * f
            low, high = weekly["low_r_per_kg"] * f, weekly["high_r_per_kg"] * f
            last = date.fromisoformat(weekly["latest_week"])
            price_source = (
                f"CONAB, preço recebido pelo produtor em {uf}, média de "
                f"{weekly['weeks']} semanas até {last:%d/%m/%Y}: "
                f"{_quote(group, price_kg)}"
                f" (semanas de {_quote(group, low)} a {_quote(group, high)}; "
                f"última {_quote(group, weekly['latest_r_per_kg'] * f)})"
            )
            if local:
                price_source += _local_note(*local, load_municipal()["year"])
            if uf != field_uf:
                price_source += f"; sem cotação em {field_uf}"
        elif reference:
            price_kg = reference["r_per_kg"]
            price_source = f"IBGE, preço médio recebido em {uf} em {year}"
            if local:
                price_kg *= local[1]
                price_source = (
                    f"IBGE, preço médio recebido em {local[0]} em "
                    f"{load_municipal()['year']}"
                )
            if uf != field_uf:
                price_source += f"; sem cotação em {field_uf}"
            if group == COTTON and reference.get("yield_kg_ha"):
                # IBGE prices seed cotton: pair it with IBGE's seed-cotton yield.
                yield_kg = reference["yield_kg_ha"]
                price_source += " (algodão em caroço)"
        elif yield_kg:
            continue  # a cash crop with no price at all

        revenue = yield_kg * price_kg if yield_kg else 0.0
        result[cid] = CropEconomics(
            crop=cid,
            name=crop.name,
            yield_kg_ha=yield_kg,
            price_r_kg=round(price_kg, 4),
            revenue_r_ha=round(revenue),
            variable_cost_r_ha=round(cost),
            margin_r_ha=round(revenue - cost),
            price_source=price_source,
            cost_source=cost_source,
            estimate=estimate,
            panel_km=round(km) if km is not None else None,
            price_low_r_kg=low,
            price_high_r_kg=high,
            margin_low_r_ha=round(yield_kg * low - cost) if low is not None else None,
            margin_high_r_ha=(
                round(yield_kg * high - cost) if high is not None else None
            ),
        )
    return result
