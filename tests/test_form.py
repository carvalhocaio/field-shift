import pytest

from field_shift.form import FormError, form_profile
from field_shift.profile import FieldProfile
from tests.conftest import DEMO_LAT, DEMO_LON
from tests.test_map import RING
from tests.workflow.test_workflow import PROFILE

FORM = {
    "nome": "Talhão 7",
    "latitude": DEMO_LAT,
    "longitude": DEMO_LON,
    "rotacao": {"verao": "soja", "safrinha": "milho_safrinha"},
    "prioridades": {"solo": 0.9, "pragas": 0.8, "renda": 0.5},
    "excluidas": ["algodao_2a"],
}


def test_the_form_gives_the_profile_the_conversation_extracts() -> None:
    assert form_profile(FORM) == FieldProfile.model_validate(PROFILE)


def test_a_drawn_outline_sets_the_point_to_its_centre() -> None:
    form = {k: v for k, v in FORM.items() if k not in ("latitude", "longitude")}

    profile = form_profile(form | {"contorno": RING})

    assert profile.boundary[0] == [RING[0][1], RING[0][0]]  # [lat, lon]
    assert profile.coordinates_source == "informado"
    assert profile.latitude == pytest.approx(-12.8, abs=0.001)
    assert profile.area_ha == pytest.approx(236.3, abs=0.05)


@pytest.mark.parametrize(
    ("change", "says"),
    [
        ({"latitude": None}, "desenhe o talhão no mapa"),
        ({"rotacao": {"verao": "trigo"}}, "Não reconheci trigo"),
        ({"rotacao": {"safrinha": "milho_safrinha"}}, "planta no verão"),
        ({"latitude": 42.0}, "hemisfério norte"),
        ({"contorno": [[-56.2, -12.8]]}, "3 a 2000 vértices"),
        ({"senha": "x"}, "senha"),
    ],
)
def test_a_form_that_cannot_be_analysed_says_what_to_fix(
    change: dict, says: str
) -> None:
    with pytest.raises(FormError, match=says):
        form_profile(FORM | change)
