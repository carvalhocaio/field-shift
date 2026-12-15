from typing import Literal

from pydantic import BaseModel, Field

from field_shift.domain.rotations import Constraints, Priorities, RotationSystem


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


class IntakeTurn(BaseModel):
    """The intake's decision for one farmer message: ask, or go to the analysis."""

    status: Literal["perguntar", "pronto"] = Field(
        description="'pronto' só quando local, rotação atual e objetivos são conhecidos"
    )
    pergunta: str = Field(
        "", description="Quando status='perguntar': a mensagem curta ao produtor"
    )
