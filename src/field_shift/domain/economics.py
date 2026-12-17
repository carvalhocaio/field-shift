"""Gross margin per hectare for each crop, at the field's location.

Margin = expected yield * price - variable cost, per crop and season:

- yield and variable cost: the CONAB cost panel nearest the field;
- price: the farmer's own, when given; otherwise the price received in the
  state of the nearest panel (IBGE PAM, production value / quantity);
- crops without a CONAB sheet: project estimates (economics_estimates.yaml).

Fixed costs (machinery depreciation, land) are left out: they do not change
with the rotation chosen, so the variable-cost margin is what compares them.
Cotton is priced as the farmer sells it (arroba of lint) or, as a reference,
as IBGE reports it (seed cotton, with IBGE's own seed-cotton yield).
"""

import math
from functools import lru_cache
from importlib.resources import files
from typing import Literal

import yaml
from pydantic import BaseModel, Field

from field_shift.domain.crops import load_catalog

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
"""Crops that share a market price: a farmer's corn price is both corn crops'."""
COTTON = "algodao"
ARROBA_KG = 15.0
MAX_PANEL_KM = 1500.0
"""Farther than this from every CONAB panel (outside Brazil's grain belts), the
margin is not computed and income falls back to the catalog index."""
FAR_PANEL_KM = 400.0
"""A cost panel farther than this is named as a data gap."""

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
def load_estimates() -> dict:
    raw = files("field_shift.domain").joinpath("economics_estimates.yaml")
    return yaml.safe_load(raw.read_text())["crops"]


def _per_kg(price: FarmerPrice) -> float | None:
    if price.unit == "saca de 60 kg":
        return price.price_r / 60
    if price.unit == "tonelada":
        return price.price_r / 1000
    return None  # arroba de pluma: cotton only, handled apart


def crop_economics(
    latitude: float, longitude: float, farmer_prices: list[FarmerPrice] = ()
) -> dict[str, CropEconomics]:
    """Margin per catalog crop; empty when the field is far from every panel."""
    table, estimates, catalog = load_table(), load_estimates(), load_catalog()
    here = (latitude, longitude)
    panels = {
        pid: (p, _km(here, (p["latitude"], p["longitude"])))
        for pid, p in table["panels"].items()
    }
    nearest = min(panels.values(), key=lambda pk: pk[1], default=None)
    if nearest is None or nearest[1] > MAX_PANEL_KM:
        return {}
    uf = nearest[0]["uf"]
    year = table["price_year"]
    own = {PRICE_GROUP.get(p.crop, p.crop): p for p in farmer_prices if p.price_r > 0}

    result: dict[str, CropEconomics] = {}
    for cid, crop in catalog.items():
        group = PRICE_GROUP.get(cid)
        reference = table["prices"].get(cid, {}).get(uf) if group else None
        farmer = own.get(group) if group else None
        sheets = table["costs"].get(cid, {})
        if sheets:
            pid = min(sheets, key=lambda p: panels[p][1])
            panel, km = panels[pid]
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
            cost_source = "estimativa do projeto"
            estimate, km = True, None
        else:
            continue

        price_kg, price_source = 0.0, "sem venda"
        if group == COTTON and farmer and farmer.unit == "arroba de pluma":
            price_kg = farmer.price_r / ARROBA_KG  # per kg of lint
            price_source = f"produtor, R$ {farmer.price_r:.2f}/@ de pluma"
        elif farmer and (per_kg := _per_kg(farmer)) is not None:
            price_kg = per_kg
            price_source = f"produtor, R$ {farmer.price_r:.2f}/{farmer.unit}"
        elif reference:
            price_kg = reference["r_per_kg"]
            price_source = f"IBGE, preço médio recebido em {uf} em {year}"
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
        )
    return result
