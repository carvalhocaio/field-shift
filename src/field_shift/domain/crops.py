"""The curated crop catalog (crops.yaml) as typed models."""

from enum import StrEnum
from functools import lru_cache
from importlib.resources import files
from typing import Literal

import yaml
from pydantic import BaseModel, Field, model_validator

from field_shift.domain.lab import Nematode


class Slot(StrEnum):
    VERAO = "verao"
    SAFRINHA = "safrinha"
    ENTRESSAFRA = "entressafra"


class Source(BaseModel):
    """A publication cited by the catalog."""

    id: str
    citation: str
    url: str


class Ref(BaseModel):
    """Where one catalog value comes from."""

    source: str
    page: int | None = None
    """Page of the linked PDF, not the printed page number."""
    web: bool = False
    """The source is a web page: the number is in its text, not on a PDF page."""
    stance: Literal["apoia", "diverge"]
    note: str

    @model_validator(mode="after")
    def _located(self) -> "Ref":
        if (self.page is None) == (not self.web):
            raise ValueError("a ref has either a PDF page or web: true")
        return self

    @property
    def where(self) -> str:
        """Where in the source the value is, as the docs print it."""
        return "texto da página" if self.web else f"p. {self.page} do PDF"


SOURCED_FIELDS = (
    "water_need_mm",
    "n_supply",
    "n_demand",
    "residue_t_ha",
    "heat_sensitivity",
    "frost_sensitivity",
    "drought_tolerance",
    "forage",
    "nematode_host",
    "heterodera_host",
    "meloidogyne_host",
)
"""The numeric values that score a rotation: each is either sourced or an estimate."""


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
    forage: float
    nematode_suppressor: bool
    nematode_host: float = Field(ge=0, le=1)
    """Root-lesion nematode (Pratylenchus brachyurus), the default species."""
    heterodera_host: float = Field(ge=0, le=1)
    meloidogyne_host: float = Field(ge=0, le=1)
    notes: list[str] = Field(default_factory=list)
    host_caveats: dict[Nematode, str] = Field(default_factory=dict)
    """A risk line shown when the lab report confirms that nematode and the crop
    is in the rotation: for crops whose reaction depends on the species or
    cultivar the catalog averages over."""
    refs: dict[str, list[Ref]] = Field(default_factory=dict)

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


@lru_cache
def load_sources() -> dict[str, Source]:
    raw = _raw_catalog().get("sources", {})
    return {sid: Source(id=sid, **spec) for sid, spec in raw.items()}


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
