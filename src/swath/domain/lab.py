"""What the farmer's lab reports say about the field: a routine soil test and a
nematode report. Both are optional; without them the scoring falls back to the
catalog's generic values and says so in the data gaps."""

from enum import StrEnum

from pydantic import BaseModel, Field


class Nematode(StrEnum):
    PRATYLENCHUS = "pratylenchus_brachyurus"
    """Root-lesion nematode, the most widespread soybean problem in MT."""
    HETERODERA = "heterodera_glycines"
    """Soybean cyst nematode."""
    MELOIDOGYNE = "meloidogyne"
    """Root-knot nematodes (M. javanica, M. incognita)."""
    ROTYLENCHULUS = "rotylenchulus_reniformis"
    """Reniform nematode: in the report, but without host values in the catalog."""
    OUTRO = "outro"


SCORED_NEMATODES = (Nematode.PRATYLENCHUS, Nematode.HETERODERA, Nematode.MELOIDOGYNE)
"""Species the catalog has host values for."""

NEMATODE_NAMES = {
    Nematode.PRATYLENCHUS: "nematoide das lesões (Pratylenchus brachyurus)",
    Nematode.HETERODERA: "nematoide de cisto (Heterodera glycines)",
    Nematode.MELOIDOGYNE: "nematoide de galhas (Meloidogyne)",
    Nematode.ROTYLENCHULUS: "nematoide reniforme (Rotylenchulus reniformis)",
    Nematode.OUTRO: "outro nematoide",
}


class NematodeCount(BaseModel):
    species: Nematode = Field(description="Espécie ou gênero detectado no laudo")
    roots_per_10g: float | None = Field(
        None, description="Indivíduos por 10 g de raízes, se o laudo trouxer"
    )
    soil_per_200cm3: float | None = Field(
        None, description="Indivíduos por 200 cm³ de solo, se o laudo trouxer"
    )

    def describe(self) -> str:
        counts = [
            f"{value:g} por {unit}"
            for value, unit in (
                (self.roots_per_10g, "10 g de raízes"),
                (self.soil_per_200cm3, "200 cm³ de solo"),
            )
            if value is not None
        ]
        name = NEMATODE_NAMES[self.species]
        return f"{name}: {', '.join(counts)}" if counts else name


class SoilTest(BaseModel):
    """A routine soil analysis (0-20 cm), in the units Brazilian labs use."""

    clay_pct: float | None = Field(None, ge=0, le=100, description="Argila, %")
    organic_matter_pct: float | None = Field(
        None, ge=0, le=100, description="Matéria orgânica, % (g/dm³ ÷ 10)"
    )
    ph: float | None = Field(None, ge=2, le=10, description="pH (CaCl2 ou água)")
    base_saturation_pct: float | None = Field(
        None, ge=0, le=100, description="Saturação por bases, V%"
    )
    p_mg_dm3: float | None = Field(None, ge=0, description="Fósforo, mg/dm³")
    k_mg_dm3: float | None = Field(
        None, ge=0, description="Potássio, mg/dm³ (cmolc/dm³ vezes 391)"
    )


LOW_BASE_SATURATION_PCT = 50.0
"""Below this V%, liming comes before any rotation choice in the Cerrado."""

SANDY_CLAY_PCT = 15.0
"""Texture classes (Embrapa): sandy below 15% clay, clayey above 35%."""
CLAYEY_CLAY_PCT = 35.0


def texture(clay_pct: float) -> str:
    if clay_pct < SANDY_CLAY_PCT:
        return "arenosa"
    return "média" if clay_pct < CLAYEY_CLAY_PCT else "argilosa"


def wilting_point_from_clay(clay_pct: float) -> float:
    """A coarse wilting point (m³/m³) for a Cerrado soil of this clay content.
    Only for checking SMAP's model soil, not for the water balance: it puts
    10% clay at 0.055 and 60% at 0.23, the range SMAP gives from the sandy
    west of Bahia to the clayey south of Goiás."""
    return 0.02 + 0.0035 * clay_pct


WILTING_POINT_MISMATCH = 0.06
"""A gap larger than this means SMAP models a different soil than the lab's."""
