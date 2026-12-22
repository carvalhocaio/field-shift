"""The form mode: what the farmer fills in, turned into the profile the analysis takes.

The conversation gets the same profile from the extract node; here every field
comes from the form itself, so no model is needed. The field is either the
outline drawn on the map (GeoJSON [longitude, latitude] pairs) or a point, and
in both cases the coordinates are the farmer's, never estimated.
"""

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from field_shift.domain.economics import FarmerPrice
from field_shift.domain.lab import NematodeCount, SoilTest
from field_shift.domain.rotations import Constraints, Priorities, RotationSystem
from field_shift.profile import FieldProfile, profile_problem

MAX_VERTICES = 2_000


class FieldForm(BaseModel):
    """One submission of the form; names are the ones the page sends."""

    model_config = ConfigDict(extra="forbid")

    nome: str = Field("Talhão", min_length=1, max_length=80)
    contorno: list[list[float]] | None = Field(
        None, description="Anel do talhão em GeoJSON: pares [longitude, latitude]"
    )
    latitude: float | None = Field(None, ge=-90, le=90)
    longitude: float | None = Field(None, ge=-180, le=180)
    rotacao: RotationSystem
    prioridades: Priorities = Field(default_factory=Priorities)
    gado: bool = False
    excluidas: list[str] = Field(default_factory=list, max_length=30)
    precos: list[FarmerPrice] = Field(default_factory=list, max_length=30)
    analise_solo: SoilTest | None = None
    nematoides: list[NematodeCount] = Field(default_factory=list, max_length=10)
    observacoes: str = Field("", max_length=2_000)

    @model_validator(mode="after")
    def _one_place(self) -> "FieldForm":
        point = self.latitude is not None and self.longitude is not None
        if self.contorno is None and not point:
            raise ValueError("desenhe o talhão no mapa ou informe latitude e longitude")
        if self.contorno is not None and not 3 <= len(self.contorno) <= MAX_VERTICES:
            raise ValueError("o contorno precisa de 3 a 2000 vértices")
        if self.contorno is not None and any(len(v) != 2 for v in self.contorno):
            raise ValueError("cada vértice do contorno é um par [longitude, latitude]")
        return self

    def profile(self) -> FieldProfile:
        boundary = [[lat, lon] for lon, lat in self.contorno] if self.contorno else None
        return FieldProfile(
            field_name=self.nome.strip(),
            # With a boundary, FieldProfile replaces the point by its centroid.
            latitude=self.latitude if self.latitude is not None else 0.0,
            longitude=self.longitude if self.longitude is not None else 0.0,
            coordinates_source="informado",
            current_rotation=self.rotacao,
            priorities=self.prioridades,
            constraints=Constraints(
                has_livestock=self.gado, excluded_crops=self.excluidas
            ),
            farmer_notes=self.observacoes.strip(),
            soil_test=self.analise_solo,
            prices=self.precos,
            nematodes=self.nematoides,
            boundary=boundary,
        )


class FormError(ValueError):
    """What the page shows the farmer instead of an analysis."""


def form_profile(body: object) -> FieldProfile:
    """The profile of a submitted form, or a FormError saying what to fix."""
    try:
        form = FieldForm.model_validate(body)
    except ValidationError as error:
        raise FormError(_describe(error)) from None
    profile = form.profile()
    if form.contorno and profile.boundary is None:
        raise FormError("o contorno não forma um polígono: desenhe o talhão de novo")
    if problem := profile_problem(profile):
        raise FormError(problem)
    return profile


def _describe(error: ValidationError) -> str:
    """One line per problem, named by the form field, in Portuguese."""
    lines = []
    for item in error.errors():
        where = ".".join(str(part) for part in item["loc"])
        message = item["msg"].removeprefix("Value error, ")
        lines.append(f"{where}: {message}" if where else message)
    return "; ".join(lines)
