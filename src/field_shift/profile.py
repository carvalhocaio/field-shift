from typing import Literal

from pydantic import BaseModel, Field, model_validator

from field_shift.domain.crops import Slot, crops_for, load_catalog
from field_shift.domain.economics import FarmerPrice
from field_shift.domain.field import area_ha, centroid
from field_shift.domain.lab import NematodeCount, SoilTest
from field_shift.domain.rotations import (
    Constraints,
    Priorities,
    RotationSystem,
    conflict,
)


class FieldProfile(BaseModel):
    """What the intake agent extracts from the farmer's message."""

    field_name: str = Field(description="Nome curto do talhão ou da fazenda")
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    coordinates_source: Literal["informado", "estimado pelo municipio"] = Field(
        description="'informado' se o produtor deu coordenadas; senão, estimado"
    )
    current_rotation: RotationSystem = Field(
        description="Rotação atual usando apenas ids do catálogo; null = pousio"
    )
    priorities: Priorities
    constraints: Constraints
    farmer_notes: str = Field(
        "", description="Restrições ou contexto que o catálogo não captura"
    )
    unknown_crops: list[str] = Field(
        default_factory=list,
        description=(
            "Culturas que o produtor planta e que não estão no catálogo, como ele "
            "as chamou (ex.: 'trigo', 'cana-de-açúcar'). Vazia se ele já aceitou "
            "tratá-las como outra cultura do catálogo ou como pousio."
        ),
    )
    soil_test: SoilTest | None = Field(
        None, description="Análise de solo do talhão, se o produtor informou"
    )
    prices: list[FarmerPrice] = Field(
        default_factory=list,
        description=(
            "Preços que o produtor disse receber, um por cultura (milho vale "
            "para milho verão e safrinha). Vazia se ele não falou de preço."
        ),
    )
    nematodes: list[NematodeCount] = Field(
        default_factory=list,
        description="Nematoides do laudo nematológico, se o produtor informou",
    )
    # list[list[float]], not tuples: Gemini's response schema rejects
    # prefixItems. Pairs are checked in the validator below.
    boundary: list[list[float]] | None = Field(
        None,
        description=(
            "Contorno do talhão como lista de vértices [latitude, longitude], "
            "só se o produtor informou os cantos ou um polígono (GeoJSON vem "
            "como [longitude, latitude]: inverta). null se deu só um ponto."
        ),
    )

    @model_validator(mode="after")
    def _point_is_the_boundary_centroid(self) -> "FieldProfile":
        """With a boundary, the point used for climate and soil is its
        centroid, computed here rather than trusted to the model."""
        if self.boundary and any(len(vertex) != 2 for vertex in self.boundary):
            self.boundary = None
        if (
            self.boundary
            and len(self.boundary) > 3
            and self.boundary[0] == self.boundary[-1]
        ):
            self.boundary = self.boundary[:-1]  # GeoJSON closes the ring
        if self.boundary:
            try:
                lat, lon = centroid([tuple(v) for v in self.boundary])
            except ValueError:
                self.boundary = None
                return self
            self.latitude, self.longitude = round(lat, 5), round(lon, 5)
            self.coordinates_source = "informado"
        return self

    @property
    def area_ha(self) -> float | None:
        return area_ha([tuple(v) for v in self.boundary]) if self.boundary else None


class IntakeTurn(BaseModel):
    """The intake's decision for one farmer message: ask, or go to the analysis."""

    status: Literal["perguntar", "pronto", "responder"] = Field(
        description=(
            "'pronto' só quando local, rotação atual e objetivos são conhecidos; "
            "'responder' para uma pergunta sobre um relatório já entregue"
        )
    )
    pergunta: str = Field(
        "", description="Quando status='perguntar': a mensagem curta ao produtor"
    )


TROPIC_OF_CANCER = 23.44
"""North of it winters are cold, not dry: the catalog's tropical crops and its
rain-driven windows no longer describe the season."""

NORTHERN_HEMISPHERE = (
    "No hemisfério norte só comparo rotações na faixa tropical, até 23° N, como "
    "as savanas de Roraima: lá a estação chuvosa marca o plantio, como no "
    "Cerrado, só que seis meses depois. Mais ao norte o que limita o plantio é o "
    "inverno frio, e as culturas e janelas que uso (soja no verão chuvoso, "
    "safrinha até o começo da seca) não valem. Se tiver um talhão nos trópicos, "
    "me diga onde fica."
)


def unknown_crops_question(crops: list[str]) -> str:
    """Says what the catalog covers instead of asking the farmer to repeat a
    crop it cannot score, which would loop."""
    named = " e ".join(crops)
    by_slot = {
        slot: ", ".join(c.name for c in crops_for(slot))
        for slot in (Slot.VERAO, Slot.SAFRINHA)
    }
    return (
        f"Ainda não sei avaliar {named}: não tenho os dados de água, palha, "
        "nitrogênio e pragas dessa cultura. Sei comparar, no verão, "
        f"{by_slot[Slot.VERAO]}; depois do verão, {by_slot[Slot.SAFRINHA]}. "
        f"Quer que eu considere o período de {named} como pousio, ou como uma "
        "dessas culturas?"
    )


def profile_problem(profile: FieldProfile) -> str | None:
    """A question for the farmer if the extracted profile cannot be scored."""
    catalog = load_catalog()
    named = [*profile.current_rotation.crop_ids(), *profile.constraints.excluded_crops]
    unknown = [c for c in named if c not in catalog]
    if unknown:
        return (
            f"Não reconheci {', '.join(unknown)} entre as culturas que sei avaliar. "
            "Pode me dizer de novo o que planta no verão e depois dele?"
        )
    if profile.latitude >= TROPIC_OF_CANCER:
        return NORTHERN_HEMISPHERE
    if profile.unknown_crops:
        return unknown_crops_question(profile.unknown_crops)
    if profile.current_rotation.verao is None:
        return "O que você planta no verão, na época das chuvas?"
    if conflict(profile.current_rotation):
        return (
            "Do jeito que entendi, as culturas da sua rotação se sobrepõem no "
            "calendário. Pode me contar em que meses planta e colhe cada uma?"
        )
    return None
