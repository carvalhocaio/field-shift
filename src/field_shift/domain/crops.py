"""The curated crop catalog (crops.yaml) as typed models."""

from enum import StrEnum
from functools import lru_cache
from importlib.resources import files

import yaml
from pydantic import BaseModel, Field

from field_shift.domain.lab import Nematode


class Slot(StrEnum):
    VERAO = "verao"
    SAFRINHA = "safrinha"
    ENTRESSAFRA = "entressafra"


class Crop(BaseModel):
    id: str
    name: str
    family: str
    slots: dict[Slot, list[int]]
    consortium_with: list[str] = Field(default_factory=list)
    water_need_mm: float
    n_supply: float
    n_demand: float
    residue_t_ha: float
    root: str
    heat_sensitivity: float
    frost_sensitivity: float
    drought_tolerance: float
    income: float
    forage: float
    nematode_suppressor: bool
    nematode_host: float = Field(ge=0, le=1)
    """Root-lesion nematode (Pratylenchus brachyurus), the default species."""
    heterodera_host: float = Field(ge=0, le=1)
    meloidogyne_host: float = Field(ge=0, le=1)
    notes: list[str] = Field(default_factory=list)

    def host(self, species: Nematode) -> float:
        """How well this crop multiplies one of the scored nematode species."""
        return {
            Nematode.PRATYLENCHUS: self.nematode_host,
            Nematode.HETERODERA: self.heterodera_host,
            Nematode.MELOIDOGYNE: self.meloidogyne_host,
        }[species]


@lru_cache
def _raw_catalog() -> dict:
    return yaml.safe_load(
        files("field_shift.domain").joinpath("crops.yaml").read_text()
    )


@lru_cache
def load_catalog() -> dict[str, Crop]:
    return {cid: Crop(id=cid, **spec) for cid, spec in _raw_catalog()["crops"].items()}


def regional_rules() -> list[str]:
    """Constraints that hold for every rotation, so they are stated only once."""
    return list(_raw_catalog().get("rules", []))


def crops_for(slot: Slot) -> list[Crop]:
    return [c for c in load_catalog().values() if slot in c.slots]


def catalog_digest() -> str:
    """One line per crop, for prompts that must map free text to catalog ids."""
    lines = []
    for crop in load_catalog().values():
        slots = ", ".join(s.value for s in crop.slots)
        lines.append(f"- {crop.id}: {crop.name} ({slots})")
    return "\n".join(lines)
